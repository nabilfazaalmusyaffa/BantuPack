"""Logika paket, validasi kebutuhan, stok, dan status.

File ini adalah lapisan layanan (service) antara API dan database.
Aturan bisnis TIDAK ditulis ulang di sini sebagai if/else, tetapi diserahkan
ke model domain OOP (PaketBantuan, ItemPaket, subclass BarangBantuan lewat
LayananBantuan). Service hanya bertugas:
1. membaca data dari SQLite,
2. membangun/memakai objek domain untuk validasi dan perpindahan status,
3. menyimpan hasilnya dalam satu transaksi.

Pola transaksi yang dipakai di semua fungsi yang mengubah data:
    BEGIN IMMEDIATE -> proses -> commit; jika gagal -> rollback; selalu close.
BEGIN IMMEDIATE mengunci database untuk penulisan sejak awal, sehingga dua
proses tidak bisa mengubah data (terutama stok) secara bersamaan.
"""
from datetime import date
from backend.database.db import connect_db
from backend.models.layanan_bantuan import LayananBantuan
from backend.models.paket import PaketBantuan


def _get_package(conn, package_id):
    """Mengambil satu baris paket; melempar ValueError jika tidak ada."""
    row = conn.execute("SELECT * FROM paket_bantuan WHERE id = ?", (package_id,)).fetchone()
    if row is None:
        raise ValueError("Paket tidak ditemukan.")
    return row


def _catat_riwayat(conn, paket_id, akun_id, aktivitas,
                    status_sebelum=None, status_sesudah=None, keterangan=None):
    """Buat objek RiwayatPaket melalui LayananBantuan lalu simpan di transaksi aktif."""
    # Memakai koneksi (conn) yang sama dengan proses pemanggil, sehingga
    # riwayat ikut tersimpan atau ikut dibatalkan bersama perubahan utamanya.
    layanan = LayananBantuan()
    riwayat = layanan.catat_riwayat(
        paket_id=paket_id,
        akun_id=akun_id,
        aktivitas=aktivitas,
        status_sebelum=status_sebelum,
        status_sesudah=status_sesudah,
        keterangan=keterangan,
    )
    conn.execute(
        """INSERT INTO riwayat_paket
           (paket_id, akun_id, aktivitas, status_sebelum, status_sesudah, keterangan)
           VALUES (?, ?, ?, ?, ?, ?)""",
        riwayat.to_insert_values(),
    )


def _package_items(conn, package_id):
    """Mengambil isi paket beserta data barang dan detail per kategori.

    LEFT JOIN ke tiga tabel detail (makanan, pakaian, barang rapuh) agar
    satu query menghasilkan semua kolom khusus yang dibutuhkan subclass.
    Kolom yang tidak relevan untuk suatu barang akan bernilai NULL.
    """
    return conn.execute(
        """SELECT ip.*, b.nama, b.kategori, b.satuan, b.stok, b.berat_satuan,
                  dm.tanggal_kedaluwarsa, dp.ukuran, dr.wajib_pelindung
           FROM item_paket ip
           JOIN barang_bantuan b ON b.id = ip.barang_id
           LEFT JOIN detail_makanan dm ON dm.barang_id = b.id
           LEFT JOIN detail_pakaian dp ON dp.barang_id = b.id
           LEFT JOIN detail_barang_rapuh dr ON dr.barang_id = b.id
           WHERE ip.paket_id = ? ORDER BY ip.id""",
        (package_id,),
    ).fetchall()


def _validate(conn, package_id):
    """Validasi paket melalui model domain OOP, lalu simpan total berat.

    LayananBantuan membangun PaketBantuan, ItemPaket, dan subclass barang.
    Dengan begitu aturan kelayakan tidak disebar sebagai if/else pada API.
    """
    # Alur: ambil data paket, isi paket, dan kebutuhan penerima dari DB,
    # ubah menjadi dict, lalu serahkan ke model domain untuk diperiksa.
    package = _get_package(conn, package_id)
    items = _package_items(conn, package_id)
    needs = conn.execute(
        "SELECT * FROM kebutuhan_penerima WHERE penerima_id = ? ORDER BY id",
        (package["penerima_id"],),
    ).fetchall()

    result = LayananBantuan().validasi_dari_data(
        paket_record=dict(package),
        item_records=[dict(row) for row in items],
        kebutuhan_records=[dict(row) for row in needs],
    )
    # Total berat hasil perhitungan model disimpan kembali ke tabel paket.
    conn.execute(
        "UPDATE paket_bantuan SET total_berat = ? WHERE id = ?",
        (result["total_berat"], package_id),
    )
    return result


def create_package(data, user_id):
    """Membuat paket baru berstatus MENUNGGU_DIPROSES untuk satu penerima."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        # Pastikan penerimanya ada sebelum paket dibuat.
        recipient = conn.execute("SELECT id FROM penerima WHERE id = ?", (data["penerima_id"],)).fetchone()
        if recipient is None:
            raise ValueError("Penerima tidak ditemukan.")
        cur = conn.execute(
            """INSERT INTO paket_bantuan
               (kode_paket, penerima_id, batas_berat, dibuat_oleh)
               VALUES (?, ?, ?, ?)""",
            (data["kode_paket"], data["penerima_id"], data.get("batas_berat"), user_id),
        )
        package_id = cur.lastrowid
        _catat_riwayat(
            conn, package_id, user_id, "PAKET_DIBUAT", None,
            "MENUNGGU_DIPROSES", "Paket bantuan dibuat."
        )
        conn.commit()
        return {"id": package_id, "kode_paket": data["kode_paket"], "status": "MENUNGGU_DIPROSES"}
    except Exception:
        # Semua perubahan (paket dan riwayat) dibatalkan jika ada kegagalan.
        conn.rollback()
        raise
    finally:
        conn.close()


def add_item(package_id, data):
    """Menambah barang ke paket. Belum mengurangi stok (itu saat konfirmasi)."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        # Paket yang sudah dikonfirmasi tidak boleh diubah isinya.
        if package["isi_terkunci"] or package["stok_dikurangi"]:
            raise ValueError("Isi paket sudah dikunci dan tidak dapat diubah.")
        item = conn.execute("SELECT id, stok, aktif FROM barang_bantuan WHERE id = ?", (data["barang_id"],)).fetchone()
        if item is None or not item["aktif"]:
            raise ValueError("Barang tidak ditemukan atau tidak aktif.")
        existing = conn.execute("SELECT id, jumlah FROM item_paket WHERE paket_id = ? AND barang_id = ?", (package_id, data["barang_id"])).fetchone()
        if existing:
            # Barang yang sama sudah ada: jumlahnya ditambahkan, tidak dibuat
            # baris ganda.
            conn.execute("UPDATE item_paket SET jumlah = jumlah + ?, pelindung = ?, berat_pelindung = ? WHERE id = ?",
                         (data["jumlah"], data.get("pelindung", 0), data.get("berat_pelindung", 0), existing["id"]))
        else:
            conn.execute(
                "INSERT INTO item_paket (paket_id, barang_id, jumlah, pelindung, berat_pelindung) VALUES (?, ?, ?, ?, ?)",
                (package_id, data["barang_id"], data["jumlah"], data.get("pelindung", 0), data.get("berat_pelindung", 0)),
            )
        conn.commit()
        return {"message": "Barang berhasil ditambahkan ke paket."}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def remove_item(package_id, barang_id):
    """Menghapus satu barang dari paket (hanya selama isi belum terkunci)."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        if package["isi_terkunci"] or package["stok_dikurangi"]:
            raise ValueError("Isi paket sudah dikunci dan tidak dapat diubah.")
        cur = conn.execute(
            "DELETE FROM item_paket WHERE paket_id=? AND barang_id=?",
            (package_id, barang_id),
        )
        # rowcount 0 berarti tidak ada baris yang terhapus (barang tidak ada di paket).
        if cur.rowcount == 0:
            raise ValueError("Barang tidak ditemukan pada paket tersebut.")
        conn.commit()
        return {"message": "Barang berhasil dihapus dari paket."}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def validate_package(package_id):
    """Menjalankan validasi paket tanpa mengubah stok dan status."""
    conn = connect_db()
    try:
        result = _validate(conn, package_id)
        conn.commit()
        return result
    finally:
        conn.close()


def start_package(package_id, user_id):
    """Memindahkan status paket dari MENUNGGU_DIPROSES ke SEDANG_DISIAPKAN."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        # Bangun objek domain dari data DB. Aturan perpindahan status ada di
        # model (mulai_penyiapan), bukan di sini; transisi yang tidak sah
        # akan melempar ValueError.
        domain_package = PaketBantuan(
            package["id"], package["kode_paket"], package["batas_berat"],
            package["status"], bool(package["isi_terkunci"]),
        )
        domain_package.mulai_penyiapan()
        conn.execute("UPDATE paket_bantuan SET status = ? WHERE id = ?", (domain_package.status, package_id))
        _catat_riwayat(
            conn, package_id, user_id, "MULAI_PENYIAPAN", package["status"],
            "SEDANG_DISIAPKAN", "Petugas mulai menyiapkan paket."
        )
        conn.commit()
        return {"message": "Paket masuk tahap penyiapan.", "status": "SEDANG_DISIAPKAN"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def confirm_package(package_id, user_id):
    """Mengonfirmasi paket: validasi ulang, kurangi stok, kunci isi paket.

    Semua langkah berjalan dalam SATU transaksi. Jika salah satu gagal
    (validasi, stok), seluruh perubahan dibatalkan sehingga stok tidak
    berkurang setengah-setengah.
    """
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        if package["status"] != "SEDANG_DISIAPKAN":
            raise ValueError("Paket harus berstatus Sedang disiapkan sebelum dikonfirmasi.")
        # Flag stok_dikurangi mencegah konfirmasi yang sama mengurangi stok dua kali.
        if package["stok_dikurangi"]:
            raise ValueError("Stok paket ini sudah pernah dikurangi.")
        # Validasi dijalankan lagi tepat sebelum stok dikurangi, karena
        # data bisa berubah sejak validasi terakhir.
        validation = _validate(conn, package_id)
        if not validation["lolos"]:
            raise ValueError("Validasi gagal: " + " | ".join(validation["errors"]))
        items = _package_items(conn, package_id)
        for item in items:
            # Kondisi "stok >= ?" pada UPDATE memeriksa ulang stok saat ini
            # secara atomik. Jika stok sudah berubah, rowcount bukan 1 dan
            # seluruh transaksi dibatalkan.
            cur = conn.execute("UPDATE barang_bantuan SET stok = stok - ? WHERE id = ? AND stok >= ?",
                               (item["jumlah"], item["barang_id"], item["jumlah"]))
            if cur.rowcount != 1:
                raise ValueError(f"Stok {item['nama']} berubah atau tidak cukup. Silakan validasi ulang.")
        domain_package = PaketBantuan(
            package["id"], package["kode_paket"], package["batas_berat"],
            package["status"], bool(package["isi_terkunci"]),
        )
        domain_package.kunci_isi()
        conn.execute(
            """UPDATE paket_bantuan SET isi_terkunci=1, stok_dikurangi=1,
               dikonfirmasi_oleh=?, confirmed_at=CURRENT_TIMESTAMP WHERE id=?""",
            (user_id, package_id),
        )
        # Status paket tetap SEDANG_DISIAPKAN setelah konfirmasi (sesuai alur
        # di README); yang berubah adalah isi terkunci dan stok berkurang.
        _catat_riwayat(
            conn, package_id, user_id, "PAKET_DIKONFIRMASI", package["status"],
            package["status"], "Isi paket dikunci dan stok dikurangi."
        )
        conn.commit()
        return {"message": "Paket dikonfirmasi; stok dikurangi dan isi paket dikunci.", "total_berat": validation["total_berat"], "status": "SEDANG_DISIAPKAN"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def mark_ready(package_id, data, user_id):
    """Menandai paket SIAP_DIAMBIL beserta lokasi dan waktu pengambilan."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        # Syarat: sudah dikonfirmasi (stok sudah dikurangi).
        if package["status"] != "SEDANG_DISIAPKAN" or not package["stok_dikurangi"]:
            raise ValueError("Paket harus sudah dikonfirmasi sebelum ditandai siap diambil.")
        if not data.get("lokasi_ambil") or not data.get("waktu_ambil"):
            raise ValueError("Lokasi dan waktu pengambilan wajib diisi.")
        domain_package = PaketBantuan(
            package["id"], package["kode_paket"], package["batas_berat"],
            package["status"], bool(package["isi_terkunci"]),
        )
        domain_package.tandai_siap_diambil()
        conn.execute("UPDATE paket_bantuan SET lokasi_ambil=?, waktu_ambil=?, status=? WHERE id=?",
                     (data["lokasi_ambil"], data["waktu_ambil"], domain_package.status, package_id))
        _catat_riwayat(
            conn, package_id, user_id, "PAKET_SIAP_DIAMBIL", package["status"],
            "SIAP_DIAMBIL", f"Lokasi: {data['lokasi_ambil']}; waktu: {data['waktu_ambil']}"
        )
        conn.commit()
        return {"message": "Paket ditandai siap diambil.", "status": "SIAP_DIAMBIL"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def handover_package(package_id, user_id):
    """Mencatat bantuan sudah diserahkan: status akhir SUDAH_DITERIMA."""
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        package = _get_package(conn, package_id)
        if package["status"] != "SIAP_DIAMBIL":
            raise ValueError("Paket harus berstatus Siap diambil sebelum penyerahan.")
        domain_package = PaketBantuan(
            package["id"], package["kode_paket"], package["batas_berat"],
            package["status"], bool(package["isi_terkunci"]),
        )
        domain_package.tandai_sudah_diterima()
        conn.execute("UPDATE paket_bantuan SET status=?, diserahkan_oleh=?, received_at=CURRENT_TIMESTAMP WHERE id=?",
                     (domain_package.status, user_id, package_id))
        _catat_riwayat(
            conn, package_id, user_id, "BANTUAN_DISERAHKAN", package["status"],
            "SUDAH_DITERIMA", "Bantuan telah diserahkan kepada penerima."
        )
        conn.commit()
        return {"message": "Penyerahan bantuan berhasil dicatat.", "status": "SUDAH_DITERIMA"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_packages():
    """Daftar semua paket beserta nama penerima, terbaru di atas."""
    conn = connect_db()
    try:
        rows = conn.execute(
            """SELECT p.*, r.nama AS nama_penerima, r.kode_penerima
               FROM paket_bantuan p JOIN penerima r ON r.id=p.penerima_id
               ORDER BY p.id DESC"""
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def package_detail(package_id):
    """Detail satu paket beserta daftar isinya."""
    conn = connect_db()
    try:
        package = _get_package(conn, package_id)
        items = _package_items(conn, package_id)
        return {"package": dict(package), "items": [dict(row) for row in items]}
    finally:
        conn.close()


def list_history():
    """Riwayat aktivitas paket, diolah lewat objek riwayat milik LayananBantuan."""
    conn = connect_db()
    try:
        rows = conn.execute(
            """SELECT h.*, p.kode_paket, p.penerima_id,
                      r.nama AS nama_penerima, r.kode_penerima,
                      a.username
               FROM riwayat_paket h
               JOIN paket_bantuan p ON p.id=h.paket_id
               LEFT JOIN penerima r ON r.id=p.penerima_id
               JOIN akun a ON a.id=h.akun_id
               ORDER BY h.id DESC"""
        ).fetchall()
        records = [dict(row) for row in rows]
        # Data mentah dimuat ke LayananBantuan menjadi objek model riwayat;
        # tampilan akhir diambil dari get_detail() milik model, lalu
        # dilengkapi kolom gabungan (kode paket, penerima, username) dari
        # hasil JOIN.
        layanan = LayananBantuan()
        layanan.muat_riwayat(records)
        extra_by_id = {record["id"]: record for record in records}
        result = []
        for model in layanan.lihat_riwayat():
            detail = model.get_detail()
            extra = extra_by_id.get(model.id, {})
            detail["kode_paket"] = extra.get("kode_paket")
            detail["penerima_id"] = extra.get("penerima_id")
            detail["nama_penerima"] = extra.get("nama_penerima")
            detail["kode_penerima"] = extra.get("kode_penerima")
            detail["username"] = extra.get("username")
            result.append(detail)
        return result
    finally:
        conn.close()
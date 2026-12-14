"""Mengisi data demonstrasi BantuPack (opsional, tidak dijalankan otomatis)."""
from getpass import getpass
import sqlite3

from backend.database.db import connect_db, init_db
from backend.services.recipient_service import create_recipient


def main():
    init_db()
    print("=== DATA DEMO BANTUPACK ===")
    print("Akan dibuat barang dan satu penerima contoh (bukan data nyata).")
    username = input("Username penerima demo [andi.demo]: ").strip() or "andi.demo"
    password = getpass("Password awal penerima (min. 8 karakter): ")
    if len(password) < 8:
        print("Password minimal 8 karakter.")
        return

    conn = connect_db()
    try:
        existing = conn.execute("SELECT id FROM penerima WHERE kode_penerima='DEMO-001'").fetchone()
        if existing:
            print("Data DEMO-001 sudah ada. Tidak ada data yang digandakan.")
            return
        conn.execute("BEGIN IMMEDIATE")
        items = [
            ("DEMO-BR-01", "Beras", "MAKANAN", "kg", 20, 1.0),
            ("DEMO-PK-M", "Kaos Dewasa M", "PAKAIAN", "pcs", 10, 0.2),
            ("DEMO-PK-L", "Kaos Dewasa L", "PAKAIAN", "pcs", 10, 0.2),
            ("DEMO-RP-01", "Gelas", "BARANG_RAPUH", "pcs", 5, 0.25),
        ]
        ids = {}
        for code, name, category, unit, stock, weight in items:
            cur = conn.execute(
                "INSERT INTO barang_bantuan (kode_barang,nama,kategori,satuan,stok,berat_satuan) VALUES (?,?,?,?,?,?)",
                (code, name, category, unit, stock, weight),
            )
            ids[code] = cur.lastrowid
            if category == "MAKANAN":
                conn.execute("INSERT INTO detail_makanan (barang_id,tanggal_kedaluwarsa) VALUES (?,?)", (cur.lastrowid, "2027-12-31"))
            elif category == "PAKAIAN":
                size = "M" if name.endswith("M") else "L"
                conn.execute("INSERT INTO detail_pakaian (barang_id,ukuran) VALUES (?,?)", (cur.lastrowid, size))
            elif category == "BARANG_RAPUH":
                conn.execute("INSERT INTO detail_barang_rapuh (barang_id,wajib_pelindung) VALUES (?,1)", (cur.lastrowid,))
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        print(f"Gagal menyiapkan barang demo: {exc}")
        return
    finally:
        conn.close()

    try:
        result = create_recipient({
            "kode_penerima": "DEMO-001",
            "nama": "Andi Pratama (Demo)",
            "no_hp": "",
            "alamat": "Data demonstrasi UAS",
            "username": username,
            "password": password,
            "kebutuhan": [
                {"barang_id": ids["DEMO-BR-01"], "nama_kebutuhan": "Beras", "jumlah": 5, "satuan": "kg"},
                {"barang_id": ids["DEMO-PK-L"], "nama_kebutuhan": "Kaos Dewasa L", "jumlah": 1, "satuan": "pcs", "catatan": "ukuran: L"},
            ],
        })
        print("Data demonstrasi berhasil dibuat.")
        print(f"ID penerima: {result['id']}")
        print(f"Username portal: {result['username']}")
        print("Password tidak ditampilkan. Ganti password pada login pertama.")
        print("Petugas dapat membuat paket melalui tab Paket dengan ID penerima di atas.")
    except Exception as exc:
        print(f"Penerima demo gagal dibuat: {exc}")
        print("Barang demo mungkin sudah tersimpan; cek tabel sebelum mencoba ulang.")


if __name__ == "__main__":
    main()

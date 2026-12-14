"""Integration test aturan paket menggunakan SQLite sementara."""
import shutil
from pathlib import Path

import backend.database.db as db_module
from backend.services import package_service


def test_complete_package_workflow_uses_transaction_and_status_rules(tmp_path, monkeypatch):
    database_dir = tmp_path / "database"
    database_dir.mkdir()
    source_schema = Path(__file__).resolve().parents[1] / "backend" / "database" / "schema.sql"
    shutil.copy2(source_schema, database_dir / "schema.sql")
    monkeypatch.setattr(db_module, "DATABASE_PATH", database_dir / "test_bantupack.db")
    tables = db_module.init_db()
    assert "paket_bantuan" in tables

    conn = db_module.connect_db()
    try:
        cur = conn.execute(
            "INSERT INTO akun (username,password_hash,role,penerima_id,aktif,harus_ganti_password) VALUES (?,?,?,?,1,0)",
            ("petugas_test", "hash-dummy", "PETUGAS", None),
        )
        staff_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO penerima (kode_penerima,nama,no_hp,alamat) VALUES (?,?,?,?)",
            ("P-TEST", "Penerima Uji", "", ""),
        )
        recipient_id = cur.lastrowid
        cur = conn.execute(
            "INSERT INTO barang_bantuan (kode_barang,nama,kategori,satuan,stok,berat_satuan) VALUES (?,?,?,?,?,?)",
            ("B-TEST", "Beras", "LAINNYA", "kg", 10, 1.0),
        )
        item_id = cur.lastrowid
        conn.execute(
            "INSERT INTO kebutuhan_penerima (penerima_id,barang_id,nama_kebutuhan,jumlah,satuan) VALUES (?,?,?,?,?)",
            (recipient_id, item_id, "Beras", 2, "kg"),
        )
        conn.commit()
    finally:
        conn.close()

    package = package_service.create_package(
        {"kode_paket": "PKT-TEST", "penerima_id": recipient_id, "batas_berat": 5}, staff_id
    )
    package_id = package["id"]
    package_service.add_item(package_id, {"barang_id": item_id, "jumlah": 2, "pelindung": False, "berat_pelindung": 0})
    package_service.start_package(package_id, staff_id)
    validation = package_service.validate_package(package_id)
    assert validation["lolos"] is True
    assert validation["total_berat"] == 2.0

    confirmed = package_service.confirm_package(package_id, staff_id)
    assert confirmed["status"] == "SEDANG_DISIAPKAN"

    conn = db_module.connect_db()
    try:
        stock_after_confirm = conn.execute("SELECT stok FROM barang_bantuan WHERE id=?", (item_id,)).fetchone()[0]
    finally:
        conn.close()
    assert stock_after_confirm == 8

    # Konfirmasi kedua harus ditolak, stok tidak boleh berkurang dua kali.
    try:
        package_service.confirm_package(package_id, staff_id)
        raise AssertionError("Konfirmasi ulang seharusnya ditolak.")
    except ValueError:
        pass

    conn = db_module.connect_db()
    try:
        stock_after_duplicate = conn.execute("SELECT stok FROM barang_bantuan WHERE id=?", (item_id,)).fetchone()[0]
    finally:
        conn.close()
    assert stock_after_duplicate == 8

    package_service.mark_ready(package_id, {"lokasi_ambil": "Sekretariat", "waktu_ambil": "12 Desember 2026, 09.00"}, staff_id)
    package_service.handover_package(package_id, staff_id)

    conn = db_module.connect_db()
    try:
        final = conn.execute("SELECT status, isi_terkunci, stok_dikurangi FROM paket_bantuan WHERE id=?", (package_id,)).fetchone()
        history_count = conn.execute("SELECT COUNT(*) FROM riwayat_paket WHERE paket_id=?", (package_id,)).fetchone()[0]
    finally:
        conn.close()
    assert final["status"] == "SUDAH_DITERIMA"
    assert final["isi_terkunci"] == 1
    assert final["stok_dikurangi"] == 1
    assert history_count >= 4

    history_models = package_service.list_history()
    assert history_models
    assert history_models[0]["aktivitas"] == "BANTUAN_DISERAHKAN"
    assert history_models[0]["status_sesudah"] == "SUDAH_DITERIMA"
    assert history_models[0]["kode_paket"] == "PKT-TEST"

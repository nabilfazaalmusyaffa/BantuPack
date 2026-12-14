"""Smoke test sederhana untuk database dan fungsi keamanan."""
from backend.database.db import init_db, connect_db
from backend.services.security import hash_password, verify_password, create_access_token, decode_access_token


def main():
    tables = init_db()
    required = {"akun", "penerima", "barang_bantuan", "paket_bantuan", "item_paket", "riwayat_paket"}
    assert required.issubset(set(tables)), f"Tabel belum lengkap: {required - set(tables)}"
    hashed = hash_password("TesBantuPack123!")
    assert verify_password("TesBantuPack123!", hashed)
    token = create_access_token({"sub": "1", "role": "PETUGAS"})
    assert decode_access_token(token)["role"] == "PETUGAS"
    print("SMOKE TEST BERHASIL")
    print(f"Jumlah tabel: {len(tables)}")


if __name__ == "__main__":
    main()

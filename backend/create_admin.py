from getpass import getpass
import sqlite3
from backend.database.db import init_db, connect_db
from backend.services.security import hash_password


def create_admin():
    init_db()
    print("=== PEMBUATAN AKUN PETUGAS BANTUPACK ===")
    username = input("Username petugas: ").strip()
    password = getpass("Password minimal 8 karakter: ")
    confirmation = getpass("Ulangi password: ")
    if not username:
        print("Username tidak boleh kosong.")
        return
    if password != confirmation:
        print("Password tidak cocok.")
        return
    try:
        password_hash = hash_password(password)
    except ValueError as exc:
        print(exc)
        return
    conn = connect_db()
    try:
        conn.execute(
            "INSERT INTO akun (username,password_hash,role,penerima_id,aktif,harus_ganti_password) VALUES (?,?,'PETUGAS',NULL,1,0)",
            (username, password_hash),
        )
        conn.commit()
        print("AKUN PETUGAS BERHASIL DIBUAT")
    except sqlite3.IntegrityError:
        conn.rollback()
        print("Username sudah digunakan.")
    finally:
        conn.close()


if __name__ == "__main__":
    create_admin()

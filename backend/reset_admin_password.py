from getpass import getpass
from backend.database.db import connect_db
from backend.services.security import hash_password


def main():
    username = input("Username petugas: ").strip()
    password = getpass("Password baru: ")
    confirm = getpass("Ulangi password baru: ")
    if password != confirm:
        print("Password tidak cocok.")
        return
    try:
        hashed = hash_password(password)
    except ValueError as exc:
        print(exc)
        return
    conn = connect_db()
    try:
        cur = conn.execute("UPDATE akun SET password_hash=? WHERE username=? AND role='PETUGAS'", (hashed, username))
        conn.commit()
        print("Password berhasil diganti." if cur.rowcount else "Akun petugas tidak ditemukan.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

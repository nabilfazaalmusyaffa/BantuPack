from backend.database.db import connect_db
from backend.services.security import verify_password, create_access_token


def login_user(username: str, password: str):
    connection = connect_db()
    try:
        account = connection.execute(
            """SELECT id, username, password_hash, role, penerima_id, aktif,
                      harus_ganti_password
               FROM akun WHERE username = ?""",
            (username.strip(),),
        ).fetchone()
    finally:
        connection.close()

    if account is None or account["aktif"] != 1:
        return None
    if not verify_password(password, account["password_hash"]):
        return None

    token = create_access_token({"sub": str(account["id"]), "role": account["role"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": account["id"],
            "username": account["username"],
            "role": account["role"],
            "penerima_id": account["penerima_id"],
            "harus_ganti_password": bool(account["harus_ganti_password"]),
        },
    }

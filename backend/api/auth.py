from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from backend.database.db import connect_db
from backend.services.auth_service import login_user
from backend.services.security import decode_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Autentikasi"])
bearer_scheme = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(BaseModel):
    password_lama: str = Field(min_length=1, max_length=128)
    password_baru: str = Field(min_length=8, max_length=128)


@router.post("/login")
def login(request: LoginRequest):
    result = login_user(request.username, request.password)
    if result is None:
        raise HTTPException(status_code=401, detail="Username atau password salah.")
    return {"message": "Login berhasil.", **result}


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Silakan login terlebih dahulu.")
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=401, detail="Token tidak valid atau kedaluwarsa.")
    try:
        user_id = int(payload["sub"])
    except (ValueError, KeyError):
        raise HTTPException(status_code=401, detail="Identitas token tidak valid.")

    conn = connect_db()
    try:
        account = conn.execute(
            "SELECT id, username, role, penerima_id, aktif, harus_ganti_password FROM akun WHERE id=?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    if account is None or account["aktif"] != 1 or account["role"] != payload.get("role"):
        raise HTTPException(status_code=401, detail="Akun tidak aktif atau token tidak sesuai.")
    return dict(account)


def require_role(*roles):
    def dependency(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Anda tidak memiliki hak akses untuk fitur ini.")
        if user["role"] == "PENERIMA" and user["harus_ganti_password"]:
            raise HTTPException(status_code=403, detail="Ganti password awal terlebih dahulu.")
        return user
    return dependency


@router.get("/me")
def get_profile(current_user=Depends(get_current_user)):
    return {"message": "Data akun berhasil diambil.", "user": current_user}


@router.post("/change-password")
def change_password(request: ChangePasswordRequest, current_user=Depends(get_current_user)):
    conn = connect_db()
    try:
        row = conn.execute("SELECT password_hash FROM akun WHERE id=?", (current_user["id"],)).fetchone()
        if row is None or not verify_password(request.password_lama, row["password_hash"]):
            raise HTTPException(status_code=400, detail="Password lama tidak sesuai.")
        new_hash = hash_password(request.password_baru)
        conn.execute("UPDATE akun SET password_hash=?, harus_ganti_password=0 WHERE id=?",
                     (new_hash, current_user["id"]))
        conn.commit()
        return {"message": "Password berhasil diganti. Silakan login ulang."}
    finally:
        conn.close()

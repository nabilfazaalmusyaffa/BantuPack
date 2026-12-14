"""Password hashing dan JWT."""
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from backend.config import SECRET_KEY, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

_password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password minimal 8 karakter.")
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password, password_hash)
    except Exception:
        return False


def create_access_token(data: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = dict(data)
    payload.update({
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    })
    return jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM])
        if not payload.get("sub") or payload.get("role") not in {"PETUGAS", "PENERIMA"}:
            return None
        return payload
    except jwt.InvalidTokenError:
        return None

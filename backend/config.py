"""Konfigurasi utama BantuPack."""
import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

# Untuk kemudahan pengembangan lokal, buat .env bila belum ada.
if not ENV_PATH.exists():
    ENV_PATH.write_text(
        "BANTUPACK_SECRET_KEY=" + secrets.token_urlsafe(48) + "\n"
        "BANTUPACK_API_URL=http://127.0.0.1:8000\n",
        encoding="utf-8",
    )

load_dotenv(ENV_PATH)
SECRET_KEY = os.getenv("BANTUPACK_SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError(
        "BANTUPACK_SECRET_KEY pada .env belum aman. "
        "Gunakan secret key acak minimal 32 karakter."
    )

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
API_BASE_URL = os.getenv("BANTUPACK_API_URL", "http://127.0.0.1:8000").rstrip("/")
DATABASE_PATH = ROOT_DIR / "backend" / "database" / "bantupack.db"

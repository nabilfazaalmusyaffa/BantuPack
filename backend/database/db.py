"""Koneksi dan inisialisasi SQLite BantuPack."""
import sqlite3
from backend.config import DATABASE_PATH


def connect_db():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    return connection


def init_db():
    schema_path = DATABASE_PATH.parent / "schema.sql"
    if not schema_path.exists():
        raise FileNotFoundError(f"schema.sql tidak ditemukan: {schema_path}")
    connection = connect_db()
    try:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        connection.commit()
        rows = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
        return [row["name"] for row in rows]
    finally:
        connection.close()


if __name__ == "__main__":
    print("DATABASE BANTUPACK BERHASIL DISIAPKAN")
    for table in init_db():
        print(f"- {table}")

"""Operasi pendaftaran penerima dan akun dalam satu transaksi."""
import sqlite3
from backend.database.db import connect_db
from backend.services.security import hash_password
from backend.models import Akun, Penerima, KebutuhanPenerima


def create_recipient(data: dict):
    required = ["kode_penerima", "nama", "username", "password"]
    if any(not str(data.get(key, "")).strip() for key in required):
        raise ValueError("Kode, nama, username, dan password wajib diisi.")

    penerima_model = Penerima(
        data["kode_penerima"], data["nama"],
        data.get("no_hp") or "", data.get("alamat") or "",
    )
    kebutuhan_models = [
        KebutuhanPenerima(
            item["nama_kebutuhan"], item["jumlah"], item["satuan"],
            item.get("barang_id"), item.get("catatan"),
        ) for item in data.get("kebutuhan", [])
    ]
    password_hash = hash_password(data["password"])
    connection = connect_db()
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            "INSERT INTO penerima (kode_penerima, nama, no_hp, alamat) VALUES (?, ?, ?, ?)",
            (penerima_model.kode_penerima, penerima_model.nama,
             penerima_model.no_hp, penerima_model.alamat),
        )
        penerima_id = cursor.lastrowid
        akun_model = Akun(data["username"], "PENERIMA", penerima_id)
        connection.execute(
            """INSERT INTO akun (username, password_hash, role, penerima_id, aktif, harus_ganti_password)
               VALUES (?, ?, 'PENERIMA', ?, 1, 1)""",
            (akun_model.username, password_hash, penerima_id),
        )
        for need in kebutuhan_models:
            connection.execute(
                """INSERT INTO kebutuhan_penerima
                   (penerima_id, barang_id, nama_kebutuhan, jumlah, satuan, catatan)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (penerima_id, need.barang_id, need.nama_kebutuhan,
                 need.jumlah, need.satuan, need.catatan),
            )
        connection.commit()
        return {"id": penerima_id, "kode_penerima": penerima_model.kode_penerima,
                "nama": penerima_model.nama, "username": akun_model.username, "role": "PENERIMA"}
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise ValueError("Kode penerima atau username sudah digunakan.") from exc
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_recipients():
    connection = connect_db()
    try:
        rows = connection.execute(
            """SELECT p.id, p.kode_penerima, p.nama, p.no_hp, p.alamat,
                      a.username, a.aktif
               FROM penerima p LEFT JOIN akun a ON a.penerima_id = p.id
               ORDER BY p.nama"""
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()

from datetime import date
import sqlite3
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.api.auth import require_role
from backend.database.db import connect_db
from backend.services.recipient_service import create_recipient, list_recipients
from backend.services.package_service import (
    create_package, add_item, remove_item, validate_package, start_package,
    confirm_package, mark_ready, handover_package, list_packages,
    package_detail, list_history,
)

router = APIRouter(prefix="/staff", tags=["Petugas"])
petugas = Depends(require_role("PETUGAS"))


class NeedInput(BaseModel):
    nama_kebutuhan: str = Field(min_length=1, max_length=120)
    jumlah: float = Field(gt=0)
    satuan: str = Field(min_length=1, max_length=30)
    barang_id: int | None = None
    catatan: str | None = None


class RecipientCreate(BaseModel):
    kode_penerima: str = Field(min_length=1, max_length=40)
    nama: str = Field(min_length=1, max_length=120)
    no_hp: str = ""
    alamat: str = ""
    username: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    kebutuhan: list[NeedInput] = Field(default_factory=list)


class NeedCreate(BaseModel):
    nama_kebutuhan: str = Field(min_length=1, max_length=120)
    jumlah: float = Field(gt=0)
    satuan: str = Field(min_length=1, max_length=30)
    barang_id: int | None = None
    catatan: str | None = None


class ItemCreate(BaseModel):
    kode_barang: str = Field(min_length=1, max_length=40)
    nama: str = Field(min_length=1, max_length=120)
    kategori: Literal["MAKANAN", "PAKAIAN", "BARANG_RAPUH", "LAINNYA"]
    satuan: str = Field(min_length=1, max_length=30)
    stok: int = Field(ge=0)
    berat_satuan: float = Field(ge=0)
    tanggal_kedaluwarsa: date | None = None
    ukuran: str | None = None
    wajib_pelindung: bool = True


class PackageCreate(BaseModel):
    kode_paket: str = Field(min_length=1, max_length=40)
    penerima_id: int
    batas_berat: float | None = Field(default=None, gt=0)


class PackageItemCreate(BaseModel):
    barang_id: int
    jumlah: int = Field(gt=0)
    pelindung: bool = False
    berat_pelindung: float = Field(default=0, ge=0)


class PickupInfo(BaseModel):
    lokasi_ambil: str = Field(min_length=1, max_length=250)
    waktu_ambil: str = Field(min_length=1, max_length=80)


@router.get("/dashboard")
def dashboard(user=petugas):
    conn = connect_db()
    try:
        return {
            "jumlah_barang": conn.execute("SELECT COUNT(*) FROM barang_bantuan WHERE aktif=1").fetchone()[0],
            "jumlah_penerima": conn.execute("SELECT COUNT(*) FROM penerima").fetchone()[0],
            "jumlah_paket": conn.execute("SELECT COUNT(*) FROM paket_bantuan").fetchone()[0],
            "paket_siap_diambil": conn.execute("SELECT COUNT(*) FROM paket_bantuan WHERE status='SIAP_DIAMBIL'").fetchone()[0],
        }
    finally:
        conn.close()


@router.get("/recipients")
def get_recipients(user=petugas):
    return list_recipients()


@router.post("/recipients")
def post_recipient(request: RecipientCreate, user=petugas):
    try:
        payload = request.model_dump()
        payload["kebutuhan"] = [item.model_dump() for item in request.kebutuhan]
        return create_recipient(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/recipients/{recipient_id}/needs")
def add_recipient_need(recipient_id: int, request: NeedCreate, user=petugas):
    conn = connect_db()
    try:
        recipient = conn.execute("SELECT id FROM penerima WHERE id=?", (recipient_id,)).fetchone()
        if recipient is None:
            raise HTTPException(status_code=404, detail="Penerima tidak ditemukan.")
        if request.barang_id is not None:
            item = conn.execute("SELECT id FROM barang_bantuan WHERE id=?", (request.barang_id,)).fetchone()
            if item is None:
                raise HTTPException(status_code=404, detail="Barang acuan tidak ditemukan.")
        cur = conn.execute(
            """INSERT INTO kebutuhan_penerima
               (penerima_id, barang_id, nama_kebutuhan, jumlah, satuan, catatan)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (recipient_id, request.barang_id, request.nama_kebutuhan, request.jumlah, request.satuan, request.catatan),
        )
        conn.commit()
        return {"message": "Kebutuhan penerima berhasil ditambahkan.", "id": cur.lastrowid}
    finally:
        conn.close()


@router.get("/recipients/{recipient_id}/needs")
def get_recipient_needs(recipient_id: int, user=petugas):
    """Mengambil seluruh kebutuhan yang telah dicatat untuk satu penerima."""
    conn = connect_db()
    try:
        recipient = conn.execute(
            "SELECT id FROM penerima WHERE id=?", (recipient_id,)
        ).fetchone()
        if recipient is None:
            raise HTTPException(status_code=404, detail="Penerima tidak ditemukan.")

        rows = conn.execute(
            """SELECT id, penerima_id, barang_id, nama_kebutuhan,
                      jumlah, satuan, catatan
               FROM kebutuhan_penerima
               WHERE penerima_id=?
               ORDER BY id""",
            (recipient_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.post("/items")
def post_item(request: ItemCreate, user=petugas):
    if request.kategori == "MAKANAN" and request.tanggal_kedaluwarsa is None:
        raise HTTPException(status_code=400, detail="Tanggal kedaluwarsa wajib untuk makanan.")
    if request.kategori == "PAKAIAN" and not (request.ukuran or "").strip():
        raise HTTPException(status_code=400, detail="Ukuran wajib untuk pakaian.")
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            "INSERT INTO barang_bantuan (kode_barang,nama,kategori,satuan,stok,berat_satuan) VALUES (?,?,?,?,?,?)",
            (request.kode_barang, request.nama, request.kategori, request.satuan, request.stok, request.berat_satuan),
        )
        item_id = cur.lastrowid
        if request.kategori == "MAKANAN":
            conn.execute("INSERT INTO detail_makanan (barang_id,tanggal_kedaluwarsa) VALUES (?,?)", (item_id, request.tanggal_kedaluwarsa.isoformat()))
        elif request.kategori == "PAKAIAN":
            conn.execute("INSERT INTO detail_pakaian (barang_id,ukuran) VALUES (?,?)", (item_id, request.ukuran.strip()))
        elif request.kategori == "BARANG_RAPUH":
            conn.execute("INSERT INTO detail_barang_rapuh (barang_id,wajib_pelindung) VALUES (?,?)", (item_id, int(request.wajib_pelindung)))
        conn.commit()
        return {"message": "Barang berhasil ditambahkan.", "id": item_id}
    except sqlite3.IntegrityError:
        conn.rollback()
        raise HTTPException(status_code=400, detail="Kode barang sudah digunakan.")
    finally:
        conn.close()


@router.get("/items")
def get_items(user=petugas):
    conn = connect_db()
    try:
        rows = conn.execute(
            """SELECT b.*, dm.tanggal_kedaluwarsa, dp.ukuran, dr.wajib_pelindung
               FROM barang_bantuan b
               LEFT JOIN detail_makanan dm ON dm.barang_id=b.id
               LEFT JOIN detail_pakaian dp ON dp.barang_id=b.id
               LEFT JOIN detail_barang_rapuh dr ON dr.barang_id=b.id
               ORDER BY b.nama"""
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.post("/packages")
def post_package(request: PackageCreate, user=petugas):
    try:
        return create_package(request.model_dump(), user["id"])
    except (ValueError, sqlite3.IntegrityError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/packages")
def get_packages(user=petugas):
    return list_packages()


@router.get("/packages/{package_id}")
def get_package(package_id: int, user=petugas):
    try:
        return package_detail(package_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/packages/{package_id}/items")
def post_package_item(package_id: int, request: PackageItemCreate, user=petugas):
    try:
        return add_item(package_id, request.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Barang tersebut gagal ditambahkan.")


@router.delete("/packages/{package_id}/items/{barang_id}")
def delete_package_item(package_id: int, barang_id: int, user=petugas):
    try:
        return remove_item(package_id, barang_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/packages/{package_id}/start")
def post_start(package_id: int, user=petugas):
    try:
        return start_package(package_id, user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/packages/{package_id}/validate")
def post_validate(package_id: int, user=petugas):
    try:
        return validate_package(package_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/packages/{package_id}/confirm")
def post_confirm(package_id: int, user=petugas):
    try:
        return confirm_package(package_id, user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/packages/{package_id}/ready")
def post_ready(package_id: int, request: PickupInfo, user=petugas):
    try:
        return mark_ready(package_id, request.model_dump(), user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/packages/{package_id}/handover")
def post_handover(package_id: int, user=petugas):
    try:
        return handover_package(package_id, user["id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/history")
def get_history(user=petugas):
    return list_history()

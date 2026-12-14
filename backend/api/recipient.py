from fastapi import APIRouter, Depends, HTTPException
from backend.api.auth import require_role
from backend.database.db import connect_db

router = APIRouter(prefix="/recipient", tags=["Penerima"])
penerima_only = Depends(require_role("PENERIMA"))


@router.get("/me/packages")
def my_packages(user=penerima_only):
    conn = connect_db()
    try:
        rows = conn.execute(
            """SELECT p.id, p.kode_paket, p.status, p.total_berat,
                      p.lokasi_ambil, p.waktu_ambil, p.created_at
               FROM paket_bantuan p
               WHERE p.penerima_id = ?
               ORDER BY p.id DESC""",
            (user["penerima_id"],),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/me/packages/{package_id}")
def my_package_detail(package_id: int, user=penerima_only):
    conn = connect_db()
    try:
        package = conn.execute(
            """SELECT id, kode_paket, status, total_berat, lokasi_ambil,
                      waktu_ambil, created_at
               FROM paket_bantuan WHERE id=? AND penerima_id=?""",
            (package_id, user["penerima_id"]),
        ).fetchone()
        if package is None:
            raise HTTPException(status_code=404, detail="Paket tidak ditemukan.")
        items = conn.execute(
            """SELECT b.nama, b.kategori, b.satuan, ip.jumlah
               FROM item_paket ip JOIN barang_bantuan b ON b.id=ip.barang_id
               WHERE ip.paket_id=? ORDER BY b.nama""",
            (package_id,),
        ).fetchall()
        return {"package": dict(package), "items": [dict(row) for row in items]}
    finally:
        conn.close()

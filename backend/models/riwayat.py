"""Model domain untuk mencatat aktivitas dan perubahan status paket bantuan."""
from __future__ import annotations

from datetime import datetime
from typing import Any


class RiwayatPaket:
    """Merepresentasikan satu catatan aktivitas pada sebuah paket bantuan.

    Atribut disimpan secara private. Nilai waktu dari SQLite (created_at)
    dipetakan menjadi atribut domain ``waktu`` bertipe datetime.
    """

    def __init__(
        self,
        paket_id: int,
        akun_id: int,
        aktivitas: str,
        status_sebelum: str | None = None,
        status_sesudah: str | None = None,
        keterangan: str | None = None,
        waktu: datetime | str | None = None,
        riwayat_id: int | None = None,
    ) -> None:
        if int(paket_id) <= 0 or int(akun_id) <= 0:
            raise ValueError("ID paket dan ID akun harus berupa bilangan positif.")
        aktivitas = str(aktivitas or "").strip()
        if not aktivitas:
            raise ValueError("Aktivitas riwayat wajib diisi.")

        self.__id = int(riwayat_id) if riwayat_id is not None else None
        self.__paket_id = int(paket_id)
        self.__akun_id = int(akun_id)
        self.__aktivitas = aktivitas
        self.__status_sebelum = status_sebelum
        self.__status_sesudah = status_sesudah
        self.__keterangan = keterangan
        self.__waktu = self._parse_waktu(waktu) or datetime.now()

    @staticmethod
    def _parse_waktu(value: datetime | str | None) -> datetime | None:
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError("Format waktu riwayat tidak valid.") from exc

    @property
    def id(self) -> int | None:
        return self.__id

    @property
    def paket_id(self) -> int:
        return self.__paket_id

    @property
    def akun_id(self) -> int:
        return self.__akun_id

    @property
    def aktivitas(self) -> str:
        return self.__aktivitas

    @property
    def status_sebelum(self) -> str | None:
        return self.__status_sebelum

    @property
    def status_sesudah(self) -> str | None:
        return self.__status_sesudah

    @property
    def keterangan(self) -> str | None:
        return self.__keterangan

    @property
    def waktu(self) -> datetime:
        return self.__waktu

    def get_detail(self) -> dict[str, Any]:
        """Mengembalikan detail riwayat dalam bentuk dictionary."""
        return {
            "id": self.__id,
            "paket_id": self.__paket_id,
            "akun_id": self.__akun_id,
            "aktivitas": self.__aktivitas,
            "status_sebelum": self.__status_sebelum,
            "status_sesudah": self.__status_sesudah,
            "keterangan": self.__keterangan,
            "created_at": self.__waktu.isoformat(sep=" ", timespec="seconds"),
        }

    def get_aktivitas(self) -> str:
        return self.__aktivitas

    def get_waktu(self) -> datetime:
        return self.__waktu

    def to_insert_values(self) -> tuple[int, int, str, str | None, str | None, str | None]:
        """Nilai untuk INSERT; waktu dikelola DEFAULT CURRENT_TIMESTAMP SQLite."""
        return (
            self.__paket_id,
            self.__akun_id,
            self.__aktivitas,
            self.__status_sebelum,
            self.__status_sesudah,
            self.__keterangan,
        )

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> "RiwayatPaket":
        """Membentuk objek dari row SQLite atau dictionary hasil query."""
        data = dict(record)
        return cls(
            paket_id=data["paket_id"],
            akun_id=data["akun_id"],
            aktivitas=data["aktivitas"],
            status_sebelum=data.get("status_sebelum"),
            status_sesudah=data.get("status_sesudah"),
            keterangan=data.get("keterangan"),
            waktu=data.get("waktu") or data.get("created_at"),
            riwayat_id=data.get("id"),
        )

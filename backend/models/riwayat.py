"""Model domain untuk mencatat aktivitas dan perubahan status paket bantuan.

Ringkasan konsep OOP pada file ini:
- ENCAPSULATION : semua atribut private (__), dibaca lewat property atau
                  getter, dan tidak ada setter sehingga catatan riwayat
                  tidak bisa diubah setelah dibuat (bersifat audit log).
- PROTECTED     : _parse_waktu adalah metode internal (konvensi satu
                  underscore) untuk mengolah nilai waktu.
- FACTORY METHOD: from_record membentuk objek dari data database.
"""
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
        # Validasi di konstruktor: ID harus positif dan aktivitas tidak
        # boleh kosong, sehingga catatan yang tidak sah tidak pernah terbentuk.
        if int(paket_id) <= 0 or int(akun_id) <= 0:
            raise ValueError("ID paket dan ID akun harus berupa bilangan positif.")
        aktivitas = str(aktivitas or "").strip()
        if not aktivitas:
            raise ValueError("Aktivitas riwayat wajib diisi.")

        # Atribut private (awalan __). riwayat_id bernilai None untuk catatan
        # yang baru dibuat dan belum disimpan ke database.
        self.__id = int(riwayat_id) if riwayat_id is not None else None
        self.__paket_id = int(paket_id)
        self.__akun_id = int(akun_id)
        self.__aktivitas = aktivitas
        self.__status_sebelum = status_sebelum
        self.__status_sesudah = status_sesudah
        self.__keterangan = keterangan
        # Jika waktu tidak diberikan, dipakai waktu saat objek dibuat.
        self.__waktu = self._parse_waktu(waktu) or datetime.now()

    @staticmethod
    def _parse_waktu(value: datetime | str | None) -> datetime | None:
        """Metode protected: mengubah nilai waktu apa pun menjadi datetime."""
        # Menerima None/kosong, objek datetime, atau teks ISO dari SQLite
        # (contoh: "2026-12-15 09:30:00"). Teks yang formatnya salah ditolak.
        if value is None or value == "":
            return None
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except ValueError as exc:
            raise ValueError("Format waktu riwayat tidak valid.") from exc

    # Getter berbentuk property tanpa setter: nilainya hanya bisa dibaca.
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
        # Dipakai untuk menyusun data yang dikirim ke API dan ditampilkan
        # di tabel riwayat aplikasi desktop.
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

    # Getter eksplisit bergaya get_xxx(), melengkapi property di atas.
    def get_aktivitas(self) -> str:
        return self.__aktivitas

    def get_waktu(self) -> datetime:
        return self.__waktu

    def to_insert_values(self) -> tuple[int, int, str, str | None, str | None, str | None]:
        """Nilai untuk INSERT; waktu dikelola DEFAULT CURRENT_TIMESTAMP SQLite."""
        # Urutan tuple harus sama dengan urutan kolom pada perintah INSERT
        # di package_service.py. Waktu sengaja tidak disertakan.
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
        # Factory method (classmethod): menerjemahkan nama kolom database
        # ke parameter konstruktor. Kolom waktu dibaca dari "waktu" atau,
        # jika tidak ada, dari "created_at" milik SQLite.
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
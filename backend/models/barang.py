"""Model domain barang bantuan: enkapsulasi, pewarisan, dan polymorphism."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Any


class BarangBantuan(ABC):
    """Kelas induk abstrak untuk semua jenis barang bantuan.

    Atribut stok dan berat disimpan sebagai private. Perubahan stok harus
    melalui kurangi_stok/tambah_stok agar aturan nilai tidak dilanggar.
    """

    def __init__(self, barang_id: int, nama: str, stok: int,
                 berat_satuan: float, satuan: str = "unit") -> None:
        if stok < 0:
            raise ValueError("Stok tidak boleh negatif.")
        if berat_satuan < 0:
            raise ValueError("Berat satuan tidak boleh negatif.")
        self.__barang_id = int(barang_id)
        self.__nama = str(nama).strip()
        self.__stok = int(stok)
        self.__berat_satuan = float(berat_satuan)
        self.__satuan = str(satuan).strip() or "unit"

    @property
    def barang_id(self) -> int:
        return self.__barang_id

    @property
    def nama(self) -> str:
        return self.__nama

    @property
    def stok(self) -> int:
        return self.__stok

    @property
    def berat_satuan(self) -> float:
        return self.__berat_satuan

    @property
    def satuan(self) -> str:
        return self.__satuan

    def tambah_stok(self, jumlah: int) -> None:
        if jumlah <= 0:
            raise ValueError("Jumlah penambahan stok harus lebih dari nol.")
        self.__stok += int(jumlah)

    def kurangi_stok(self, jumlah: int) -> None:
        if jumlah <= 0:
            raise ValueError("Jumlah pengurangan stok harus lebih dari nol.")
        if jumlah > self.__stok:
            raise ValueError(f"Stok {self.__nama} tidak mencukupi.")
        self.__stok -= int(jumlah)

    @abstractmethod
    def cek_kelayakan(self, item: Any, kebutuhan: list[dict[str, Any]], hari_ini: date) -> list[str]:
        """Aturan kelayakan yang harus diimplementasikan kelas turunan."""


class Makanan(BarangBantuan):
    """Barang makanan dengan pemeriksaan tanggal kedaluwarsa."""

    def __init__(self, *args, tanggal_kedaluwarsa: str | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__tanggal_kedaluwarsa = tanggal_kedaluwarsa

    @property
    def tanggal_kedaluwarsa(self) -> str | None:
        return self.__tanggal_kedaluwarsa

    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        errors = []
        if not self.__tanggal_kedaluwarsa:
            errors.append(f"Tanggal kedaluwarsa {self.nama} belum diisi.")
        else:
            try:
                expiry = date.fromisoformat(self.__tanggal_kedaluwarsa)
                if expiry < hari_ini:
                    errors.append(f"{self.nama} sudah kedaluwarsa.")
            except ValueError:
                errors.append(f"Format tanggal kedaluwarsa {self.nama} harus YYYY-MM-DD.")
        return errors


class Pakaian(BarangBantuan):
    """Barang pakaian dengan pemeriksaan kesesuaian ukuran penerima."""

    def __init__(self, *args, ukuran: str | None = None, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__ukuran = (ukuran or "").strip()

    @property
    def ukuran(self) -> str:
        return self.__ukuran

    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        errors = []
        expected_sizes = set()
        for need in kebutuhan:
            note = (need.get("catatan") or "").strip()
            lower = note.casefold()
            if "ukuran:" in lower:
                size = note[lower.index("ukuran:") + len("ukuran:"):].split()[0].strip(" ,.;")
                if size:
                    expected_sizes.add(size.casefold())
        if expected_sizes and self.__ukuran.casefold() not in expected_sizes:
            expected = ", ".join(sorted(expected_sizes)).upper()
            available = self.__ukuran or "belum diatur"
            errors.append(f"Ukuran {self.nama} tidak sesuai kebutuhan ({expected}; tersedia {available}).")
        return errors


class BarangRapuh(BarangBantuan):
    """Barang rapuh yang dapat mewajibkan penggunaan pelindung."""

    def __init__(self, *args, wajib_pelindung: bool = True, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.__wajib_pelindung = bool(wajib_pelindung)

    @property
    def wajib_pelindung(self) -> bool:
        return self.__wajib_pelindung

    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        if self.__wajib_pelindung and not item.pelindung:
            return [f"{self.nama} wajib menggunakan pelindung."]
        return []


class BarangUmum(BarangBantuan):
    """Barang umum tanpa aturan kelayakan spesifik selain stok dan berat."""

    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        return []


class BarangFactory:
    """Factory sederhana untuk memilih subclass berdasarkan kategori DB."""

    @staticmethod
    def from_record(record: dict[str, Any]) -> BarangBantuan:
        data = dict(record)
        kategori = data.get("kategori")
        common = dict(
            barang_id=data["barang_id"] if "barang_id" in data else data["id"],
            nama=data["nama"],
            stok=data["stok"],
            berat_satuan=data["berat_satuan"],
            satuan=data.get("satuan", "unit"),
        )
        if kategori == "MAKANAN":
            return Makanan(**common, tanggal_kedaluwarsa=data.get("tanggal_kedaluwarsa"))
        if kategori == "PAKAIAN":
            return Pakaian(**common, ukuran=data.get("ukuran"))
        if kategori == "BARANG_RAPUH":
            return BarangRapuh(**common, wajib_pelindung=bool(data.get("wajib_pelindung", 1)))
        return BarangUmum(**common)

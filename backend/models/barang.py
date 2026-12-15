"""Model domain barang bantuan: enkapsulasi, pewarisan, dan polymorphism.

Ringkasan konsep OOP pada file ini:
- ENCAPSULATION : atribut stok, berat, dan data khusus disimpan private (__).
- INHERITANCE   : Makanan, Pakaian, BarangRapuh, dan BarangUmum mewarisi
                  BarangBantuan.
- POLYMORPHISM  : tiap subclass meng-override cek_kelayakan() dengan aturan
                  yang berbeda (method overriding).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import Any


class BarangBantuan(ABC):
    """Kelas induk abstrak untuk semua jenis barang bantuan.

    Atribut stok dan berat disimpan sebagai private. Perubahan stok harus
    melalui kurangi_stok/tambah_stok agar aturan nilai tidak dilanggar.
    """

    # ABC (Abstract Base Class): kelas ini tidak dapat dibuat objeknya
    # langsung. Ia hanya menjadi kerangka bersama bagi semua jenis barang.

    def __init__(self, barang_id: int, nama: str, stok: int,
                 berat_satuan: float, satuan: str = "unit") -> None:
        # Validasi di konstruktor: objek dengan nilai tidak wajar
        # (stok/berat negatif) tidak pernah terbentuk.
        if stok < 0:
            raise ValueError("Stok tidak boleh negatif.")
        if berat_satuan < 0:
            raise ValueError("Berat satuan tidak boleh negatif.")
        # Atribut private (awalan __): tidak dapat diubah langsung dari luar
        # kelas. Akses hanya lewat property (baca) dan metode publik (ubah).
        self.__barang_id = int(barang_id)
        self.__nama = str(nama).strip()
        self.__stok = int(stok)
        self.__berat_satuan = float(berat_satuan)
        self.__satuan = str(satuan).strip() or "unit"

    # Getter berbentuk property tanpa setter: nilainya hanya bisa dibaca.
    # Subclass memakai property ini (mis. self.nama) karena atribut private
    # milik induk tidak dapat diakses langsung dari kelas turunan.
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
        """Satu-satunya jalan menambah stok; jumlah harus positif."""
        if jumlah <= 0:
            raise ValueError("Jumlah penambahan stok harus lebih dari nol.")
        self.__stok += int(jumlah)

    def kurangi_stok(self, jumlah: int) -> None:
        """Mengurangi stok; ditolak bila jumlah nol/negatif atau melebihi stok."""
        if jumlah <= 0:
            raise ValueError("Jumlah pengurangan stok harus lebih dari nol.")
        if jumlah > self.__stok:
            raise ValueError(f"Stok {self.__nama} tidak mencukupi.")
        self.__stok -= int(jumlah)

    # Metode abstrak: induk hanya menetapkan "kontrak"-nya. Setiap subclass
    # WAJIB mengimplementasikan sendiri. Inilah dasar polymorphism pada
    # file ini: pemanggil cukup memanggil cek_kelayakan() tanpa perlu tahu
    # jenis barangnya.
    @abstractmethod
    def cek_kelayakan(self, item: Any, kebutuhan: list[dict[str, Any]], hari_ini: date) -> list[str]:
        """Aturan kelayakan yang harus diimplementasikan kelas turunan."""


class Makanan(BarangBantuan):
    """Barang makanan dengan pemeriksaan tanggal kedaluwarsa."""

    def __init__(self, *args, tanggal_kedaluwarsa: str | None = None, **kwargs) -> None:
        # INHERITANCE: super().__init__ menjalankan konstruktor induk untuk
        # atribut umum (id, nama, stok, berat, satuan). Subclass hanya
        # menambah atribut khususnya sendiri.
        super().__init__(*args, **kwargs)
        self.__tanggal_kedaluwarsa = tanggal_kedaluwarsa

    @property
    def tanggal_kedaluwarsa(self) -> str | None:
        return self.__tanggal_kedaluwarsa

    # METHOD OVERRIDING: aturan khusus makanan, yaitu tanggal kedaluwarsa
    # wajib diisi, berformat YYYY-MM-DD, dan belum lewat dari hari ini.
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

    # METHOD OVERRIDING: aturan khusus pakaian. Ukuran yang diminta dibaca
    # dari catatan kebutuhan penerima (format "ukuran: L"), lalu
    # dibandingkan dengan ukuran barang ini.
    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        errors = []
        expected_sizes = set()
        for need in kebutuhan:
            note = (need.get("catatan") or "").strip()
            lower = note.casefold()
            if "ukuran:" in lower:
                # Ambil kata setelah "ukuran:" sebagai ukuran yang diminta.
                size = note[lower.index("ukuran:") + len("ukuran:"):].split()[0].strip(" ,.;")
                if size:
                    expected_sizes.add(size.casefold())
        # Kesalahan hanya dilaporkan jika penerima memang meminta ukuran
        # tertentu dan ukuran barang ini tidak termasuk di dalamnya.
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

    # METHOD OVERRIDING: aturan khusus barang rapuh. Jika barang ini
    # mewajibkan pelindung tetapi item paket belum memakainya, paket gagal
    # divalidasi.
    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        if self.__wajib_pelindung and not item.pelindung:
            return [f"{self.nama} wajib menggunakan pelindung."]
        return []


class BarangUmum(BarangBantuan):
    """Barang umum tanpa aturan kelayakan spesifik selain stok dan berat."""

    # Implementasi paling sederhana: tidak ada aturan tambahan, sehingga
    # daftar kesalahan selalu kosong.
    def cek_kelayakan(self, item, kebutuhan, hari_ini: date) -> list[str]:
        return []


class BarangFactory:
    """Factory sederhana untuk memilih subclass berdasarkan kategori DB."""

    # Pola Factory: mengubah satu baris data database (dict) menjadi objek
    # subclass yang tepat. Bagian lain program cukup menerima BarangBantuan
    # tanpa perlu mengetahui kelas konkretnya.
    @staticmethod
    def from_record(record: dict[str, Any]) -> BarangBantuan:
        data = dict(record)
        kategori = data.get("kategori")
        # Data umum yang dibutuhkan semua jenis barang. Kolom id bisa
        # bernama "barang_id" atau "id" tergantung asal query.
        common = dict(
            barang_id=data["barang_id"] if "barang_id" in data else data["id"],
            nama=data["nama"],
            stok=data["stok"],
            berat_satuan=data["berat_satuan"],
            satuan=data.get("satuan", "unit"),
        )
        # Pilih subclass sesuai kategori; kategori tak dikenal menjadi
        # BarangUmum.
        if kategori == "MAKANAN":
            return Makanan(**common, tanggal_kedaluwarsa=data.get("tanggal_kedaluwarsa"))
        if kategori == "PAKAIAN":
            return Pakaian(**common, ukuran=data.get("ukuran"))
        if kategori == "BARANG_RAPUH":
            return BarangRapuh(**common, wajib_pelindung=bool(data.get("wajib_pelindung", 1)))
        return BarangUmum(**common)
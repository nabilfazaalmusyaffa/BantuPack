"""Model paket dan item paket dengan komposisi serta enkapsulasi.

Ringkasan konsep OOP pada file ini:
- COMPOSITION   : PaketBantuan memiliki daftar ItemPaket, dan setiap
                  ItemPaket memiliki satu objek BarangBantuan.
- ENCAPSULATION : atribut private (__), property read-only, tuple untuk
                  daftar item, dan metode protected (_) untuk transisi status.
- POLYMORPHISM  : validasi memanggil cek_kelayakan() pada barang tanpa perlu
                  tahu jenis barangnya.
"""
from __future__ import annotations
from datetime import date
from typing import Any
from backend.models.barang import BarangBantuan


class ItemPaket:
    """Baris isi paket yang memiliki tepat satu objek BarangBantuan."""

    def __init__(self, barang: BarangBantuan, jumlah: int,
                 pelindung: bool = False, berat_pelindung: float = 0.0) -> None:
        # Validasi di konstruktor agar item dengan nilai tidak wajar
        # tidak pernah terbentuk.
        if jumlah <= 0:
            raise ValueError("Jumlah item harus lebih dari nol.")
        if berat_pelindung < 0:
            raise ValueError("Berat pelindung tidak boleh negatif.")
        # Atribut private. Objek barang disimpan sebagai referensi
        # (hubungan "has-a"/komposisi), bukan diwarisi.
        self.__barang = barang
        self.__jumlah = int(jumlah)
        self.__pelindung = bool(pelindung)
        self.__berat_pelindung = float(berat_pelindung)

    # Getter berbentuk property tanpa setter: nilainya hanya bisa dibaca.
    @property
    def barang(self) -> BarangBantuan:
        return self.__barang

    @property
    def jumlah(self) -> int:
        return self.__jumlah

    @property
    def pelindung(self) -> bool:
        return self.__pelindung

    @property
    def berat_pelindung(self) -> float:
        return self.__berat_pelindung

    def hitung_berat(self) -> float:
        """Berat item = jumlah x (berat satuan barang + berat pelindung)."""
        return self.__jumlah * (self.__barang.berat_satuan + self.__berat_pelindung)

    def cek_stok(self) -> list[str]:
        """Mengembalikan daftar pesan error; kosong jika stok mencukupi."""
        if self.__barang.stok < self.__jumlah:
            return [f"Stok {self.__barang.nama} tidak cukup (tersedia {self.__barang.stok}, dibutuhkan {self.__jumlah})."]
        return []

    def cek_aturan_barang(self, kebutuhan: list[dict[str, Any]], hari_ini: date) -> list[str]:
        # Pemanggilan metode yang sama pada objek subclass berbeda adalah polymorphism.
        return self.__barang.cek_kelayakan(self, kebutuhan, hari_ini)


class PaketBantuan:
    """Agregat paket yang menyimpan daftar ItemPaket dan mengatur statusnya."""

    # Daftar status yang sah. Dipakai untuk memvalidasi status saat objek dibuat.
    STATUS = {
        "MENUNGGU_DIPROSES", "SEDANG_DISIAPKAN", "SIAP_DIAMBIL", "SUDAH_DITERIMA"
    }

    def __init__(self, paket_id: int, kode_paket: str, batas_berat: float | None = None,
                 status: str = "MENUNGGU_DIPROSES", isi_terkunci: bool = False) -> None:
        if status not in self.STATUS:
            raise ValueError("Status paket tidak dikenal.")
        if batas_berat is not None and batas_berat <= 0:
            raise ValueError("Batas berat harus lebih dari nol.")
        self.__paket_id = int(paket_id)
        self.__kode_paket = str(kode_paket)
        self.__batas_berat = batas_berat
        self.__status = status
        self.__isi_terkunci = bool(isi_terkunci)
        # Struktur data: list yang menyimpan objek ItemPaket (komposisi).
        self.__items: list[ItemPaket] = []

    @property
    def paket_id(self) -> int:
        return self.__paket_id

    @property
    def kode_paket(self) -> str:
        return self.__kode_paket

    @property
    def batas_berat(self) -> float | None:
        return self.__batas_berat

    @property
    def status(self) -> str:
        return self.__status

    @property
    def isi_terkunci(self) -> bool:
        return self.__isi_terkunci

    @property
    def items(self) -> tuple[ItemPaket, ...]:
        # Tuple mencegah pemanggil mengganti list internal secara langsung.
        return tuple(self.__items)

    def tambah_item(self, item: ItemPaket) -> None:
        """Satu-satunya jalan menambah isi paket; ditolak jika terkunci/duplikat."""
        if self.__isi_terkunci:
            raise ValueError("Isi paket sudah dikunci.")
        # Satu jenis barang hanya boleh muncul satu kali dalam paket.
        if any(existing.barang.barang_id == item.barang.barang_id for existing in self.__items):
            raise ValueError("Barang yang sama sudah ada di dalam paket.")
        self.__items.append(item)

    def hitung_berat(self) -> float:
        """Total berat seluruh item, dibulatkan 3 angka di belakang koma."""
        return round(sum(item.hitung_berat() for item in self.__items), 3)

    def validasi(self, kebutuhan: list[dict[str, Any]], hari_ini: date | None = None) -> dict[str, Any]:
        """Memeriksa kelayakan paket dan mengumpulkan SEMUA alasan gagal.

        Hasil berupa dict: lolos (bool), total_berat, dan daftar errors.
        Metode ini hanya memeriksa; tidak mengubah stok maupun status.
        """
        today = hari_ini or date.today()
        errors: list[str] = []
        if not self.__items:
            errors.append("Paket belum memiliki barang.")

        # Tahap 1: periksa tiap item (stok dan aturan khusus jenis barang).
        for item in self.__items:
            errors.extend(item.cek_stok())
            # Cocokkan item dengan kebutuhan penerima, lewat id barang jika
            # ada, atau lewat nama kebutuhan jika tidak.
            matched = []
            for need in kebutuhan:
                need_id = need.get("barang_id")
                same = (need_id == item.barang.barang_id) if need_id is not None else (
                    str(need.get("nama_kebutuhan", "")).strip().casefold() == item.barang.nama.casefold()
                )
                if same:
                    matched.append(need)
            # Polymorphism: aturan berbeda dijalankan sesuai jenis barang
            # (kedaluwarsa, ukuran, pelindung, dst).
            errors.extend(item.cek_aturan_barang(matched, today))

        if not kebutuhan:
            errors.append("Kebutuhan penerima belum dicatat. Tambahkan kebutuhan sebelum validasi paket.")

        # Tahap 2: pastikan setiap kebutuhan penerima terpenuhi jumlahnya.
        for need in kebutuhan:
            target_id = need.get("barang_id")
            if target_id is not None:
                packed = sum(x.jumlah for x in self.__items if x.barang.barang_id == target_id)
            else:
                target_name = str(need.get("nama_kebutuhan", "")).strip().casefold()
                packed = sum(x.jumlah for x in self.__items if x.barang.nama.casefold() == target_name)
            required = float(need.get("jumlah", 0))
            if packed < required:
                errors.append(
                    f"Kebutuhan {need['nama_kebutuhan']} belum terpenuhi: kurang {required - packed:g} {need.get('satuan', '')}."
                )

        # Tahap 3: periksa batas berat paket (jika ditetapkan).
        total = self.hitung_berat()
        if self.__batas_berat is not None and total > self.__batas_berat:
            errors.append(f"Berat paket {total:.2f} kg melebihi batas {self.__batas_berat:.2f} kg.")
        return {"lolos": not errors, "total_berat": total, "errors": errors}

    def _validasi_transisi_status(self, status_tujuan: str) -> None:
        """Metode protected (konvensi satu underscore) untuk validasi transisi."""
        # Peta alur status yang diizinkan (state machine sederhana):
        # MENUNGGU_DIPROSES -> SEDANG_DISIAPKAN -> SIAP_DIAMBIL -> SUDAH_DITERIMA.
        # Status tidak boleh melompat atau mundur.
        allowed = {
            "MENUNGGU_DIPROSES": {"SEDANG_DISIAPKAN"},
            "SEDANG_DISIAPKAN": {"SIAP_DIAMBIL"},
            "SIAP_DIAMBIL": {"SUDAH_DITERIMA"},
            "SUDAH_DITERIMA": set(),
        }
        if status_tujuan not in allowed[self.__status]:
            raise ValueError(f"Transisi {self.__status} ke {status_tujuan} tidak diizinkan.")

    def mulai_penyiapan(self) -> None:
        self._validasi_transisi_status("SEDANG_DISIAPKAN")
        self.__status = "SEDANG_DISIAPKAN"

    def kunci_isi(self) -> None:
        """Mengunci isi paket (dipanggil saat konfirmasi); tambah_item ditolak setelahnya."""
        self.__isi_terkunci = True

    def tandai_siap_diambil(self) -> None:
        # Paket wajib sudah dikonfirmasi (terkunci) sebelum siap diambil.
        if not self.__isi_terkunci:
            raise ValueError("Paket harus dikonfirmasi sebelum ditandai siap diambil.")
        self._validasi_transisi_status("SIAP_DIAMBIL")
        self.__status = "SIAP_DIAMBIL"

    def tandai_sudah_diterima(self) -> None:
        self._validasi_transisi_status("SUDAH_DITERIMA")
        self.__status = "SUDAH_DITERIMA"
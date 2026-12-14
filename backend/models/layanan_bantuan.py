"""Layanan aplikasi yang menghubungkan model domain dengan alur bisnis."""
from datetime import date
from typing import Any

from backend.models.barang import BarangFactory
from backend.models.paket import ItemPaket, PaketBantuan
from backend.models.riwayat import RiwayatPaket


class LayananBantuan:
    """Facade untuk proses domain paket dan pengelolaan objek riwayat."""

    def __init__(self) -> None:
        self.__riwayat: list[RiwayatPaket] = []

    def catat_riwayat(
        self,
        paket_id: int,
        akun_id: int,
        aktivitas: str,
        status_sebelum: str | None = None,
        status_sesudah: str | None = None,
        keterangan: str | None = None,
    ) -> RiwayatPaket:
        """Membuat dan menyimpan objek riwayat di layanan saat ini."""
        riwayat = RiwayatPaket(
            paket_id=paket_id,
            akun_id=akun_id,
            aktivitas=aktivitas,
            status_sebelum=status_sebelum,
            status_sesudah=status_sesudah,
            keterangan=keterangan,
        )
        self.__riwayat.append(riwayat)
        return riwayat

    def muat_riwayat(self, records: list[dict[str, Any]]) -> None:
        """Memuat catatan hasil query database ke koleksi domain."""
        self.__riwayat = [RiwayatPaket.from_record(record) for record in records]

    def lihat_riwayat(
        self,
        akun_id: int | None = None,
        paket_id: int | None = None,
    ) -> list[RiwayatPaket]:
        """Mengambil riwayat dari koleksi, opsional disaring per akun/paket."""
        return [
            item for item in self.__riwayat
            if (akun_id is None or item.akun_id == akun_id)
            and (paket_id is None or item.paket_id == paket_id)
        ]

    def validasi_dari_data(self, paket_record: dict[str, Any],
                           item_records: list[dict[str, Any]],
                           kebutuhan_records: list[dict[str, Any]],
                           hari_ini: date | None = None) -> dict[str, Any]:
        paket = PaketBantuan(
            paket_id=paket_record["id"],
            kode_paket=paket_record["kode_paket"],
            batas_berat=paket_record.get("batas_berat"),
            status=paket_record.get("status", "MENUNGGU_DIPROSES"),
            isi_terkunci=bool(paket_record.get("isi_terkunci", 0)),
        )
        for record in item_records:
            barang = BarangFactory.from_record(record)
            paket.tambah_item(ItemPaket(
                barang=barang,
                jumlah=record["jumlah"],
                pelindung=bool(record.get("pelindung", 0)),
                berat_pelindung=record.get("berat_pelindung", 0),
            ))
        return paket.validasi(kebutuhan_records, hari_ini=hari_ini)

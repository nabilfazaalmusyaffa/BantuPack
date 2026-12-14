"""Model Penerima dan kebutuhan bantuan."""

class KebutuhanPenerima:
    def __init__(self, nama_kebutuhan: str, jumlah: float, satuan: str,
                 barang_id: int | None = None, catatan: str | None = None) -> None:
        nama = nama_kebutuhan.strip()
        unit = satuan.strip()
        if not nama or not unit or jumlah <= 0:
            raise ValueError("Nama kebutuhan, jumlah, dan satuan harus valid.")
        self.__nama_kebutuhan = nama
        self.__jumlah = float(jumlah)
        self.__satuan = unit
        self.__barang_id = barang_id
        self.__catatan = catatan

    @property
    def nama_kebutuhan(self) -> str:
        return self.__nama_kebutuhan

    @property
    def jumlah(self) -> float:
        return self.__jumlah

    @property
    def satuan(self) -> str:
        return self.__satuan

    @property
    def barang_id(self) -> int | None:
        return self.__barang_id

    @property
    def catatan(self) -> str | None:
        return self.__catatan


class Penerima:
    def __init__(self, kode_penerima: str, nama: str, no_hp: str = "", alamat: str = "") -> None:
        if not kode_penerima.strip() or not nama.strip():
            raise ValueError("Kode dan nama penerima wajib diisi.")
        self.__kode_penerima = kode_penerima.strip()
        self.__nama = nama.strip()
        self.__no_hp = no_hp.strip()
        self.__alamat = alamat.strip()
        self.__kebutuhan: list[KebutuhanPenerima] = []

    @property
    def kode_penerima(self) -> str:
        return self.__kode_penerima

    @property
    def nama(self) -> str:
        return self.__nama

    @property
    def no_hp(self) -> str:
        return self.__no_hp

    @property
    def alamat(self) -> str:
        return self.__alamat

    @property
    def kebutuhan(self) -> tuple[KebutuhanPenerima, ...]:
        return tuple(self.__kebutuhan)

    def tambah_kebutuhan(self, kebutuhan: KebutuhanPenerima) -> None:
        self.__kebutuhan.append(kebutuhan)

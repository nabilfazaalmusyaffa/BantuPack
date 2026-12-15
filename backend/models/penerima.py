"""Model Penerima dan kebutuhan bantuan.

Ringkasan konsep OOP pada file ini:
- ENCAPSULATION : atribut private (__), property read-only, dan tuple untuk
                  daftar kebutuhan agar list internal tidak diubah langsung.
- COMPOSITION   : Penerima memiliki daftar KebutuhanPenerima.
"""

class KebutuhanPenerima:
    """Satu baris kebutuhan bantuan milik seorang penerima.

    Contoh: beras 5 kg, atau pakaian dengan catatan "ukuran: L".
    """

    def __init__(self, nama_kebutuhan: str, jumlah: float, satuan: str,
                 barang_id: int | None = None, catatan: str | None = None) -> None:
        # Validasi di konstruktor: kebutuhan tanpa nama, satuan, atau jumlah
        # positif tidak pernah terbentuk.
        nama = nama_kebutuhan.strip()
        unit = satuan.strip()
        if not nama or not unit or jumlah <= 0:
            raise ValueError("Nama kebutuhan, jumlah, dan satuan harus valid.")
        # Atribut private (awalan __), hanya bisa dibaca lewat property.
        self.__nama_kebutuhan = nama
        self.__jumlah = float(jumlah)
        self.__satuan = unit
        # barang_id opsional: jika diisi, kebutuhan dikaitkan ke barang
        # tertentu lewat id-nya (bukan lewat objek BarangBantuan langsung).
        self.__barang_id = barang_id
        # Catatan bebas, mis. "ukuran: L", yang dibaca saat pemeriksaan
        # kelayakan pakaian.
        self.__catatan = catatan

    # Getter berbentuk property tanpa setter: nilainya hanya bisa dibaca.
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
    """Data penerima bantuan beserta daftar kebutuhannya."""

    def __init__(self, kode_penerima: str, nama: str, no_hp: str = "", alamat: str = "") -> None:
        # Kode dan nama wajib diisi; nomor HP dan alamat boleh kosong.
        if not kode_penerima.strip() or not nama.strip():
            raise ValueError("Kode dan nama penerima wajib diisi.")
        self.__kode_penerima = kode_penerima.strip()
        self.__nama = nama.strip()
        self.__no_hp = no_hp.strip()
        self.__alamat = alamat.strip()
        # Struktur data: list yang menyimpan objek KebutuhanPenerima
        # (komposisi). Bersifat private agar hanya diubah lewat
        # tambah_kebutuhan().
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
        # Mengembalikan tuple (tidak bisa diubah) sehingga pemanggil tidak
        # dapat menambah/menghapus isi list internal secara langsung.
        return tuple(self.__kebutuhan)

    def tambah_kebutuhan(self, kebutuhan: KebutuhanPenerima) -> None:
        """Satu-satunya jalan menambah kebutuhan ke penerima ini."""
        self.__kebutuhan.append(kebutuhan)
"""Model akun dan pembatasan peran.

Kelas Akun menerapkan ENCAPSULATION: data penting disimpan sebagai atribut
private dan hanya bisa dibaca lewat property, sehingga tidak dapat diubah
sembarangan dari luar kelas.
"""

class Akun:
    # Daftar peran yang diizinkan. Dipakai bersama oleh semua objek Akun
    # (atribut kelas), sehingga aturan peran hanya didefinisikan satu kali.
    ROLE_VALID = {"PETUGAS", "PENERIMA"}

    def __init__(self, username: str, role: str, penerima_id: int | None = None) -> None:
        # Validasi dilakukan di konstruktor agar objek Akun yang tidak valid
        # tidak pernah terbentuk (data selalu konsisten sejak dibuat).
        username = username.strip()
        if not username:
            raise ValueError("Username tidak boleh kosong.")
        if role not in self.ROLE_VALID:
            raise ValueError("Role akun tidak dikenal.")
        # Aturan relasi: akun Penerima wajib terhubung ke data penerima,
        # sedangkan akun Petugas tidak boleh terhubung ke penerima mana pun.
        if role == "PENERIMA" and penerima_id is None:
            raise ValueError("Akun Penerima harus terhubung ke data penerima.")
        if role == "PETUGAS" and penerima_id is not None:
            raise ValueError("Akun Petugas tidak boleh memiliki penerima_id.")

        # Atribut private (awalan __): Python mengubah namanya secara internal
        # (name mangling), sehingga tidak bisa diakses langsung dari luar kelas.
        self.__username = username
        self.__role = role
        self.__penerima_id = penerima_id

    # Getter berbentuk property tanpa setter: nilainya hanya bisa dibaca,
    # tidak bisa diganti setelah objek dibuat (read-only).
    @property
    def username(self) -> str:
        return self.__username

    @property
    def role(self) -> str:
        return self.__role

    @property
    def penerima_id(self) -> int | None:
        return self.__penerima_id

    def boleh_mengelola(self) -> bool:
        """Hanya Petugas yang boleh mengelola barang, penerima, dan paket."""
        return self.__role == "PETUGAS"

    def boleh_melihat_paket(self, penerima_id: int) -> bool:
        """Petugas boleh melihat semua paket; Penerima hanya paket miliknya."""
        return self.__role == "PETUGAS" or self.__penerima_id == penerima_id
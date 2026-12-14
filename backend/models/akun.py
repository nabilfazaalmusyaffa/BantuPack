"""Model akun dan pembatasan peran."""

class Akun:
    ROLE_VALID = {"PETUGAS", "PENERIMA"}

    def __init__(self, username: str, role: str, penerima_id: int | None = None) -> None:
        username = username.strip()
        if not username:
            raise ValueError("Username tidak boleh kosong.")
        if role not in self.ROLE_VALID:
            raise ValueError("Role akun tidak dikenal.")
        if role == "PENERIMA" and penerima_id is None:
            raise ValueError("Akun Penerima harus terhubung ke data penerima.")
        if role == "PETUGAS" and penerima_id is not None:
            raise ValueError("Akun Petugas tidak boleh memiliki penerima_id.")
        self.__username = username
        self.__role = role
        self.__penerima_id = penerima_id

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
        return self.__role == "PETUGAS"

    def boleh_melihat_paket(self, penerima_id: int) -> bool:
        return self.__role == "PETUGAS" or self.__penerima_id == penerima_id

"""Pengujian konsep OOP dan aturan validasi domain BantuPack."""
from datetime import date

import pytest

from backend.models import (
    Akun, Penerima, KebutuhanPenerima, BarangBantuan, Makanan,
    Pakaian, BarangRapuh, BarangUmum, BarangFactory, ItemPaket,
    PaketBantuan, LayananBantuan, RiwayatPaket,
)


def test_encapsulation_barang_and_akun():
    item = BarangUmum(1, "Beras", 10, 1.0, "kg")
    assert item.stok == 10
    item.kurangi_stok(3)
    assert item.stok == 7
    with pytest.raises(ValueError):
        item.kurangi_stok(99)
    # Atribut privat tidak diekspos sebagai nama publik.
    assert not hasattr(item, "__stok")
    account = Akun("andi", "PENERIMA", penerima_id=4)
    assert account.boleh_melihat_paket(4)
    assert not account.boleh_melihat_paket(5)
    assert not account.boleh_mengelola()


def test_inheritance_and_polymorphism_distinct_rules():
    assert issubclass(Makanan, BarangBantuan)
    assert issubclass(Pakaian, BarangBantuan)
    assert issubclass(BarangRapuh, BarangBantuan)
    food = Makanan(1, "Susu", 5, 1.0, "kotak", tanggal_kedaluwarsa="2020-01-01")
    clothes = Pakaian(2, "Kaos", 5, 0.3, "pcs", ukuran="M")
    fragile = BarangRapuh(3, "Gelas", 5, 0.2, "pcs", wajib_pelindung=True)
    today = date(2026, 12, 4)
    assert "kedaluwarsa" in food.cek_kelayakan(ItemPaket(food, 1), [], today)[0]
    need = [{"nama_kebutuhan": "Kaos", "catatan": "ukuran: L", "barang_id": 2}]
    assert "Ukuran" in clothes.cek_kelayakan(ItemPaket(clothes, 1), need, today)[0]
    assert "pelindung" in fragile.cek_kelayakan(ItemPaket(fragile, 1), [], today)[0]


def test_factory_returns_correct_subclass():
    model = BarangFactory.from_record({
        "barang_id": 1, "nama": "Beras", "stok": 20,
        "berat_satuan": 1.0, "satuan": "kg", "kategori": "MAKANAN",
        "tanggal_kedaluwarsa": "2027-12-31",
    })
    assert isinstance(model, Makanan)


def test_package_validates_needs_weight_and_item_rules():
    rice = BarangUmum(1, "Beras", 20, 1.0, "kg")
    food = Makanan(2, "Sarden", 20, 0.4, "kaleng", tanggal_kedaluwarsa="2027-12-31")
    fragile = BarangRapuh(3, "Gelas", 20, 0.2, "pcs", wajib_pelindung=True)
    package = PaketBantuan(1, "PKT-001", batas_berat=8.0, status="SEDANG_DISIAPKAN")
    package.tambah_item(ItemPaket(rice, 5))
    package.tambah_item(ItemPaket(food, 2))
    package.tambah_item(ItemPaket(fragile, 1, pelindung=True, berat_pelindung=0.1))
    needs = [
        {"barang_id": 1, "nama_kebutuhan": "Beras", "jumlah": 5, "satuan": "kg"},
        {"barang_id": 2, "nama_kebutuhan": "Sarden", "jumlah": 2, "satuan": "kaleng"},
        {"barang_id": 3, "nama_kebutuhan": "Gelas", "jumlah": 1, "satuan": "pcs"},
    ]
    result = package.validasi(needs, hari_ini=date(2026, 12, 4))
    assert result["lolos"] is True
    assert result["total_berat"] == 6.1


def test_package_reports_missing_need_and_fragile_protection():
    glass = BarangRapuh(3, "Gelas", 4, 0.2, "pcs", wajib_pelindung=True)
    package = PaketBantuan(2, "PKT-002", batas_berat=3.0)
    package.tambah_item(ItemPaket(glass, 1, pelindung=False))
    needs = [{"barang_id": 3, "nama_kebutuhan": "Gelas", "jumlah": 2, "satuan": "pcs"}]
    result = package.validasi(needs, hari_ini=date(2026, 12, 4))
    assert result["lolos"] is False
    assert any("pelindung" in error for error in result["errors"])
    assert any("kurang" in error for error in result["errors"])


def test_recipient_encapsulates_needs_as_list_view():
    recipient = Penerima("P001", "Andi")
    recipient.tambah_kebutuhan(KebutuhanPenerima("Beras", 5, "kg"))
    assert len(recipient.kebutuhan) == 1
    assert isinstance(recipient.kebutuhan, tuple)


def test_service_facade_builds_domain_objects_and_validates():
    service = LayananBantuan()
    result = service.validasi_dari_data(
        paket_record={"id": 1, "kode_paket": "PKT-003", "batas_berat": 5,
                      "status": "SEDANG_DISIAPKAN", "isi_terkunci": 0},
        item_records=[{"barang_id": 10, "nama": "Beras", "kategori": "LAINNYA",
                       "stok": 10, "berat_satuan": 1, "satuan": "kg",
                       "jumlah": 2, "pelindung": 0, "berat_pelindung": 0}],
        kebutuhan_records=[{"barang_id": 10, "nama_kebutuhan": "Beras", "jumlah": 2,
                             "satuan": "kg", "catatan": None}],
        hari_ini=date(2026, 12, 4),
    )
    assert result == {"lolos": True, "total_berat": 2.0, "errors": []}


def test_riwayat_paket_encapsulation_and_service_collection():
    service = LayananBantuan()
    created = service.catat_riwayat(
        paket_id=7,
        akun_id=3,
        aktivitas="PAKET_DIKONFIRMASI",
        status_sebelum="SEDANG_DISIAPKAN",
        status_sesudah="SEDANG_DISIAPKAN",
        keterangan="Isi paket dikunci dan stok dikurangi.",
    )
    assert isinstance(created, RiwayatPaket)
    assert created.get_aktivitas() == "PAKET_DIKONFIRMASI"
    assert created.get_waktu() is not None
    assert created.get_detail()["paket_id"] == 7
    assert len(service.lihat_riwayat(akun_id=3)) == 1
    assert service.lihat_riwayat(akun_id=99) == []

    service.muat_riwayat([{
        "id": 12,
        "paket_id": 7,
        "akun_id": 3,
        "aktivitas": "BANTUAN_DISERAHKAN",
        "status_sebelum": "SIAP_DIAMBIL",
        "status_sesudah": "SUDAH_DITERIMA",
        "keterangan": "Bantuan telah diserahkan.",
        "created_at": "2026-12-04 12:30:00",
    }])
    loaded = service.lihat_riwayat(paket_id=7)
    assert len(loaded) == 1
    assert loaded[0].id == 12
    assert loaded[0].get_waktu().isoformat(sep=" ") == "2026-12-04 12:30:00"

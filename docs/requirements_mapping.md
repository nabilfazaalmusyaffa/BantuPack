# Pemetaan Ketentuan UAS ke Implementasi BantuPack

| Ketentuan UAS PBO | Implementasi BantuPack | Lokasi bukti |
|---|---|---|
| Mengembangkan aplikasi berbasis OOP | Model domain dan layanan validasi di backend | `backend/models/`, `backend/services/package_service.py` |
| Encapsulation | Atribut `__private`, property, metode mutator | `barang.py`, `paket.py`, `penerima.py`, `akun.py` |
| Inheritance | `Makanan`, `Pakaian`, `BarangRapuh`, `BarangUmum` mewarisi `BarangBantuan` | `backend/models/barang.py` |
| Polymorphism | Overriding `cek_kelayakan()` pada setiap subclass | `backend/models/barang.py`, `paket.py` |
| Struktur data | List item paket, list kebutuhan penerima, dan koleksi riwayat | `backend/models/paket.py`, `penerima.py`, `layanan_bantuan.py` |
| Interaksi intuitif | Desktop Petugas dan portal web Penerima | `desktop_petugas/`, `web_penerima/` |
| Class diagram | Diagram editable dan ekspor gambar; mencakup model riwayat paket | `docs/class_diagram.drawio`, `docs/class_diagram.png`, `backend/models/riwayat.py` |
| Alur aplikasi | Workflow petugas dan penerima | `docs/workflow.dot` |
| Kode modular dan komentar | Pemisahan API, services, models, database | folder `backend/` |
| Dokumentasi konsep OOP | Laporan proyek (di luar repositori, dikumpulkan terpisah) | laporan final |
| Screenshot aplikasi | Panduan bukti screenshot runtime | `docs/SCREENSHOT_GUIDE.md` |
| Fungsionalitas berjalan | Uji domain dan workflow paket | `tests/test_domain_oop.py`, `tests/test_workflow.py` |
| Git dan commit log | Panduan commit terstruktur | `docs/GIT_COMMIT_GUIDE.md` |

## Pemetaan bobot penilaian menurut dokumen UAS

- Konsep OOP: 30% (Encapsulation 10%, Inheritance 10%, Polymorphism 10%).
- Fungsionalitas aplikasi dan keterbacaan kode: 20%.
- Dokumentasi: 40% (Class Diagram 15%, Laporan 25%).
- Tambahan nilai kreativitas: 30% (Keunikan Ide 10%, Integrasi Fitur Tambahan 10%, Desain dan Interaksi 10%).

Nilai kreativitas tertulis sebagai tambahan nilai pada dokumen UAS, bukan bagian dari penjumlahan komponen utama 90%.

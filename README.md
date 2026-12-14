# BantuPack - Proyek UAS Pemrograman Berorientasi Objek

**Aplikasi Penyusunan dan Pemeriksaan Paket Bantuan untuk Panitia Bakti Sosial Kampus**

BantuPack membantu petugas mencocokkan kebutuhan penerima dengan isi paket, stok, kelayakan barang, serta batas berat. Sistem memiliki dua peran sesuai keputusan rancangan proyek:

- **Petugas Bantuan** menggunakan aplikasi desktop Python + CustomTkinter untuk mengelola barang, penerima, kebutuhan, paket, validasi, pengambilan, dan penyerahan.
- **Penerima Bantuan** menggunakan portal web responsif di HP/browser untuk melihat status, isi paket, lokasi, dan waktu pengambilan miliknya sendiri.

Arsitektur: **Desktop/Web -> FastAPI -> Model Domain OOP -> SQLite**. File database hanya diakses backend, bukan dibuka langsung oleh aplikasi klien.

## 1. Persyaratan

- Windows 10/11, macOS 13+, atau Linux (Ubuntu 20.04+)
- Python 3.10 atau lebih baru (proyek ini disiapkan dan diuji sintaks dengan Python 3.13; Python 3.14 pada laptop pengguna juga dapat digunakan selama dependensi terpasang)
- Koneksi internet saat instalasi library
- HP dan laptop pada Wi-Fi yang sama untuk demo portal penerima melalui jaringan lokal

## 2. Instalasi pertama

1. Ekstrak ZIP ke folder baru, misalnya `D:\Project\BantuPack_UAS_Final`.
2. Buka folder tersebut melalui VS Code.
3. Jalankan `setup.bat` satu kali. Script membuat `.venv`, menginstal dependensi, menghasilkan `.env` dengan secret key acak bila belum ada, dan membuat 10 tabel SQLite.
4. Jalankan `create_admin.bat` untuk membuat akun Petugas. Password dimasukkan secara tersembunyi dan disimpan sebagai hash.

Jangan mengganti atau membagikan `.env`. Jangan mengunggah `.env` dan file database ke Git.

## 3. Menjalankan aplikasi

1. Jalankan `run_backend.bat`; biarkan jendela server terbuka.
2. Jalankan `run_desktop.bat` pada terminal/jendela lain untuk membuka aplikasi Petugas.
3. Login desktop menggunakan akun Petugas yang dibuat pada langkah instalasi.
4. Portal Penerima pada komputer tersedia di `http://127.0.0.1:8000`.
5. Dokumentasi API (Swagger) tersedia di `http://127.0.0.1:8000/docs`.
6. Pemeriksaan server tersedia di `http://127.0.0.1:8000/health`.
7. (Opsional) Jalankan `seed_demo.bat` untuk membuat barang dan penerima contoh. Gunakan hanya database demo; skrip meminta password awal akun penerima dan tidak menampilkan password tersebut.

### Mengakses portal Penerima dari HP di Wi-Fi yang sama

1. Hubungkan HP dan laptop ke jaringan Wi-Fi yang sama.
2. Jalankan `ipconfig` di laptop dan catat IPv4 Address adaptor Wi-Fi.
3. Buka `http://IP-LAPTOP:8000` pada browser HP (ganti dengan IP aktual laptop).
4. Jika Windows Firewall meminta izin, izinkan Python/Uvicorn pada jaringan **Private** saja.
5. Petugas membuat akun Penerima melalui tab Penerima pada aplikasi desktop. Berikan username/password awal kepada penerima secara aman. Jika perlu data latihan, jalankan `seed_demo.bat` sekali pada database kosong.
6. Penerima login dan mengganti password awal sebelum melihat paket.

Akses Wi-Fi lokal untuk demo kelas. Penggunaan melalui internet memerlukan server yang di-deploy dengan HTTPS dan konfigurasi keamanan/backup yang sesuai.

### Menjalankan di macOS dan Linux

File `.bat` hanya berlaku untuk Windows (batch script). Di macOS dan Linux jalankan perintah Python-nya langsung dari terminal, dari folder proyek BantuPack:

```bash
# 1) Instalasi pertama (sekali saja) — pengganti setup.bat
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
cp .env.example .env 2>/dev/null || ./.venv/bin/python -c "import secrets; open('.env','w').write('BANTUPACK_SECRET_KEY='+secrets.token_urlsafe(48)+'\n')"   # lewati jika .env sudah ada
./.venv/bin/python -m backend.database.db   # membuat 10 tabel SQLite

# 2) Buat akun Petugas — pengganti create_admin.bat
./.venv/bin/python -m backend.create_admin

# 3) Jalankan server backend — pengganti run_backend.bat (biarkan terminal terbuka)
./.venv/bin/python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Perintah lain di terminal terpisah:

```bash
# Buka aplikasi desktop Petugas — pengganti run_desktop.bat
./.venv/bin/python -m desktop_petugas.app

# Data contoh — pengganti seed_demo.bat (hanya pada database kosong)
./.venv/bin/python -m backend.seed_demo

# Jalankan pengujian — pengganti run_tests.bat
./.venv/bin/pip install pytest && ./.venv/bin/python -m pytest -q
```

Catatan macOS/Linux:

- Jika `python3 -m venv` gagal di Linux, pasang dulu `python3-venv` (Ubuntu/Debian: `sudo apt install python3-venv`).
- Portal Penerima tetap di `http://127.0.0.1:8000`, Swagger di `http://127.0.0.1:8000/docs`.
- Untuk demo dari HP, gunakan IP laptop (macOS: `ipconfig getifaddr en0`; Linux: `hostname -I`) alih-alih `ipconfig`.

## 4. Alur kerja utama

1. Petugas login.
2. Petugas mencatat barang: kode, nama, kategori, stok, satuan, dan berat. Makanan wajib memiliki tanggal kedaluwarsa; pakaian wajib memiliki ukuran; barang rapuh dapat diwajibkan pelindung.
3. Petugas mendaftarkan penerima beserta akun login, lalu mencatat kebutuhan penerima.
4. Petugas membuat paket untuk satu penerima dan menambahkan barang serta jumlah.
5. Petugas memulai penyiapan lalu menjalankan validasi.
6. Jika gagal, sistem menampilkan alasan dan stok tidak berubah. Petugas memperbaiki isi paket dan memeriksa kembali.
7. Jika lolos, petugas mengonfirmasi dalam satu transaksi: stok dikurangi sekali, isi paket dikunci, hasil dan riwayat disimpan. Status tetap **Sedang disiapkan**.
8. Setelah pengemasan selesai, petugas mengatur lokasi dan waktu pengambilan lalu menandai paket **Siap diambil**.
9. Setelah bantuan benar-benar diserahkan, petugas mencatat **Sudah diterima**.
10. Penerima login dari portal web dan hanya melihat paket yang terhubung ke akun miliknya.

## 5. Konsep OOP yang diwujudkan di kode

Implementasi utama berada pada `backend/models/` dan dipakai oleh layanan validasi di `backend/services/package_service.py`.

- **Encapsulation:** atribut penting menggunakan `__private`, diakses melalui property/getter dan diubah melalui metode publik seperti `kurangi_stok()`, `tambah_stok()`, `tambah_item()`, dan `kunci_isi()`. Metode `_validasi_transisi_status()` menunjukkan konvensi protected Python.
- **Inheritance:** kelas abstrak `BarangBantuan` diturunkan oleh `Makanan`, `Pakaian`, `BarangRapuh`, dan `BarangUmum`.
- **Polymorphism / method overriding:** tiap subclass mengimplementasikan `cek_kelayakan()` dengan aturan berbeda; `ItemPaket` memanggil metode sama tanpa perlu mengetahui subclass konkret.
- **Struktur data:** `PaketBantuan` menyimpan `list[ItemPaket]`; `Penerima` menyimpan list kebutuhan dan menyediakan tampilan tuple agar list internal tidak dapat diubah langsung.

Lihat `docs/class_diagram.drawio` (editable) dan `docs/class_diagram.png` untuk uraian lengkap.

## 6. Database

SQLite terdiri dari 10 tabel: `akun`, `penerima`, `kebutuhan_penerima`, `barang_bantuan`, `detail_makanan`, `detail_pakaian`, `detail_barang_rapuh`, `paket_bantuan`, `item_paket`, dan `riwayat_paket`.

Aturan penting:

- Akun Penerima mempunyai `penerima_id`; akun Petugas tidak mempunyai `penerima_id`.
- Query portal penerima selalu membatasi hasil ke `penerima_id` pada token aktif.
- Pengurangan stok dilakukan dalam transaksi `BEGIN IMMEDIATE`, diperiksa ulang terhadap stok saat ini, dan dilindungi flag `stok_dikurangi` agar konfirmasi tidak mengurangi dua kali.
- Paket yang sudah dikonfirmasi tidak dapat diubah.

## 7. Pengujian

Jalankan `run_tests.bat` untuk memasang dependensi pengujian dan menjalankan test. Pengujian model/workflow yang disertakan mencakup:

- encapsulation dan kontrol akses
- inheritance dan polymorphism
- factory subclass barang
- pemeriksaan kedaluwarsa, ukuran, pelindung, stok, kebutuhan, dan batas berat
- workflow paket dari dibuat sampai sudah diterima
- stok hanya berkurang sekali pada konfirmasi

Perintah manual:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Setelah dependensi aplikasi terpasang, pemeriksaan tambahan password/JWT dapat dijalankan dengan `.venv\Scripts\python.exe tests\smoke_check.py`.

## 8. Dokumentasi dan bahan UAS

- `docs/laporan/Kelompok 4_039_054_056_BantuPack_2025B.pdf` - laporan proyek (rubrik UAS meminta dokumentasi PDF di dalam repositori)
- `docs/laporan/gambar/` - figur laporan: class diagram, activity diagram petugas/penerima, menu desktop
- `docs/class_diagram.drawio` - class diagram yang dapat diedit di diagrams.net
- `docs/class_diagram.png` dan `.svg` - ekspor diagram
- `docs/architecture.dot` - arsitektur sistem (format dot, render via Graphviz)
- `docs/workflow.dot` - alur proses utama (format dot, render via Graphviz)
- `docs/GIT_COMMIT_GUIDE.md` - contoh urutan commit
- `docs/SCREENSHOT_GUIDE.md` - daftar screenshot implementasi yang harus diambil dari laptop kelompok

**Penting untuk pengumpulan:** pedoman UAS meminta screenshot aplikasi yang benar-benar berjalan. Ambil screenshot runtime sesuai `docs/SCREENSHOT_GUIDE.md` setelah menjalankan aplikasi di Windows, kemudian sisipkan ke laporan final sebelum diunggah. Gambar UI pada proposal hanya referensi visual, bukan bukti runtime.

## 9. Batasan MVP

- Akun Penerima dibuat oleh Petugas; pemberitahuan username/password awal dikirim manual.
- Portal Penerima digunakan melalui jaringan lokal saat demo. Untuk internet publik diperlukan deployment HTTPS.
- Belum ada integrasi WhatsApp otomatis, ekspor PDF ringkasan paket otomatis, pemulihan akun mandiri, atau multi-petugas dengan hak administrator terpisah.
- Sistem membantu memeriksa kecocokan paket, bukan menentukan kelayakan/siapa yang berhak menerima bantuan.

## 10. Git

Ikuti `docs/GIT_COMMIT_GUIDE.md`. Pastikan `.env`, `*.db`, token, password, dan data pribadi tidak masuk repositori.

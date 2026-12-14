# Panduan Bukti Screenshot UAS BantuPack

Ketentuan UAS meminta screenshot aplikasi yang menunjukkan fungsionalitas utama. Ambil screenshot langsung dari aplikasi yang dijalankan di Windows kelompok, lalu masukkan ke laporan PDF final. Jangan gunakan data pribadi nyata; gunakan data demonstrasi.

## Screenshot minimum yang perlu disimpan

1. `01_login_petugas.png` - halaman login desktop dengan logo resmi BantuPack.
2. `02_dashboard_petugas.png` - dashboard setelah login.
3. `03_data_barang.png` - daftar barang, stok, kategori, berat, dan atribut khusus.
4. `04_data_penerima.png` - identitas penerima dan akun penerima yang dibuat.
5. `05_penyusunan_paket.png` - pemilihan penerima dan penambahan item paket.
6. `06_validasi_gagal.png` - contoh paket gagal karena kebutuhan kurang atau aturan barang.
7. `07_validasi_lolos.png` - hasil validasi paket lolos.
8. `08_konfirmasi_riwayat.png` - stok sudah berkurang, isi paket terkunci, riwayat tercatat.
9. `09_portal_penerima_hp.png` - portal penerima menampilkan status dan isi paket.
10. `10_info_pengambilan.png` - lokasi dan waktu pengambilan pada akun penerima.

## Cara mengambil screenshot

- Windows: tekan `Win + Shift + S`, pilih area aplikasi, lalu simpan PNG.
- Pastikan tidak ada password, token JWT, secret key, atau nomor HP pribadi yang terlihat.
- Untuk screenshot HP, buka portal menggunakan alamat IPv4 laptop ketika keduanya berada di Wi-Fi yang sama.
- Simpan seluruh gambar di folder `docs/screenshots/` dan beri nama sesuai daftar di atas.

File screenshot perlu berasal dari aplikasi yang benar-benar dijalankan. Rancangan tampilan pada halaman 12 PDF proposal adalah acuan desain, bukan bukti implementasi runtime.

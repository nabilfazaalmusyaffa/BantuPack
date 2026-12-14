# Panduan Git dan Commit Log

Ketentuan UAS meminta proyek diunggah ke repositori Git dengan commit log yang jelas. Jalankan perintah berikut dari terminal pada folder proyek.

```bash
git init
git add .gitignore README.md requirements.txt requirements-dev.txt setup.bat run_backend.bat run_desktop.bat create_admin.bat reset_admin_password.bat run_tests.bat
git commit -m "chore: siapkan struktur proyek dan konfigurasi BantuPack"

git add backend/database backend/config.py backend/models
git commit -m "feat: implementasikan database dan model domain OOP"

git add backend/api backend/services

git commit -m "feat: tambahkan autentikasi dan API pengelolaan bantuan"

git add desktop_petugas

git commit -m "feat: bangun aplikasi desktop petugas"

git add web_penerima

git commit -m "feat: bangun portal web penerima"

git add tests docs

git commit -m "test: tambahkan pengujian dan dokumentasi UAS PBO"
```

Jangan menambahkan `.env`, file database `.db`, token, password, atau data pribadi ke Git. Pastikan `git status` bersih dan periksa riwayat dengan `git log --oneline` sebelum mengumpulkan.

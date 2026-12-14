@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Virtual environment belum dibuat. Jalankan setup.bat terlebih dahulu.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m backend.reset_admin_password
pause

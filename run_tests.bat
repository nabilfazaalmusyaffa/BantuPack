@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Virtual environment belum dibuat. Jalankan setup.bat terlebih dahulu.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pytest -q
pause
exit /b 0
:error
echo Pengujian gagal dijalankan. Periksa pesan di atas.
pause
exit /b 1

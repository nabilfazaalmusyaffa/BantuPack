@echo off
setlocal
cd /d "%~dp0"
echo === SETUP BANTUPACK ===
if not exist .venv\Scripts\python.exe (
    py -m venv .venv
    if errorlevel 1 goto error
)
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe -m backend.database.db
if errorlevel 1 goto error
echo.
echo Setup selesai. Selanjutnya jalankan create_admin.bat.
pause
exit /b 0
:error
echo Setup gagal. Periksa pesan error di atas.
pause
exit /b 1

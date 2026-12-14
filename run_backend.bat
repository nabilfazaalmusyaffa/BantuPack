@echo off
cd /d "%~dp0"
echo BantuPack API berjalan pada port 8000.
echo Portal penerima: http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
pause

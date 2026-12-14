from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from backend.database.db import init_db
from backend.api.auth import router as auth_router
from backend.api.staff import router as staff_router
from backend.api.recipient import router as recipient_router

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web_penerima"


@asynccontextmanager
async def lifespan(app: FastAPI):
    tables = init_db()
    print(f"Database BantuPack siap: {len(tables)} tabel.")
    yield


app = FastAPI(
    title="BantuPack API",
    description="API aplikasi penyusunan dan pemeriksaan paket bantuan.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(staff_router)
app.include_router(recipient_router)

if (WEB_DIR / "static").exists():
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def web_home():
    return FileResponse(WEB_DIR / "login.html")


@app.get("/dashboard", include_in_schema=False)
def recipient_dashboard():
    return FileResponse(WEB_DIR / "dashboard.html")


@app.get("/health")
def health_check():
    return {"status": "healthy", "application": "BantuPack"}

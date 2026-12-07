# Phụ trách: TV1 (nền tảng và bảo mật)
# Điểm khởi động server. Khung lấy từ ai-service của repo PiCan
# (FastAPI + routes/ + core/ + tests/), thay phần AI bằng các API quản lý file.
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from app.api.routes import auth, browse, fileops, health, transfer
from app.core.config import settings
from app.core.responses import http_error_handler
from app.services.seed import seed_if_empty

WEB_DIR = Path(__file__).resolve().parents[2] / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_if_empty()   # lần đầu chạy thì tạo sẵn vài file mẫu để demo
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Ứng dụng quản trị file trên nền web - Nhóm 1, ET4290",
    lifespan=lifespan,
)

app.add_exception_handler(HTTPException, http_error_handler)

app.include_router(health.router)
app.include_router(auth.router)       # TV1
app.include_router(browse.router)     # TV2
app.include_router(fileops.router)    # TV3
app.include_router(transfer.router)   # TV4

# Phần giao diện (HTML/CSS/JS) phục vụ luôn từ server, mở http://localhost:8000
if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")

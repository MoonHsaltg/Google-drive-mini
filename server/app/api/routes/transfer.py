# Phụ trách: TV4 (tải lên, tải xuống, kiểm thử)
# Upload (nhiều file, đọc theo từng khúc để không ngốn RAM), download,
# xem trước, nén thư mục thành .zip bằng tiến trình con, xem dung lượng.
import mimetypes
import os
import shutil
import subprocess
import tempfile
from urllib.parse import quote
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.core.auth import current_user, require_admin
from app.core.config import TRASH_DIR, settings
from app.core.logger import log_action
from app.core.responses import ok
from app.core.security import (check_name, must_exist, root_dir, safe_path,
                               to_rel, unique_name)
from app.api.routes.fileops import TEXT_EXT

router = APIRouter(prefix="/api", tags=["transfer"])

CHUNK = 1024 * 1024  # mỗi lần đọc 1MB
PREVIEW_TEXT_LIMIT = 200 * 1024
INLINE_TYPES = ("image/", "video/", "audio/", "application/pdf")


@router.post("/upload")
async def upload(path: str = Form(""), files: list[UploadFile] = File(...),
                 user: dict = Depends(require_admin)):
    folder = must_exist(safe_path(path))
    if not folder.is_dir():
        raise HTTPException(400, "Thư mục đích không hợp lệ")
    limit = settings.max_upload_mb * 1024 * 1024

    saved = []
    for up in files:
        name = check_name(Path(up.filename or "").name)
        target = unique_name(folder, name)
        part = target.with_name(target.name + ".part")  # ghi ra file tạm trước
        written = 0
        try:
            with open(part, "wb") as out:
                while chunk := await up.read(CHUNK):
                    written += len(chunk)
                    if written > limit:
                        raise HTTPException(413, f"'{name}' vượt quá {settings.max_upload_mb}MB")
                    out.write(chunk)
            os.rename(part, target)  # ghi xong hết mới đổi tên -> không ai thấy file dở
        finally:
            if part.exists():
                part.unlink()
        log_action(user["username"], "upload", to_rel(target))
        saved.append({"path": to_rel(target), "size": written})
    return ok({"files": saved})


@router.get("/download")
def download(path: str, user: dict = Depends(current_user)):
    target = must_exist(safe_path(path))
    if target.is_dir():
        raise HTTPException(400, "Thư mục thì dùng chức năng tải .zip")
    log_action(user["username"], "download", to_rel(target))
    return FileResponse(target, filename=target.name)


@router.get("/raw")
def raw(path: str, user: dict = Depends(current_user)):
    """Trả file để trình duyệt hiển thị luôn (ảnh, pdf, video) thay vì tải về."""
    target = must_exist(safe_path(path))
    if target.is_dir():
        raise HTTPException(400, "Không xem trước được thư mục")
    media = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    return FileResponse(target, media_type=media,
                        content_disposition_type="inline", filename=target.name)


@router.get("/preview")
def preview(path: str, user: dict = Depends(current_user)):
    target = must_exist(safe_path(path))
    if target.is_dir():
        raise HTTPException(400, "Không xem trước được thư mục")
    media = mimetypes.guess_type(target.name)[0] or ""
    ext = target.suffix.lower().lstrip(".")

    if media.startswith(INLINE_TYPES):
        return ok({"kind": media.split("/")[0] if "/" in media else media,
                   "media": media, "url": "/api/raw?path=" + quote(to_rel(target))})
    if ext in TEXT_EXT or media.startswith("text/"):
        with open(target, encoding="utf-8", errors="replace") as f:
            content = f.read(PREVIEW_TEXT_LIMIT)
        return ok({"kind": "text", "content": content,
                   "truncated": target.stat().st_size > PREVIEW_TEXT_LIMIT})
    return ok({"kind": "none"})


@router.get("/zip")
def zip_folder(path: str, user: dict = Depends(current_user)):
    """Nén thư mục bằng lệnh `zip` chạy trong TIẾN TRÌNH CON.
    subprocess.run() bên trong làm đúng 3 bước học ở chương 3:
    fork() tạo tiến trình con -> exec() chạy chương trình zip -> waitpid() chờ xong."""
    folder = must_exist(safe_path(path))
    if not folder.is_dir():
        raise HTTPException(400, "Chỉ nén được thư mục")
    is_root = folder == root_dir()
    name = "Drive" if is_root else folder.name
    tmpdir = tempfile.mkdtemp(prefix="nhom1zip_")
    zip_path = Path(tmpdir) / f"{name}.zip"
    # Nén thư mục gốc thì đứng trong nó và nén "."; còn lại thì đứng ở thư mục cha
    workdir, target = (folder, ".") if is_root else (folder.parent, folder.name)

    if shutil.which("zip"):
        result = subprocess.run(
            ["zip", "-r", "-q", str(zip_path), target, "-x", f"*{TRASH_DIR}*"],
            cwd=workdir, capture_output=True, timeout=120,
        )
        if result.returncode != 0:
            shutil.rmtree(tmpdir, ignore_errors=True)
            raise HTTPException(500, "Nén thất bại: " + result.stderr.decode(errors="replace"))
    else:  # máy không cài zip thì dùng thư viện Python
        shutil.make_archive(str(zip_path.with_suffix("")), "zip",
                            root_dir=workdir, base_dir=target)

    log_action(user["username"], "zip", to_rel(folder) or "/")
    return FileResponse(zip_path, filename=f"{name}.zip",
                        background=BackgroundTask(shutil.rmtree, tmpdir, True))


CATEGORIES = {
    "Ảnh": {"png", "jpg", "jpeg", "gif", "webp", "svg", "bmp"},
    "Tài liệu": {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md", "csv"},
    "Video/Âm thanh": {"mp4", "mov", "mkv", "webm", "mp3", "wav", "m4a"},
    "Code": {"c", "cpp", "h", "py", "js", "html", "css", "sh", "json"},
}


@router.get("/usage")
def usage(user: dict = Depends(current_user)):
    root = root_dir()
    disk = shutil.disk_usage(root)   # bên trong gọi statvfs()
    used, files, folders = 0, 0, 0
    by_type = {k: 0 for k in CATEGORIES} | {"Khác": 0}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d != TRASH_DIR]
        folders += len(dirs)
        for n in names:
            try:
                size = os.stat(os.path.join(folder, n)).st_size
            except FileNotFoundError:
                continue
            used += size
            files += 1
            ext = Path(n).suffix.lower().lstrip(".")
            cat = next((c for c, exts in CATEGORIES.items() if ext in exts), "Khác")
            by_type[cat] += size
    return ok({
        "used": used, "files": files, "folders": folders, "by_type": by_type,
        "disk_total": disk.total, "disk_free": disk.free,
        "quota": settings.quota_mb * 1024 * 1024,
    })

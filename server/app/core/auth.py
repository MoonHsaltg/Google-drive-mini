# Phụ trách: TV1 (nền tảng và bảo mật)
# Đăng nhập bằng session: đăng nhập đúng -> sinh token ngẫu nhiên, lưu vào
# bảng _sessions và gửi cho trình duyệt qua cookie.
# Server chạy nhiều luồng cùng lúc nên bảng _sessions được bảo vệ bằng
# threading.Lock (chính là mutex học ở chương đồng bộ).
import secrets
import threading
import time

from fastapi import Depends, HTTPException, Request

from app.core.config import USERS, hash_password, settings

COOKIE_NAME = "session"

_sessions: dict[str, dict] = {}
_sessions_lock = threading.Lock()


def login(username: str, password: str) -> tuple[str, dict]:
    user = USERS.get(username)
    if not user or user["password_hash"] != hash_password(password):
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")

    token = secrets.token_hex(24)
    info = {
        "username": username,
        "role": user["role"],
        "expires": time.time() + settings.session_minutes * 60,
    }
    with _sessions_lock:
        _sessions[token] = info
    return token, info


def logout(token: str | None) -> None:
    if token:
        with _sessions_lock:
            _sessions.pop(token, None)


def current_user(request: Request) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    with _sessions_lock:
        info = _sessions.get(token) if token else None
        if info and info["expires"] < time.time():
            _sessions.pop(token, None)
            info = None
    if not info:
        raise HTTPException(401, "Chưa đăng nhập hoặc phiên đã hết hạn")
    return info


def require_admin(user: dict = Depends(current_user)) -> dict:
    """Dùng cho các API sửa dữ liệu: tài khoản khách bị chặn 403."""
    if user["role"] != "admin":
        raise HTTPException(403, "Tài khoản khách chỉ được xem và tải về")
    return user

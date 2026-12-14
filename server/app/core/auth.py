import hashlib
import math
import secrets
import threading
import time
from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request

from app.core.config import PBKDF2_ITERATIONS, USERS, settings

COOKIE_NAME = "session"
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 60


@dataclass
class LoginState:
    failures: int = 0
    locked_until: float = 0.0
    lock: threading.Lock = field(default_factory=threading.Lock)


_login_states = {name: LoginState() for name in USERS}

_sessions: dict[str, dict] = {}
_sessions_lock = threading.Lock()


def login(username: str, password: str) -> tuple[str, dict]:
    user = USERS.get(username)
    if user is None:
        # Vẫn chạy PBKDF2 để hạn chế chênh lệch thời gian giữa các lần đăng nhập.
        hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes(16), PBKDF2_ITERATIONS)
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")

    state = _login_states[username]
    with state.lock:
        if state.locked_until:
            remaining = state.locked_until - time.monotonic()
            if remaining > 0:
                raise HTTPException(429, f"Tài khoản tạm khóa. Thử lại sau {math.ceil(remaining)} giây.")
            state.failures = 0
            state.locked_until = 0.0

        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(user.salt), user.iterations
        )
        if not secrets.compare_digest(digest, bytes.fromhex(user.password_hash)):
            state.failures += 1
            if state.failures >= MAX_FAILED_LOGINS:
                state.locked_until = time.monotonic() + LOCKOUT_SECONDS
                raise HTTPException(429, f"Tài khoản tạm khóa. Thử lại sau {LOCKOUT_SECONDS} giây.")
            raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")

        state.failures = 0

    token = secrets.token_hex(24)
    info = {
        "username": username,
        "role": user.role,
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

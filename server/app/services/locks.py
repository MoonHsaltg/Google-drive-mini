# Phụ trách: TV3 (thao tác file)
# Khóa file khi có người đang sửa (giống Google Docs báo "X đang chỉnh sửa").
# Bảng _locks lưu: đường dẫn -> ai đang giữ khóa, hết hạn lúc nào.
# Bảng này dùng chung giữa nhiều luồng -> bảo vệ bằng threading.Lock.
# Khóa tự hết hạn sau settings.lock_minutes phút để không bị kẹt mãi
# nếu người sửa đóng trình duyệt mà quên bấm "Đóng".
import threading
import time

from fastapi import HTTPException

from app.core.config import settings

_locks: dict[str, dict] = {}
_mutex = threading.Lock()


def _clean_expired() -> None:
    now = time.time()
    for path in [p for p, info in _locks.items() if info["expires"] < now]:
        del _locks[path]


def acquire(path: str, username: str) -> dict:
    with _mutex:
        _clean_expired()
        info = _locks.get(path)
        if info and info["user"] != username:
            raise HTTPException(423, f"File đang được {info['user']} chỉnh sửa")
        info = {"user": username, "expires": time.time() + settings.lock_minutes * 60}
        _locks[path] = info
        return dict(info)


def release(path: str, username: str) -> None:
    with _mutex:
        info = _locks.get(path)
        if info and info["user"] == username:
            del _locks[path]


def holder(path: str) -> str | None:
    with _mutex:
        _clean_expired()
        info = _locks.get(path)
        return info["user"] if info else None


def check_free(path: str, username: str) -> None:
    """Gọi trước khi đổi tên/xóa/di chuyển: file hoặc bất kỳ file con nào
    đang bị người khác khóa thì không cho làm (423 Locked)."""
    with _mutex:
        _clean_expired()
        for locked, info in _locks.items():
            inside = locked == path or locked.startswith(path.rstrip("/") + "/")
            if inside and info["user"] != username:
                raise HTTPException(423, f"'{locked}' đang được {info['user']} chỉnh sửa")

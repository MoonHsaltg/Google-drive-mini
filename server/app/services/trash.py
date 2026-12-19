# Phụ trách: TV3 (thao tác file)
# Thùng rác: "xóa" thực chất là os.rename() file vào thư mục .trash/<id>
# và ghi lại đường dẫn cũ vào .trash/index.json để còn khôi phục.
# rename() trong cùng 1 ổ đĩa chỉ đổi mục trong thư mục nên rất nhanh,
# kể cả với thư mục to.
import json
import os
import shutil
import threading
import time
import uuid
from pathlib import Path

from fastapi import HTTPException

from app.core.config import TRASH_DIR
from app.core.security import root_dir, safe_path, to_rel, unique_name

_index_lock = threading.Lock()


def _trash_dir() -> Path:
    path = root_dir() / TRASH_DIR
    path.mkdir(exist_ok=True)
    return path


def _index_file() -> Path:
    return _trash_dir() / "index.json"


def _load() -> list[dict]:
    file = _index_file()
    if not file.exists():
        return []
    return json.loads(file.read_text(encoding="utf-8"))


def _save(items: list[dict]) -> None:
    tmp = _index_file().with_suffix(".tmp")
    tmp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, _index_file())  # thay file 1 phát, không bao giờ bị ghi dở


def _size_of(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def move_to_trash(path: Path, username: str) -> dict:
    item_id = uuid.uuid4().hex[:12]
    entry = {
        "id": item_id,
        "name": path.name,
        "original": to_rel(path),
        "is_dir": path.is_dir(),
        "size": _size_of(path),
        "deleted_at": time.time(),
        "deleted_by": username,
    }
    with _index_lock:
        os.rename(path, _trash_dir() / item_id)
        items = _load()
        items.append(entry)
        _save(items)
    return entry


def _purge_expired_locked(items: list[dict], days: int = 30) -> tuple[list[dict], int]:
    """Lọc bỏ mục quá hạn (chỉ gọi khi đã giữ _index_lock)."""
    cutoff = time.time() - days * 86400
    kept: list[dict] = []
    expired: list[dict] = []
    for e in items:
        if e["deleted_at"] < cutoff:
            expired.append(e)
        else:
            kept.append(e)
    if not expired:
        return items, 0
    for e in expired:
        p = _trash_dir() / e["id"]
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    _save(kept)
    return kept, len(expired)


def purge_expired(days: int = 30) -> int:
    """Xóa vĩnh viễn các mục trong thùng rác quá `days` ngày."""
    with _index_lock:
        _, removed = _purge_expired_locked(_load(), days=days)
    return removed


def list_trash() -> list[dict]:
    with _index_lock:
        items, _ = _purge_expired_locked(_load())
        return sorted(items, key=lambda e: e["deleted_at"], reverse=True)


def restore(item_id: str) -> str:
    with _index_lock:
        items = _load()
        entry = next((e for e in items if e["id"] == item_id), None)
        if not entry:
            raise HTTPException(404, "Không có mục này trong thùng rác")

        original = safe_path(entry["original"])
        folder = original.parent
        folder.mkdir(parents=True, exist_ok=True)  # thư mục cha bị xóa thì tạo lại
        target = unique_name(folder, original.name, entry["is_dir"])
        os.rename(_trash_dir() / item_id, target)

        items.remove(entry)
        _save(items)
    return to_rel(target)


def delete_forever(item_id: str | None) -> int:
    """item_id = None nghĩa là dọn sạch thùng rác."""
    with _index_lock:
        items = _load()
        chosen = [e for e in items if item_id is None or e["id"] == item_id]
        if item_id and not chosen:
            raise HTTPException(404, "Không có mục này trong thùng rác")
        for e in chosen:
            p = _trash_dir() / e["id"]
            if p.is_dir():
                shutil.rmtree(p)
            elif p.exists():
                p.unlink()
            items.remove(e)
        _save(items)
    return len(chosen)

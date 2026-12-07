# Phụ trách: TV1 (nền tảng và bảo mật)
# Hàm quan trọng nhất của project: safe_path().
# Người dùng gửi lên đường dẫn tương đối (vd "Anh/meo.png").
# Ta ghép vào thư mục gốc rồi resolve() (giải hết "..", symlink).
# Nếu kết quả nằm ngoài thư mục gốc -> chặn 403.
from pathlib import Path

from fastapi import HTTPException

from app.core.config import TRASH_DIR, settings


def root_dir() -> Path:
    root = Path(settings.root_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_path(rel: str | None, allow_trash: bool = False) -> Path:
    rel = (rel or "").strip().replace("\\", "/").lstrip("/")
    base = root_dir()
    target = (base / rel).resolve()

    if target != base and base not in target.parents:
        raise HTTPException(403, "Đường dẫn ra ngoài thư mục gốc, không được phép")

    # Thùng rác chỉ được đụng vào qua API thùng rác
    parts = target.relative_to(base).parts
    if parts and parts[0] == TRASH_DIR and not allow_trash:
        raise HTTPException(403, "Không truy cập trực tiếp vào thùng rác")

    return target


def to_rel(path: Path) -> str:
    """Đổi đường dẫn thật trên ổ đĩa về đường dẫn tương đối để trả cho web."""
    rel = path.relative_to(root_dir()).as_posix()
    return "" if rel == "." else rel


def check_name(name: str) -> str:
    """Tên file/thư mục mới: không rỗng, không có dấu /, không phải . hay .."""
    name = (name or "").strip()
    if not name or name in (".", "..") or "/" in name or "\\" in name:
        raise HTTPException(400, "Tên không hợp lệ")
    if name.startswith("."):
        raise HTTPException(400, "Tên không được bắt đầu bằng dấu chấm")
    if len(name.encode("utf-8")) > 255:
        raise HTTPException(400, "Tên quá dài (tối đa 255 byte)")
    return name


def must_exist(path: Path) -> Path:
    if not path.exists():
        raise HTTPException(404, "Không tìm thấy file hoặc thư mục")
    return path


def not_root(path: Path) -> Path:
    if path == root_dir():
        raise HTTPException(400, "Không thao tác trên thư mục gốc")
    return path


def unique_name(folder: Path, name: str, is_dir: bool = False) -> Path:
    """Nếu đã có file trùng tên thì thêm (1), (2)... giống Google Drive."""
    target = folder / name
    if not target.exists():
        return target
    stem, suffix = Path(name).stem, Path(name).suffix
    if is_dir:
        stem, suffix = name, ""
    i = 1
    while (folder / f"{stem} ({i}){suffix}").exists():
        i += 1
    return folder / f"{stem} ({i}){suffix}"

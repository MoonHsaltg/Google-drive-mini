# Phụ trách: TV2 (duyệt thư mục)
# Toàn bộ là API CHỈ ĐỌC: liệt kê, xem thông tin, tìm kiếm, cây thư mục.
# Dùng os.scandir() + stat() (system call stat trên Linux).
import os
import pwd
import stat
import unicodedata
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import current_user
from app.core.config import TRASH_DIR
from app.core.responses import ok
from app.core.security import must_exist, root_dir, safe_path, to_rel
from app.services import locks

# Sắp xếp tên theo bảng chữ cái tiếng Việt
def vietnamese_sort_key(text):
    alphabet = "aăâbcdđeêghiklmnoôơpqrstuưvxy"
    tones = {"\u0301": 1, "\u0300": 2, "\u0309": 3, "\u0303": 4, "\u0323": 5}
    text = unicodedata.normalize("NFD", str(text).casefold())
    result, i = [], 0

    while i < len(text):
        char, i = text[i], i + 1
        marks = []
        while i < len(text) and unicodedata.combining(text[i]):
            marks.append(text[i])
            i += 1

        base = next((a for a in alphabet if unicodedata.normalize("NFD", a)[0] == char and tuple(sorted(unicodedata.normalize("NFD", a)[1:])) == tuple(sorted(m for m in marks if m not in tones))), None)
        result.append((alphabet.index(base), tones.get(next((m for m in marks if m in tones), ""), 0)) if base else (len(alphabet), ord(char), 0))

    return tuple(result)

router = APIRouter(prefix="/api", tags=["browse"])

SORT_KEYS = {"name", "size", "mtime"}


def entry_info(path: Path, st: os.stat_result | None = None) -> dict:
    st = st or path.stat()
    is_dir = stat.S_ISDIR(st.st_mode)
    return {
        "name": path.name,
        "path": to_rel(path),
        "is_dir": is_dir,
        "size": 0 if is_dir else st.st_size,
        "mtime": st.st_mtime,
        "ext": "" if is_dir else path.suffix.lower().lstrip("."),
    }


@router.get("/list")
def list_dir(path: str = "", sort: str = "name", order: str = "asc",
             user: dict = Depends(current_user)):
    folder = must_exist(safe_path(path))
    if not folder.is_dir():
        raise HTTPException(400, "Đây không phải thư mục")
    if sort not in SORT_KEYS:
        raise HTTPException(400, "Kiểu sắp xếp không hợp lệ")

    items = []
    with os.scandir(folder) as it:
        for entry in it:
            if entry.name.startswith("."):  # ẩn .trash và file ẩn
                continue
            try:
                items.append(entry_info(Path(entry.path), entry.stat()))
            except FileNotFoundError:  # file vừa bị người khác xóa
                continue

    key = (lambda x: vietnamese_sort_key(x["name"])) if sort == "name" else (lambda x: x[sort])
    items.sort(key=key, reverse=(order == "desc"))
    items.sort(key=lambda x: not x["is_dir"]) # thư mục luôn lên đầu

    return ok({"path": to_rel(folder), "items": items})


@router.get("/info")
def info(path: str, user: dict = Depends(current_user)):
    target = must_exist(safe_path(path))
    st = target.stat()
    data = entry_info(target, st)
    try:
        owner = pwd.getpwuid(st.st_uid).pw_name
    except KeyError:
        owner = str(st.st_uid)
    data.update({
        "permissions": stat.filemode(st.st_mode),   # vd: -rw-r--r--
        "owner": owner,
        "inode": st.st_ino,
        "atime": st.st_atime,
        "ctime": st.st_ctime,
        "locked_by": locks.holder(data["path"]),
    })
    if data["is_dir"]:
        children = [p for p in target.iterdir() if not p.name.startswith(".")]
        data["children"] = len(children)
    return ok(data)


@router.get("/search")
def search(q: str, path: str = "", limit: int = 200,
           user: dict = Depends(current_user)):
    keyword = q.strip().lower()
    if not keyword:
        raise HTTPException(400, "Nhập từ khóa cần tìm")
    start = must_exist(safe_path(path))

    results = []
    for folder, dirs, files in os.walk(start):
        dirs[:] = [d for d in dirs if not d.startswith(".")]  # bỏ qua .trash
        for name in dirs + files:
            if name.startswith(".") or keyword not in name.lower():
                continue
            results.append(entry_info(Path(folder) / name))
            if len(results) >= limit:
                return ok({"query": q, "items": results, "truncated": True})
    return ok({"query": q, "items": results, "truncated": False})


def build_tree(folder: Path, depth: int) -> dict:
    node = {"name": folder.name or "Drive của tôi", "path": to_rel(folder), "children": []}
    if depth <= 0:
        return node
    try:
        subdirs = sorted(
            (p for p in folder.iterdir() if p.is_dir() and not p.name.startswith(".")),
            key=lambda p: p.name.lower(),
        )
    except PermissionError:
        return node
    node["children"] = [build_tree(p, depth - 1) for p in subdirs]
    return node


@router.get("/tree")
def tree(path: str = "", depth: int = 4, user: dict = Depends(current_user)):
    start = must_exist(safe_path(path))
    if start.name == TRASH_DIR:
        raise HTTPException(403, "Không xem cây thư mục của thùng rác")
    node = build_tree(start, min(depth, 8))
    if start == root_dir():
        node["name"] = "Drive của tôi"
    return ok(node)

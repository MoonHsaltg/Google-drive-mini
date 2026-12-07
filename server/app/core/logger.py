# Phụ trách: TV1 (nền tảng và bảo mật)
# Ghi nhật ký mọi thao tác sửa đổi vào 1 file text.
# Nhiều request có thể ghi cùng lúc -> khóa file bằng fcntl.flock (Linux)
# để các dòng không bị chèn lẫn vào nhau.
import fcntl
import time
from pathlib import Path

from app.core.config import settings


def _log_path() -> Path:
    path = Path(settings.log_file).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def log_action(username: str, action: str, target: str, result: str = "OK") -> None:
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{username}\t{action}\t{target}\t{result}\n"
    with open(_log_path(), "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(line)
        fcntl.flock(f, fcntl.LOCK_UN)


def read_logs(limit: int = 200) -> list[dict]:
    path = _log_path()
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_SH)
        lines = f.readlines()
        fcntl.flock(f, fcntl.LOCK_UN)

    result = []
    for line in reversed(lines[-limit:]):
        parts = line.rstrip("\n").split("\t")
        if len(parts) == 5:
            time_, user, action, target, status = parts
            result.append(
                {"time": time_, "user": user, "action": action,
                 "target": target, "result": status}
            )
    return result

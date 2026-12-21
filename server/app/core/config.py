# Phụ trách: TV1 (nền tảng và bảo mật)
# Cấu hình chung của cả server. Giữ nguyên kiểu viết của khung PiCan:
# đọc từ file .env, nếu không có thì dùng giá trị mặc định bên dưới.
import hashlib
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


def hash_password(password: str) -> str:
    # Demo nên dùng sha256 cho đơn giản. Làm thật thì dùng bcrypt/argon2.
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


class Settings(BaseSettings):
    app_name: str = "Nhom 1 Drive"
    # Thư mục gốc chứa file của người dùng. Mọi thao tác chỉ được nằm trong đây.
    root_dir: str = "../data/storage"
    log_file: str = "../data/activity.log"
    max_upload_mb: int = 50
    quota_mb: int = 1024     # hạn mức cả Drive: hiển thị trên thanh dung lượng và chặn upload
    session_minutes: int = 120
    lock_minutes: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

# 2 loại tài khoản: admin được sửa, viewer chỉ được xem và tải về.
# admin2 dùng để demo khóa file: 2 người cùng mở sửa 1 file.
USERS = {
    "admin": {"password_hash": hash_password("123"), "role": "admin"},
    "admin2": {"password_hash": hash_password("123"), "role": "admin"},
    "khach": {"password_hash": hash_password("123"), "role": "viewer"},
}

TRASH_DIR = ".trash"

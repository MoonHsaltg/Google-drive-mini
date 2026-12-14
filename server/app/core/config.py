from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, TypeAdapter
from pydantic_settings import BaseSettings, SettingsConfigDict


PBKDF2_ITERATIONS = 600_000


class Account(BaseModel):
    role: Literal["admin", "viewer"]
    salt: str = Field(pattern=r"^[0-9a-f]{32}$")
    password_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    iterations: int = Field(ge=PBKDF2_ITERATIONS, le=10_000_000)


class Settings(BaseSettings):
    app_name: str = "Nhom 1 Drive"
    # Thư mục gốc chứa file của người dùng. Mọi thao tác chỉ được nằm trong đây.
    root_dir: str = "../data/storage"
    log_file: str = "../data/activity.log"
    max_upload_mb: int = 50
    quota_mb: int = 1024     # hạn mức hiển thị trên thanh dung lượng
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

USERS_FILE = Path(__file__).resolve().parents[2] / "users.json"
USERS = TypeAdapter(dict[str, Account]).validate_json(USERS_FILE.read_bytes())

TRASH_DIR = ".trash"

# Phụ trách: TV4 (kiểm thử). Mỗi lần chạy pytest dùng 1 thư mục tạm riêng,
# không đụng vào dữ liệu thật trong data/storage.
import os
import shutil
import tempfile

_TMP = tempfile.mkdtemp(prefix="nhom1test_")
os.environ["ROOT_DIR"] = os.path.join(_TMP, "storage")
os.environ["LOG_FILE"] = os.path.join(_TMP, "activity.log")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.core.security import root_dir  # noqa: E402


@pytest.fixture(autouse=True)
def clean_storage():
    root = root_dir()
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "docs" / "a.txt").write_text("hello", encoding="utf-8")
    (root / "docs" / "sub").mkdir()
    (root / "b.md").write_text("# B", encoding="utf-8")
    yield


def _client(username: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/login", json={"username": username, "password": "123"})
    assert r.status_code == 200
    return c


@pytest.fixture
def admin():
    return _client("admin")


@pytest.fixture
def guest():
    return _client("khach")

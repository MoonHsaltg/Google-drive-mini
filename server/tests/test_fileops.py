# TV3: thao tác file
from app.core.security import root_dir


def test_mkdir_va_trung_ten(admin):
    assert admin.post("/api/mkdir", json={"path": "docs", "name": "moi"}).status_code == 200
    assert admin.post("/api/mkdir", json={"path": "docs", "name": "moi"}).status_code == 409
    assert admin.post("/api/mkdir", json={"path": "", "name": "a/b"}).status_code == 400


def test_rename(admin):
    r = admin.post("/api/rename", json={"path": "b.md", "new_name": "c.md"})
    assert r.json()["data"]["path"] == "c.md"
    assert (root_dir() / "c.md").exists()


def test_xoa_va_khoi_phuc(admin):
    admin.post("/api/delete", json={"paths": ["docs"]})
    assert not (root_dir() / "docs").exists()
    trash = admin.get("/api/trash").json()["data"]
    assert trash[0]["name"] == "docs"
    r = admin.post("/api/trash/restore", json={"id": trash[0]["id"]})
    assert r.json()["data"]["path"] == "docs"
    assert (root_dir() / "docs" / "a.txt").read_text() == "hello"


def test_khoi_phuc_khi_trung_ten(admin):
    admin.post("/api/delete", json={"paths": ["b.md"]})
    (root_dir() / "b.md").write_text("moi")
    item = admin.get("/api/trash").json()["data"][0]
    r = admin.post("/api/trash/restore", json={"id": item["id"]})
    assert r.json()["data"]["path"] == "b (1).md"


def test_xoa_vinh_vien(admin):
    admin.post("/api/delete", json={"paths": ["b.md", "docs"]})
    assert admin.post("/api/trash/delete", json={}).json()["data"]["count"] == 2
    assert admin.get("/api/trash").json()["data"] == []


def test_copy_va_move(admin):
    admin.post("/api/copy", json={"paths": ["b.md"], "dest": "docs"})
    admin.post("/api/copy", json={"paths": ["b.md"], "dest": "docs"})
    assert (root_dir() / "docs" / "b (1).md").exists()
    admin.post("/api/move", json={"paths": ["docs/a.txt"], "dest": "docs/sub"})
    assert (root_dir() / "docs" / "sub" / "a.txt").exists()


def test_khong_dua_thu_muc_vao_chinh_no(admin):
    r = admin.post("/api/move", json={"paths": ["docs"], "dest": "docs/sub"})
    assert r.status_code == 400


def test_khoa_file_khi_2_nguoi_cung_sua(admin):
    from fastapi.testclient import TestClient
    from app.core.auth import USERS, hash_password
    from app.main import app

    USERS["admin2"] = {"password_hash": hash_password("123"), "role": "admin"}
    other = TestClient(app)
    other.post("/api/login", json={"username": "admin2", "password": "123"})

    r = admin.post("/api/lock", json={"path": "docs/a.txt"})
    assert r.json()["data"]["content"] == "hello"
    # người thứ 2 mở cùng file -> 423 Locked
    assert other.post("/api/lock", json={"path": "docs/a.txt"}).status_code == 423
    assert other.post("/api/delete", json={"paths": ["docs"]}).status_code == 423
    # người giữ khóa lưu được
    assert admin.post("/api/save", json={"path": "docs/a.txt", "content": "xin chao"}).status_code == 200
    assert other.post("/api/save", json={"path": "docs/a.txt", "content": "x"}).status_code == 423
    admin.post("/api/unlock", json={"path": "docs/a.txt"})
    assert other.post("/api/lock", json={"path": "docs/a.txt"}).status_code == 200
    other.post("/api/unlock", json={"path": "docs/a.txt"})
    assert (root_dir() / "docs" / "a.txt").read_text() == "xin chao"

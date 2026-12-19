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

def test_trung_ten_ask_keep_replace_file(admin):
    (root_dir() / "a.txt").write_text("moi", encoding="utf-8")

    # ask khi trùng tên -> 409, dữ liệu đích không đổi
    r = admin.post("/api/copy", json={"paths": ["a.txt"], "dest": "docs", "on_conflict": "ask"})
    assert r.status_code == 409
    assert (root_dir() / "docs" / "a.txt").read_text(encoding="utf-8") == "hello"

    # keep -> giữ cả hai, tự tạo bản (1)
    r = admin.post("/api/copy", json={"paths": ["a.txt"], "dest": "docs", "on_conflict": "keep"})
    assert r.status_code == 200
    assert (root_dir() / "docs" / "a (1).txt").read_text(encoding="utf-8") == "moi"
    assert (root_dir() / "docs" / "a.txt").read_text(encoding="utf-8") == "hello"

    # replace khi move -> ghi đè đích và xóa nguồn
    r = admin.post("/api/move", json={"paths": ["a.txt"], "dest": "docs", "on_conflict": "replace"})
    assert r.status_code == 200
    assert not (root_dir() / "a.txt").exists()
    assert (root_dir() / "docs" / "a.txt").read_text(encoding="utf-8") == "moi"


def test_trung_ten_replace_thu_muc_va_copy_tai_cho(admin):
    (root_dir() / "sub").mkdir()
    (root_dir() / "sub" / "x.txt").write_text("new", encoding="utf-8")
    (root_dir() / "docs" / "sub" / "old.txt").write_text("old", encoding="utf-8")

    assert admin.post("/api/move", json={"paths": ["sub"], "dest": "docs", "on_conflict": "ask"}).status_code == 409

    r = admin.post("/api/move", json={"paths": ["sub"], "dest": "docs", "on_conflict": "replace"})
    assert r.status_code == 200
    assert not (root_dir() / "sub").exists()
    assert not (root_dir() / "docs" / "sub" / "old.txt").exists()
    assert (root_dir() / "docs" / "sub" / "x.txt").read_text(encoding="utf-8") == "new"

    # Sao chép tại chỗ trong cùng thư mục (s.parent == dest) không tự xóa file gốc
    assert admin.post("/api/copy", json={"paths": ["b.md"], "dest": "", "on_conflict": "ask"}).status_code == 200
    assert admin.post("/api/copy", json={"paths": ["b.md"], "dest": "", "on_conflict": "replace"}).status_code == 200
    assert (root_dir() / "b.md").exists()
    assert (root_dir() / "b (1).md").exists()
    assert (root_dir() / "b (2).md").exists()


def test_replace_bi_chan_khi_file_dich_dang_khoa(admin):
    from fastapi.testclient import TestClient
    from app.core.auth import USERS, hash_password
    from app.main import app

    USERS["admin2"] = {"password_hash": hash_password("123"), "role": "admin"}
    other = TestClient(app)
    other.post("/api/login", json={"username": "admin2", "password": "123"})

    assert other.post("/api/lock", json={"path": "docs/a.txt"}).status_code == 200
    (root_dir() / "a.txt").write_text("moi", encoding="utf-8")

    try:
        r = admin.post("/api/move", json={"paths": ["a.txt"], "dest": "docs", "on_conflict": "replace"})
        assert r.status_code == 423
        assert (root_dir() / "a.txt").exists()
        assert (root_dir() / "docs" / "a.txt").read_text(encoding="utf-8") == "hello"
    finally:
        other.post("/api/unlock", json={"path": "docs/a.txt"})

def test_tu_dong_xoa_thung_rac_qua_30_ngay(admin):
    import json
    import time

    admin.post("/api/delete", json={"paths": ["docs", "b.md"]})
    trash_dir = root_dir() / ".trash"
    index_file = trash_dir / "index.json"
    items = json.loads(index_file.read_text(encoding="utf-8"))

    expired_id = next(e["id"] for e in items if e["name"] == "docs")
    fresh_id = next(e["id"] for e in items if e["name"] == "b.md")
    assert (trash_dir / expired_id).exists()
    assert (trash_dir / fresh_id).exists()

    # Giả lập thư mục "docs" đã bị xóa cách đây 31 ngày
    for e in items:
        if e["id"] == expired_id:
            e["deleted_at"] = time.time() - 31 * 86400
    index_file.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    # Gọi GET /api/trash -> tự động dọn mục quá 30 ngày, giữ nguyên mục mới
    r = admin.get("/api/trash")
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data) == 1
    assert data[0]["id"] == fresh_id

    # Kiểm tra file/thư mục vật lý trong .trash/ và index.json
    assert not (trash_dir / expired_id).exists()
    assert (trash_dir / fresh_id).exists()
    saved = json.loads(index_file.read_text(encoding="utf-8"))
    assert [e["id"] for e in saved] == [fresh_id]

    # Mục còn hạn vẫn khôi phục bình thường
    assert admin.post("/api/trash/restore", json={"id": fresh_id}).status_code == 200
    assert (root_dir() / "b.md").exists()


def test_khach_bi_chan_thao_tac_file(guest):
    assert guest.post("/api/copy", json={"paths": ["b.md"], "dest": "docs"}).status_code == 403
    assert guest.post("/api/move", json={"paths": ["b.md"], "dest": "docs"}).status_code == 403
    assert guest.post("/api/delete", json={"paths": ["b.md"]}).status_code == 403
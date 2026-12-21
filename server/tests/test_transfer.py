# TV4: tải lên, tải xuống
import io
import zipfile

from app.core.config import settings
from app.core.security import root_dir


def test_upload_nhieu_file_va_trung_ten(admin):
    files = [("files", ("x.txt", b"1", "text/plain")),
             ("files", ("b.md", b"22", "text/markdown"))]
    r = admin.post("/api/upload", data={"path": ""}, files=files)
    paths = [f["path"] for f in r.json()["data"]["files"]]
    assert paths == ["x.txt", "b (1).md"]


def test_upload_qua_dung_luong(admin, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    r = admin.post("/api/upload", data={"path": ""},
                   files=[("files", ("to.bin", b"abc", "application/octet-stream"))])
    assert r.status_code == 413
    assert not any(p.name.startswith("to.bin") for p in root_dir().iterdir())


def test_upload_khach_bi_chan(guest):
    r = guest.post("/api/upload", data={"path": ""},
                   files=[("files", ("x.txt", b"1", "text/plain"))])
    assert r.status_code == 403


def test_download(admin, guest):
    assert admin.get("/api/download", params={"path": "docs/a.txt"}).content == b"hello"
    assert guest.get("/api/download", params={"path": "docs/a.txt"}).status_code == 200
    assert admin.get("/api/download", params={"path": "docs"}).status_code == 400


def test_preview_text(admin):
    d = admin.get("/api/preview", params={"path": "b.md"}).json()["data"]
    assert d == {"kind": "text", "content": "# B", "truncated": False}


def test_zip(admin):
    r = admin.get("/api/zip", params={"path": "docs"})
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "docs/a.txt" in names


def test_zip_ca_drive_bo_qua_thung_rac(admin):
    admin.post("/api/delete", json={"paths": ["b.md"]})
    r = admin.get("/api/zip", params={"path": ""})
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert any("a.txt" in n for n in names)
    assert not any(".trash" in n for n in names)


def test_usage(admin):
    d = admin.get("/api/usage").json()["data"]
    assert d["used"] == 8 and d["files"] == 2


# ---------- Nâng cấp tháng 12 ----------

def test_upload_vuot_han_muc(admin, monkeypatch):
    # Drive mẫu đang dùng 8 byte ("hello" + "# B"); hạn mức ~10 byte
    monkeypatch.setattr(settings, "quota_mb", 10 / (1024 * 1024))
    ok_r = admin.post("/api/upload", data={"path": ""},
                      files=[("files", ("nho.txt", b"1", "text/plain"))])
    assert ok_r.status_code == 200
    r = admin.post("/api/upload", data={"path": ""},
                   files=[("files", ("to.txt", b"12345", "text/plain"))])
    assert r.status_code == 413
    assert "hạn mức" in r.json()["error"]
    assert not any(p.name.startswith("to.txt") for p in root_dir().iterdir())


def test_upload_nhieu_file_cong_don_han_muc(admin, monkeypatch):
    # Từng file đều nhỏ, nhưng cộng dồn trong cùng 1 lần tải thì vượt
    monkeypatch.setattr(settings, "quota_mb", 12 / (1024 * 1024))
    files = [("files", ("a1.txt", b"123", "text/plain")),
             ("files", ("a2.txt", b"123", "text/plain"))]
    r = admin.post("/api/upload", data={"path": ""}, files=files)
    assert r.status_code == 413
    assert (root_dir() / "a1.txt").exists() and not (root_dir() / "a2.txt").exists()


def test_usage_dung_cung_cach_tinh_voi_han_muc(admin):
    from app.api.routes.transfer import used_bytes
    assert admin.get("/api/usage").json()["data"]["used"] == used_bytes() == 8


def test_zip_many_cung_thu_muc(admin):
    r = admin.get("/api/zip-many", params=[("paths", "docs/a.txt"), ("paths", "docs/sub")])
    assert r.status_code == 200
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert "docs/a.txt" in names and "docs/sub/" in names


def test_zip_many_khac_thu_muc(admin):
    r = admin.get("/api/zip-many", params=[("paths", "b.md"), ("paths", "docs/a.txt")])
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert sorted(names) == ["b.md", "docs/a.txt"]


def test_zip_many_bo_muc_trung_va_ten_bat_dau_bang_gach(admin):
    (root_dir() / "-T.txt").write_text("x")
    r = admin.get("/api/zip-many", params=[("paths", "-T.txt"), ("paths", "-T.txt"), ("paths", "b.md")])
    assert r.status_code == 200
    assert sorted(zipfile.ZipFile(io.BytesIO(r.content)).namelist()) == ["-T.txt", "b.md"]


def test_zip_many_chan_duong_dan_ngoai_va_thung_rac(admin):
    assert admin.get("/api/zip-many", params={"paths": "../../etc/passwd"}).status_code == 403
    admin.post("/api/delete", json={"paths": ["b.md"]})
    assert admin.get("/api/zip-many", params={"paths": ".trash"}).status_code == 403


def test_zip_many_khach_duoc_tai_va_thieu_tham_so(guest):
    assert guest.get("/api/zip-many", params={"paths": "b.md"}).status_code == 200
    assert guest.get("/api/zip-many").status_code == 422


# ---------- Sửa theo góp ý review (PR #1) ----------

def test_hai_luot_upload_cung_luc_khong_vuot_han_muc(monkeypatch):
    """Hai người cùng tải lên một lúc: hạn mức 3MB, mỗi file 2MB.
    Chỉ được lưu 1 file, file còn lại phải bị chặn 413."""
    import threading
    from fastapi.testclient import TestClient
    from app.main import app

    import time
    from app.api.routes import transfer

    monkeypatch.setattr(settings, "quota_mb", 3)
    # Tính dung lượng xong thì chờ 0.3 giây, để luồng kia kịp chen vào giữa
    # (giống 2 người bấm tải lên đúng cùng lúc)
    tinh_that = transfer.used_bytes

    def tinh_cham():
        kq = tinh_that()
        time.sleep(0.3)
        return kq
    monkeypatch.setattr(transfer, "used_bytes", tinh_cham)
    data = b"x" * (2 * 1024 * 1024)
    codes = []

    def tai_len(ten):
        c = TestClient(app)
        c.post("/api/login", json={"username": "admin", "password": "123"})
        r = c.post("/api/upload", data={"path": ""},
                   files=[("files", (ten, data, "application/octet-stream"))])
        codes.append(r.status_code)

    luong = [threading.Thread(target=tai_len, args=(f"file{i}.bin",)) for i in (1, 2)]
    for t in luong:
        t.start()
    for t in luong:
        t.join()

    assert sorted(codes) == [200, 413]
    saved = [p.name for p in root_dir().iterdir() if p.name.startswith("file")]
    assert len(saved) == 1


def test_zip_many_toi_da_200_muc(admin):
    r = admin.get("/api/zip-many", params=[("paths", "b.md")] * 201)
    assert r.status_code == 400
    assert "200" in r.json()["error"]

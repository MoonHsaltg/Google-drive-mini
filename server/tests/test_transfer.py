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

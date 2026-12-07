# TV1: bảo mật và đăng nhập
from fastapi.testclient import TestClient

from app.main import app


def test_login_sai_mat_khau():
    r = TestClient(app).post("/api/login", json={"username": "admin", "password": "sai"})
    assert r.status_code == 401
    assert r.json()["ok"] is False


def test_chua_dang_nhap_bi_chan():
    assert TestClient(app).get("/api/list").status_code == 401


def test_chan_duong_dan_ra_ngoai(admin):
    for bad in ["../", "../../etc", "docs/../../..", "/../etc/passwd"]:
        r = admin.get("/api/list", params={"path": bad})
        assert r.status_code == 403, bad


def test_chan_vao_thung_rac_truc_tiep(admin):
    admin.post("/api/delete", json={"paths": ["b.md"]})
    assert admin.get("/api/list", params={"path": ".trash"}).status_code == 403


def test_khach_khong_duoc_sua(guest):
    assert guest.post("/api/mkdir", json={"path": "", "name": "x"}).status_code == 403
    assert guest.post("/api/delete", json={"paths": ["b.md"]}).status_code == 403
    assert guest.get("/api/list").status_code == 200  # nhưng vẫn xem được


def test_nhat_ky(admin, guest):
    admin.post("/api/mkdir", json={"path": "", "name": "moi"})
    logs = admin.get("/api/logs").json()["data"]
    assert any(l["action"] == "mkdir" and l["target"] == "moi" for l in logs)
    assert guest.get("/api/logs").status_code == 403


def test_dang_xuat(admin):
    admin.post("/api/logout")
    assert admin.get("/api/me").status_code == 401

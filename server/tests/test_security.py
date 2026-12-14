import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core import auth
from app.core.security import root_dir
from app.main import app


@pytest.fixture(autouse=True)
def reset_login_state(monkeypatch):
    monkeypatch.setattr(auth, "_login_states", {name: auth.LoginState() for name in auth.USERS})
    monkeypatch.setattr(auth, "_sessions", {})


def _login(client, password):
    return client.post("/api/login", json={"username": "admin", "password": password})


def _fail_four_times(client):
    for _ in range(4):
        assert _login(client, "sai").status_code == 401


def test_dang_nhap_dung_sau_4_lan_sai():
    with TestClient(app) as client:
        _fail_four_times(client)
        assert _login(client, "123").status_code == 200
        assert client.get("/api/me").json()["data"]["username"] == "admin"
        client.post("/api/logout")
        assert _login(client, "sai").status_code == 401


def test_khoa_tai_khoan_sau_5_lan_sai():
    with TestClient(app) as client:
        _fail_four_times(client)
        assert _login(client, "sai").status_code == 429
        assert _login(client, "123").status_code == 429
        assert client.get("/api/me").status_code == 401


def test_mo_khoa_sau_60_giay():
    with TestClient(app) as client, patch.object(auth, "time", wraps=time) as clock:
        clock.monotonic.return_value = 100.0
        _fail_four_times(client)
        assert _login(client, "sai").status_code == 429

        clock.monotonic.return_value = 159.99
        assert _login(client, "123").status_code == 429

        clock.monotonic.return_value = 160.0
        assert _login(client, "123").status_code == 200
        assert client.get("/api/me").json()["data"]["username"] == "admin"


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


def test_chan_symlink_tro_ra_ngoai(admin, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("sample", encoding="utf-8")
    link = root_dir() / "link.txt"
    link.symlink_to(outside)
    try:
        assert link.is_symlink() and link.resolve() == outside.resolve()
        response = admin.get("/api/download", params={"path": link.name})
        assert response.status_code == 403
    finally:
        link.unlink()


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

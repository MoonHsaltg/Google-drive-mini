# TV2: duyệt thư mục
def test_list_thu_muc_len_dau(admin):
    items = admin.get("/api/list").json()["data"]["items"]
    assert [i["name"] for i in items] == ["docs", "b.md"]


def test_an_thung_rac(admin):
    admin.post("/api/delete", json={"paths": ["b.md"]})
    names = [i["name"] for i in admin.get("/api/list").json()["data"]["items"]]
    assert ".trash" not in names and "b.md" not in names


def test_sap_xep_theo_kich_thuoc(admin):
    items = admin.get("/api/list", params={"path": "docs", "sort": "size",
                                           "order": "desc"}).json()["data"]["items"]
    assert items[0]["name"] == "sub"


def test_list_khong_ton_tai(admin):
    assert admin.get("/api/list", params={"path": "khongco"}).status_code == 404


def test_info(admin):
    d = admin.get("/api/info", params={"path": "docs/a.txt"}).json()["data"]
    assert d["size"] == 5 and d["permissions"].startswith("-r")


def test_search(admin):
    items = admin.get("/api/search", params={"q": "A.T"}).json()["data"]["items"]
    assert [i["path"] for i in items] == ["docs/a.txt"]


def test_tree(admin):
    t = admin.get("/api/tree").json()["data"]
    assert t["children"][0]["name"] == "docs"
    assert t["children"][0]["children"][0]["name"] == "sub"

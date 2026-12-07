# Phụ trách: TV1 (nền tảng và bảo mật)
# Tạo dữ liệu mẫu khi thư mục gốc còn trống, để mở web lên là có cái xem ngay.
from app.core.security import root_dir

SAMPLE = {
    "Tai lieu mon HDH/Chuong 3 - Tien trinh.txt":
        "fork() tao tien trinh con\nexec() thay chuong trinh\nwaitpid() cho con ket thuc\n",
    "Tai lieu mon HDH/Chuong 6 - Dong bo.md":
        "# Dong bo\n\n- mutex\n- semaphore\n- condition variable\n",
    "Tai lieu mon HDH/Bai tap/isSafe.c":
        "#include <stdio.h>\n\nint main(void) {\n    printf(\"Banker\\n\");\n    return 0;\n}\n",
    "Bao cao/de-cuong.md":
        "# De cuong bao cao\n\n1. Gioi thieu\n2. Kien truc\n3. Cac chuc nang\n4. Kiem thu\n",
    "Bao cao/phan-cong.csv":
        "thanh_vien,phan_viec\nTV1,Nen tang va bao mat\nTV2,Duyet thu muc\n"
        "TV3,Thao tac file\nTV4,Tai len tai xuong va kiem thu\n",
    "README.txt":
        "Chao mung den voi Nhom 1 Drive!\nDang nhap admin/123 de sua, khach/123 de xem.\n",
}


def seed_if_empty() -> None:
    root = root_dir()
    if any(p for p in root.iterdir() if not p.name.startswith(".")):
        return
    for rel, content in SAMPLE.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    (root / "Anh").mkdir(exist_ok=True)

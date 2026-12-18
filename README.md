# Nhóm 1 Drive

Ứng dụng quản trị file trên nền web (giống Google Drive thu nhỏ) - Nhóm 1, môn Hệ điều hành ET4290.

Server viết bằng **Python FastAPI**, khung lấy từ phần `ai-service` của repo
[PiCan](https://github.com/MoonHsaltg/PiCan) (cấu trúc `app/core`, `app/api/routes`,
`app/services`, `tests`, CI GitHub Actions). Phần AI và Supabase được bỏ đi vì
project này phải thao tác trực tiếp trên hệ thống file Linux.

Giao diện là HTML + CSS + JavaScript thuần, server phục vụ luôn, không cần cài Node.

## Chạy thử

Cần Linux, macOS hoặc WSL trên Windows (vì dùng `fcntl.flock`, chỉ có trên hệ Unix), Python 3.10 trở lên.

```bash
./run.sh
```

Lần đầu `run.sh` tự tạo môi trường ảo và cài thư viện. Mở <http://localhost:8000>:

| Tài khoản | Mật khẩu | Quyền |
|---|---|---|
| admin | 123 | Xem, tải lên, sửa, xóa |
| admin2 | 123 | Như admin, dùng để demo 2 người cùng sửa 1 file |
| khach | 123 | Chỉ xem và tải về |

File người dùng nằm trong `data/storage/`, nhật ký nằm ở `data/activity.log`.
Lần đầu chạy, server tự tạo vài file mẫu.

Chạy kiểm thử:

```bash
cd server
.venv/bin/pytest -v
```

Tài liệu API tự sinh: <http://localhost:8000/docs>

## Chức năng

- Đăng nhập 2 loại tài khoản, phiên đăng nhập bằng cookie
- Duyệt thư mục, breadcrumb, cây thư mục, sắp xếp theo tên/kích thước/ngày, chọn nhiều file (Ctrl, Shift)
- Xem chi tiết: kích thước, quyền `rwx`, chủ sở hữu, inode, thời gian
- Tìm kiếm theo tên trong toàn Drive
- Tạo thư mục, đổi tên, sao chép, di chuyển, menu chuột phải, phím tắt (Delete, F2, Enter)
- Thùng rác: xóa tạm, khôi phục về đúng chỗ cũ, xóa vĩnh viễn
- Sửa file văn bản ngay trên web, **có khóa**: người khác đang sửa thì không mở được (mã 423)
- Tải lên nhiều file / cả thư mục / kéo thả, có thanh tiến độ
- Tải xuống, tải thư mục dạng `.zip`, chọn nhiều mục rồi tải chung 1 file `.zip` (nén bằng tiến trình con)
- Hạn mức 1GB cho cả Drive: vượt thì chặn tải lên
- Xem trước ảnh, PDF, video, âm thanh, file văn bản
- Thanh dung lượng theo loại file, nhật ký hoạt động (chỉ admin)
- Chặn truy cập ra ngoài thư mục gốc (`../../etc/passwd` bị chặn 403)

## Ai làm file nào

| Thành viên | Server (`server/app/`) | Giao diện (`web/`) | Test |
|---|---|---|---|
| TV1 - Nền tảng và bảo mật | `main.py`, `core/*` (config, security, auth, logger, responses), `services/seed.py`, `api/routes/auth.py` | `js/api.js` | `tests/test_security.py` |
| TV2 - Thư mục và giao diện chung | `api/routes/browse.py` | `index.html`, `css/style.css`, `js/browse.js` | `tests/test_browse.py` |
| TV3 - Thao tác file | `api/routes/fileops.py`, `services/locks.py`, `services/trash.py` | `js/fileops.js` | `tests/test_fileops.py` |
| TV4 - Tải lên, tải xuống, kiểm thử | `api/routes/transfer.py` | `js/transfer.js` | `tests/test_transfer.py`, `tests/conftest.py` |

## Kiến thức Hệ điều hành dùng trong project

| Chức năng | Gọi gì trong Python | System call / khái niệm | Chương |
|---|---|---|---|
| Liệt kê, xem thông tin | `os.scandir`, `os.stat`, `stat.filemode` | `getdents`, `stat`, inode, quyền rwx | Hệ thống file |
| Đổi tên, xóa vào thùng rác, di chuyển | `os.rename`, `shutil.move` | `rename` | Hệ thống file |
| Tạo thư mục | `Path.mkdir` | `mkdir` | Hệ thống file |
| Khóa file khi ghi nhật ký / lưu file | `fcntl.flock` | `flock` (khóa đọc chung, khóa ghi riêng) | Đồng bộ |
| Bảng phiên đăng nhập, bảng khóa, thùng rác | `threading.Lock` | Mutex, critical section | Đồng bộ |
| Nén .zip | `subprocess.run(["zip", ...])` | `fork` + `exec` + `waitpid` | Tiến trình |
| Dung lượng ổ đĩa | `shutil.disk_usage` | `statvfs` | Hệ thống file |
| Server xử lý nhiều người cùng lúc | uvicorn + thread pool | Đa luồng | Luồng |
| Ghi file an toàn | ghi ra `.part` rồi `os.rename` | `rename` là nguyên tử (atomic) | Hệ thống file |

## Quy ước làm việc

- API trả JSON `{"ok": true, "data": ...}` hoặc `{"ok": false, "error": "..."}`. Danh sách API: [docs/API.md](docs/API.md)
- Nhánh: `main` (bản ổn định), `develop` (gộp code), `feature/<ten>` (mỗi người làm)
- Muốn thêm nút trên giao diện: gọi `App.registerAction({...})` trong file JS của mình, không sửa file người khác
- Mở pull request vào `develop`, người kế tiếp review: TV1 → TV2 → TV3 → TV4 → TV1
- Phân công và deadline: [docs/PHAN_CONG.md](docs/PHAN_CONG.md)

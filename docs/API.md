# Danh sách API

Mọi API (trừ `/api/login`, `/health`) cần đăng nhập. API đánh dấu **admin** thì tài khoản khách bị chặn 403.

Kết quả luôn là JSON: `{"ok": true, "data": ...}` hoặc `{"ok": false, "error": "..."}`.
Riêng `download`, `raw`, `zip` trả về file.

| Phương thức | Đường dẫn | Tham số | Quyền | Người làm |
|---|---|---|---|---|
| POST | `/api/login` | `{username, password}` | - | TV1 |
| POST | `/api/logout` | | đăng nhập | TV1 |
| GET | `/api/me` | | đăng nhập | TV1 |
| GET | `/api/logs` | `limit` | admin | TV1 |
| GET | `/api/list` | `path, sort=name\|size\|mtime, order=asc\|desc` | đăng nhập | TV2 |
| GET | `/api/info` | `path` | đăng nhập | TV2 |
| GET | `/api/search` | `q, path` | đăng nhập | TV2 |
| GET | `/api/tree` | `path, depth` | đăng nhập | TV2 |
| POST | `/api/mkdir` | `{path, name}` | admin | TV3 |
| POST | `/api/rename` | `{path, new_name}` | admin | TV3 |
| POST | `/api/delete` | `{paths: [...]}` (vào thùng rác) | admin | TV3 |
| GET | `/api/trash` | | đăng nhập | TV3 |
| POST | `/api/trash/restore` | `{id}` | admin | TV3 |
| POST | `/api/trash/delete` | `{id}` hoặc `{}` để dọn sạch | admin | TV3 |
| POST | `/api/copy` | `{paths, dest, on_conflict?}` (`keep\|replace\|ask`) | admin | TV3 |
| POST | `/api/move` | `{paths, dest, on_conflict?}` (`keep\|replace\|ask`) | admin | TV3 |
| POST | `/api/lock` | `{path}` (lấy khóa + đọc nội dung) | admin | TV3 |
| POST | `/api/save` | `{path, content}` (phải đang giữ khóa) | admin | TV3 |
| POST | `/api/unlock` | `{path}` | admin | TV3 |
| POST | `/api/upload` | form: `path`, `files` (nhiều file) | admin | TV4 |
| GET | `/api/download` | `path` | đăng nhập | TV4 |
| GET | `/api/raw` | `path` (hiển thị trong trình duyệt) | đăng nhập | TV4 |
| GET | `/api/preview` | `path` | đăng nhập | TV4 |
| GET | `/api/zip` | `path` (thư mục) | đăng nhập | TV4 |
| GET | `/api/zip-many` | `paths` lặp lại, vd. `?paths=a.txt&paths=Anh` (tối đa 200 mục) | đăng nhập | TV4 |
| GET | `/api/usage` | | đăng nhập | TV4 |

## Mã lỗi hay gặp

| Mã | Ý nghĩa | Ví dụ |
|---|---|---|
| 400 | Dữ liệu sai | Tên có dấu `/`, chép thư mục vào chính nó |
| 401 | Chưa đăng nhập | Phiên hết hạn |
| 403 | Không có quyền | Khách bấm xóa, đường dẫn `../../etc` |
| 404 | Không tìm thấy | File đã bị người khác xóa |
| 409 | Trùng tên | Tạo thư mục đã có |
| 413 | File quá lớn | Upload vượt 50MB một file, hoặc vượt hạn mức 1GB của cả Drive |
| 423 | Đang bị khóa | Người khác đang sửa file |

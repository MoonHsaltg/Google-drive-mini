# Phân công và deadline

Hôm nay: Chủ nhật 06/12/2026. Hạn nộp (giả định, sửa lại nếu thầy cho ngày khác): **Chủ nhật 20/12/2026**.

Code đã chạy được đủ chức năng chính. Việc của mỗi người trong 2 tuần còn lại:

1. Hiểu hết file của mình để trả lời được khi thầy hỏi
2. Làm thêm 2-3 nâng cấp để có phần "tự làm" khi thuyết trình
3. Viết test, viết phần báo cáo, chuẩn bị phần demo của mình

## Mốc chung cả nhóm

| Mốc | Hạn | Xong khi |
|---|---|---|
| M1. Ai cũng chạy được | T3 08/12, 22h | 4 máy đều chạy `./run.sh`, mở web, `pytest` báo 31 passed. Code đã lên GitHub |
| M2. Xong phần nâng cấp | T6 11/12, 22h | Mỗi người mở pull request vào `develop`, test của mình chạy qua |
| M3. Đóng băng tính năng | CN 13/12, họp tối | TV1 gộp xong, cả nhóm chạy thử chung. **Sau mốc này chỉ sửa lỗi, không thêm tính năng** |
| M4. Nộp phần báo cáo | T4 16/12, 22h | Mỗi người gửi phần báo cáo của mình cho TV3. TV4 chạy xong danh sách test |
| M5. Báo cáo + slide hoàn chỉnh | T6 18/12, 22h | TV3 gom xong báo cáo, TV4 gom xong slide và kịch bản demo |
| M6. Tập dượt | T7 19/12 | Thuyết trình + demo thử 1 lượt đúng giờ, sửa lỗi cuối |
| Nộp bài | CN 20/12 | Nộp báo cáo, slide, link GitHub |

## TV1 - Nền tảng và bảo mật (nhóm trưởng)

File: `server/app/main.py`, `server/app/core/*`, `server/app/services/seed.py`, `server/app/api/routes/auth.py`, `web/js/api.js`

| # | Việc | Hạn |
|---|---|---|
| 1 | Tạo repo GitHub, đẩy code lên, tạo nhánh `develop`, mời 3 bạn, gửi hướng dẫn cài cho cả nhóm | T2 07/12 |
| 2 | Đọc hiểu `safe_path`, `auth.py`, `logger.py`. Tự giải thích được: vì sao `resolve()` chặn được `../`, vì sao bảng phiên cần `threading.Lock` | T3 08/12 |
| 3 | Nâng cấp: chuyển tài khoản ra file `users.json`, băm mật khẩu có salt (`hashlib.pbkdf2_hmac`) | T5 10/12 |
| 4 | Nâng cấp: đăng nhập sai 5 lần thì khóa tài khoản 1 phút | T5 10/12 |
| 5 | Thêm test: symlink trỏ ra ngoài thư mục gốc phải bị chặn, đăng nhập sai 5 lần bị khóa | T6 11/12 |
| 6 | Review pull request, gộp code vào `develop`, chủ trì buổi họp chạy thử | CN 13/12 |
| 7 | Viết báo cáo phần Giới thiệu, Kiến trúc, Bảo mật (safe_path, phiên đăng nhập, mutex, flock nhật ký) | T4 16/12 |
| 8 | Gộp `develop` vào `main`, gắn tag `v1.0` | T6 18/12 |

## TV2 - Thư mục và giao diện chung

File: `server/app/api/routes/browse.py`, `web/index.html`, `web/css/style.css`, `web/js/browse.js`

| # | Việc | Hạn |
|---|---|---|
| 1 | Chạy được project, đọc hiểu `browse.py` và `browse.js`. Giải thích được `os.scandir`, `stat`, inode, chuỗi quyền `-rw-r--r--` | T3 08/12 |
| 2 | Nâng cấp: nút chuyển chế độ xem **danh sách / lưới**, chế độ lưới hiện ảnh thu nhỏ | T5 10/12 |
| 3 | Nâng cấp: cây thư mục bên trái bấm để thu gọn / mở rộng | T5 10/12 |
| 4 | Nâng cấp: lọc tìm kiếm theo loại file (ảnh, tài liệu, code) | T6 11/12 |
| 5 | Thêm test cho phần mới (lọc theo loại, thư mục rỗng, tên tiếng Việt có dấu) | T6 11/12 |
| 6 | Kiểm tra giao diện trên điện thoại và 2 trình duyệt (Chrome, Firefox/Safari) | CN 13/12 |
| 7 | Viết báo cáo phần Cấu trúc thư mục và Giao diện (kèm ảnh chụp màn hình) | T4 16/12 |

## TV3 - Thao tác file + gom báo cáo

File: `server/app/api/routes/fileops.py`, `server/app/services/locks.py`, `server/app/services/trash.py`, `web/js/fileops.js`

| # | Việc | Hạn |
|---|---|---|
| 1 | Chạy được project, đọc hiểu 3 file server. Giải thích được: thùng rác chỉ là `os.rename`, khóa 423 hoạt động thế nào, `flock` khóa đọc và khóa ghi khác nhau ra sao | T3 08/12 |
| 2 | Lập khung báo cáo (mục lục, quy định font, mẫu bảng hình) gửi cả nhóm | T4 09/12 |
| 3 | Nâng cấp: kéo thả file vào một thư mục trong bảng để di chuyển | T5 10/12 |
| 4 | Nâng cấp: khi trùng tên thì hỏi "Thay thế / Giữ cả hai" thay vì tự thêm (1) | T6 11/12 |
| 5 | Nâng cấp: tự xóa vĩnh viễn mục trong thùng rác quá 30 ngày | T6 11/12 |
| 6 | Thêm test cho phần mới | T6 11/12 |
| 7 | Viết báo cáo phần Thao tác file, Thùng rác, Khóa file khi 2 người cùng sửa (có hình demo 423) | T4 16/12 |
| 8 | Gom báo cáo 4 người, sửa cho thống nhất, xuất PDF | T6 18/12 |

## TV4 - Tải lên, tải xuống, kiểm thử + slide

File: `server/app/api/routes/transfer.py`, `web/js/transfer.js`, `server/tests/conftest.py`

| # | Việc | Hạn |
|---|---|---|
| 1 | Chạy được project, đọc hiểu `transfer.py`. Giải thích được: upload đọc từng khúc 1MB, ghi `.part` rồi mới đổi tên, `subprocess.run` = `fork` + `exec` + `waitpid` | T3 08/12 |
| 2 | Viết danh sách test thủ công (bảng: bước làm, kết quả mong đợi, kết quả thật), khoảng 30 dòng | T4 09/12 |
| 3 | Nâng cấp: chặn upload khi tổng dung lượng vượt hạn mức 1GB | T5 10/12 |
| 4 | Nâng cấp: chọn nhiều file rồi bấm "Tải xuống" thì nén chung thành 1 file .zip | T6 11/12 |
| 5 | Thêm test cho phần mới | T6 11/12 |
| 6 | Chạy toàn bộ test thủ công trên bản đã gộp, ghi lỗi vào GitHub Issues giao cho đúng người | T2 14/12 |
| 7 | Viết báo cáo phần Tải lên/tải xuống và Kiểm thử (bảng kết quả test, ảnh `pytest` pass) | T4 16/12 |
| 8 | Làm slide và kịch bản demo 5-7 phút (ai nói phần nào, bấm gì) | T6 18/12 |

## Kịch bản demo gợi ý (TV4 hoàn thiện)

1. TV1: đăng nhập sai, đăng nhập đúng, thử đường dẫn `../../etc/passwd` bị chặn
2. TV2: duyệt thư mục, sắp xếp, tìm kiếm, xem chi tiết (quyền, inode)
3. TV3: tạo thư mục, đổi tên, xóa rồi khôi phục, mở 2 trình duyệt (admin và admin2) cùng sửa 1 file để thấy khóa 423
4. TV4: kéo thả upload, xem trước ảnh, tải thư mục .zip, chạy `pytest` trước mặt thầy

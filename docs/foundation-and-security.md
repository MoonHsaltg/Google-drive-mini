# Foundation and Security

## Hướng dẫn cài đặt

Cài dự án từ nhánh `develop`. Yêu cầu Git và Python 3.10 trở lên.

### 1. Cài môi trường

Nếu Windows chưa có Ubuntu, mở PowerShell với quyền quản trị và chạy lệnh sau.

```powershell
wsl --install -d Ubuntu
```

Khởi động lại nếu được yêu cầu. Mở Ubuntu từ menu Start và tạo tài khoản Linux ở lần mở đầu tiên. [Hướng dẫn cài WSL của Microsoft](https://learn.microsoft.com/en-us/windows/wsl/install).

Trong Ubuntu, cài các gói cần thiết và kiểm tra phiên bản Python.

```bash
sudo apt update
sudo apt install git gh python3 python3-venv
python3 --version
```

Trên Linux và macOS, cài Git, GitHub CLI và Python 3.10+ rồi làm bước 2 trong Terminal.

### 2. Đăng nhập GitHub và tải mã nguồn

Chấp nhận lời mời vào kho mã nguồn. Đăng nhập bằng tài khoản đã được cấp quyền và hoàn tất xác thực trên trình duyệt. [Hướng dẫn đăng nhập GitHub CLI](https://cli.github.com/manual/gh_auth_login).

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git --hostname github.com
git clone -b develop https://github.com/MoonHsaltg/Google-drive-mini.git
cd Google-drive-mini
```

### 3. Tạo môi trường ảo và cài thư viện

```bash
cd server
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
cd ..
```

### 4. Kiểm tra sau khi cài đặt

```bash
bash run.sh
```

Mở [http://localhost:8000](http://localhost:8000/) và đăng nhập bằng tài khoản demo **khach**, mật khẩu **123**.

Khi danh sách tệp hiển thị, phản hồi “Đã cài và chạy được” trong nhóm Hệ điều hành 2026.1. Nếu gặp lỗi, gửi dòng lệnh và ảnh thông báo lỗi.

## Security Notes

December 8, 2026

### Path validation (`server/app/core/security.py`)

`safe_path()` normalizes the input, joins it to the storage root (`base`), and calls `resolve()` to obtain the absolute target path. `resolve()` processes `.` and `..` and follows symbolic links. The next check tests the resolved path against the storage boundary.

The function raises HTTP `403` when `target != base and base not in target.parents`. The target passes this check if it is the root itself or if the root is one of its parent directories. A symbolic link that resolves outside the root fails the check. Direct access to the top-level `.trash` directory and its contents also gets HTTP `403` unless the caller sets `allow_trash=True`.

### Session management (`server/app/core/auth.py`)

After validating the credentials, `login()` generates a random token and stores the username, role, and expiry time in the in-memory `_sessions` dictionary. Subsequent requests carry the token in the `session` cookie. `current_user()` checks the token and removes an expired entry. An absent, invalid, or expired session gets HTTP `401`. `logout()` removes the token from the table.

The same `threading.Lock` protects insertion, lookup and expiry handling, and removal. This mutex gives one thread at a time access to these operations within the server process. The expiry check and removal run in a single critical section, which keeps another thread from modifying the session table between those steps.

### Activity logging (`server/app/core/logger.py`)

Each log entry records the timestamp, username, action, target, and result. The logger uses `fcntl.flock()` to coordinate access through the operating system. `log_action()` requests an exclusive file lock (`fcntl.LOCK_EX`) before appending. `read_logs()` takes a shared lock (`fcntl.LOCK_SH`) while reading. Multiple shared locks can coexist, and an exclusive lock prevents other cooperating readers and writers from acquiring a lock on the file.

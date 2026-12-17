// Phụ trách: TV1 (nền tảng và bảo mật)
// - API: hàm gọi server dùng chung cho cả nhóm (tự xử lý {ok, data, error})
// - UI: hộp thoại, thông báo nhỏ (toast), định dạng kích thước/thời gian
// - Auth: đăng nhập, đăng xuất, kiểm tra phiên khi mở trang
// - Nhật ký hoạt động (chỉ admin)

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

const API = {
  async request(method, url, { params, body, form } = {}) {
    if (params) url += "?" + new URLSearchParams(params);
    const opts = { method, credentials: "same-origin" };
    if (form) opts.body = form;
    else if (body !== undefined) {
      opts.headers = { "Content-Type": "application/json" };
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    let json = null;
    try { json = await res.json(); } catch { /* không phải JSON */ }
    if (!res.ok || !json || json.ok === false) {
      if (res.status === 401 && url.indexOf("/api/login") !== 0) Auth.showLogin();
      const err = new Error((json && (json.error || json.detail)) || `Lỗi ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return json.data;
  },
  get(url, params) { return this.request("GET", url, { params }); },
  post(url, body) { return this.request("POST", url, { body }); },
  // Link tải trực tiếp (để trình duyệt tự tải, cookie tự gửi kèm)
  link(url, params) { return url + "?" + new URLSearchParams(params); },
};

const UI = {
  toast(msg, isError = false) {
    const t = $("#toast");
    t.textContent = msg;
    t.className = "toast show" + (isError ? " err" : "");
    clearTimeout(this._t);
    this._t = setTimeout(() => (t.className = "toast"), 3200);
  },
  error(e) { UI.toast(e.message || String(e), true); },

  esc(s) {
    return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  },
  size(n) {
    if (n == null) return "";
    const u = ["B", "KB", "MB", "GB", "TB"];
    let i = 0;
    while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
    return (i ? n.toFixed(n < 10 ? 1 : 0) : n) + " " + u[i];
  },
  time(sec) {
    const d = new Date(sec * 1000), now = new Date();
    const pad = x => String(x).padStart(2, "0");
    if (d.toDateString() === now.toDateString()) return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
    return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}`;
  },
  fullTime(sec) { return new Date(sec * 1000).toLocaleString("vi-VN"); },

  // Hộp thoại dùng chung. Trả về Promise để viết kiểu: const name = await UI.ask(...)
  _open(html, onReady) {
    return new Promise(resolve => {
      const box = $("#modal-box");
      box.innerHTML = html;
      $("#modal").classList.remove("hidden");
      const close = val => { $("#modal").classList.add("hidden"); box.innerHTML = ""; resolve(val); };
      onReady(box, close);
    });
  },
  ask(title, value = "", okText = "OK") {
    return this._open(`
      <h3>${this.esc(title)}</h3>
      <form><input name="v" value="${this.esc(value)}" autocomplete="off">
      <div class="actions"><button type="button" class="btn" data-x>Hủy</button>
      <button class="btn primary">${this.esc(okText)}</button></div></form>`,
      (box, close) => {
        const input = $("input", box);
        input.focus();
        const dot = value.lastIndexOf(".");
        input.setSelectionRange(0, dot > 0 ? dot : value.length); // chọn phần tên, chừa đuôi
        $("form", box).onsubmit = e => { e.preventDefault(); close(input.value.trim() || null); };
        $("[data-x]", box).onclick = () => close(null);
      });
  },
  confirm(title, message, okText = "Đồng ý", danger = false) {
    return this._open(`
      <h3>${this.esc(title)}</h3><p>${message}</p>
      <div class="actions"><button class="btn" data-x>Hủy</button>
      <button class="btn ${danger ? "danger" : "primary"}" data-ok>${this.esc(okText)}</button></div>`,
      (box, close) => {
        $("[data-x]", box).onclick = () => close(false);
        $("[data-ok]", box).onclick = () => close(true);
        $("[data-ok]", box).focus();
      });
  },
};

// Bấm ra ngoài hộp thoại hoặc Esc thì đóng
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && !$("#modal").classList.contains("hidden")) $("[data-x]", $("#modal"))?.click();
});

const Auth = {
  user: null,

  async init() {
    $("#login-form").addEventListener("submit", e => this.submit(e));
    $("#logout-btn").addEventListener("click", () => this.logout());
    try {
      this.user = await API.get("/api/me");
      this.enter();
    } catch {
      this.showLogin();
    }
  },

  async submit(e) {
    e.preventDefault();
    const f = new FormData(e.target);
    $("#login-error").textContent = "";
    try {
      this.user = await API.post("/api/login", { username: f.get("username"), password: f.get("password") });
      e.target.reset();
      this.enter();
    } catch (err) {
      $("#login-error").textContent = err.message;
    }
  },

  enter() {
    $("#login").classList.add("hidden");
    $("#app").classList.remove("hidden");
    $("#user-name").textContent = this.user.username;
    const role = $("#user-role");
    role.textContent = this.user.role === "admin" ? "Quản trị" : "Chỉ xem";
    role.className = "tag " + this.user.role;
    document.body.classList.toggle("viewer", this.user.role !== "admin");
    App.start();
  },

  showLogin() {
    $("#app").classList.add("hidden");
    $("#login").classList.remove("hidden");
    setTimeout(() => $("#login-form input[name=username]").focus(), 0);
  },

  async logout() {
    await API.post("/api/logout").catch(() => {});
    this.user = null;
    this.showLogin();
  },

  isAdmin() { return this.user && this.user.role === "admin"; },
};

// Nhật ký hoạt động: bảng ai làm gì, lúc nào
const Logs = {
  NAMES: {
    login: "Đăng nhập", mkdir: "Tạo thư mục", rename: "Đổi tên", delete: "Xóa vào thùng rác",
    restore: "Khôi phục", delete_forever: "Xóa vĩnh viễn", copy: "Sao chép", move: "Di chuyển",
    edit: "Sửa nội dung", upload: "Tải lên", download: "Tải xuống", zip: "Tải .zip",
  },
  async render() {
    const rows = await API.get("/api/logs", { limit: 300 });
    $("#toolbar").innerHTML = `<span class="count">${rows.length} hoạt động gần nhất</span>`;
    if (!rows.length) { $("#list").innerHTML = `<div class="empty">Chưa có hoạt động nào</div>`; return; }
    $("#list").innerHTML = `<table class="logs-table"><thead><tr>
      <th class="nosort">Thời gian</th><th class="nosort">Người dùng</th><th class="nosort">Thao tác</th>
      <th class="nosort">Đối tượng</th><th class="nosort hide-sm">Kết quả</th></tr></thead><tbody>
      ${rows.map(r => `<tr><td>${UI.esc(r.time)}</td><td>${UI.esc(r.user)}</td>
        <td>${UI.esc(this.NAMES[r.action] || r.action)}</td><td>${UI.esc(r.target)}</td>
        <td class="hide-sm" style="color:${r.result === "OK" ? "var(--ok)" : "var(--danger)"}">${UI.esc(r.result)}</td></tr>`).join("")}
      </tbody></table>`;
  },
};

document.addEventListener("DOMContentLoaded", () => Auth.init());

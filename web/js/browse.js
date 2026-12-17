// Phụ trách: TV2 (duyệt thư mục + khung giao diện chung)
// App là "bộ khung" của giao diện: giữ trạng thái (đang ở thư mục nào, chọn
// file nào, sắp xếp ra sao), vẽ bảng file, breadcrumb, cây thư mục, tìm kiếm.
// Các thành viên khác KHÔNG sửa bảng trực tiếp mà đăng ký nút bấm qua
// App.registerAction({...}) -> nút tự hiện trên thanh công cụ và menu chuột phải.

const App = {
  // NOTE: layout quản lý kiểu hiển thị danh sách hoặc lưới
  state: { view: "drive", layout: "list", path: "", items: [], selected: new Set(), sort: "name", order: "asc", query: "" },
  actions: [],
  started: false,
  lastClicked: null,

  registerAction(action) { this.actions.push(action); },

  start() {
    if (!this.started) { this.bind(); this.started = true; }
    this.state.selected.clear();
    this.go("");
    this.loadTree();
    if (typeof Transfer !== "undefined") Transfer.loadUsage();
  },

  bind() {
    $$(".nav button").forEach(b => b.addEventListener("click", () => this.switchView(b.dataset.view)));
    // NOTE: Chuyển đổi chế độ hiển thị danh sách/lưới
    $("#list-view-btn").addEventListener("click", () => this.setLayout("list"));
    $("#grid-view-btn").addEventListener("click", () => this.setLayout("grid"));
    $("#refresh-btn").addEventListener("click", () => this.refresh());
    $("#info-btn").addEventListener("click", () => this.toggleDetail());
    $("#search-form").addEventListener("submit", e => { e.preventDefault(); this.search($("#search-input").value); });
    $("#search-input").addEventListener("input", e => { if (!e.target.value && this.state.view === "search") this.go(this.state.path); });
    $("#clear-search").addEventListener("click", () => {
        $("#search-input").value = "";
        $("#clear-search").classList.add("hidden");
        this.search("");
    });
    $("#search-input").addEventListener("input", e => {
        $("#clear-search").classList.toggle("hidden", !e.target.value.trim());
    });

    $("#file-type-filter").addEventListener("change", () => {
      this.renderList();
  });

    const list = $("#list");
    list.addEventListener("click", e => this.onClick(e));
    list.addEventListener("dblclick", e => {
      const row = e.target.closest("tr.row");
      if (row) this.open(this.itemOf(row));
    });
    list.addEventListener("contextmenu", e => this.onContext(e));
    document.addEventListener("click", e => {
      if (!e.target.closest("#ctx")) $("#ctx").classList.add("hidden");
    });
    document.addEventListener("keydown", e => this.onKey(e));
  },

  // ---------- Chuyển màn hình ----------
  setNav(view) { $$(".nav button").forEach(b => b.classList.toggle("active", b.dataset.view === view)); },

  switchView(view) {
    if (view === "drive") return this.go("");
    this.state.view = view;
    this.state.selected.clear();
    this.setNav(view);
    this.renderTreeActive();
    $("#detail").classList.add("hidden");
    $("#breadcrumb").innerHTML = `<button>${view === "trash" ? "Thùng rác" : "Nhật ký hoạt động"}</button>`;
    const job = view === "trash" ? Fileops.renderTrash() : Logs.render();
    job.catch(UI.error);
  },

  async go(path) {
    this.state.view = "drive";
    this.state.path = path;
    this.state.selected.clear();
    this.setNav("drive");
    $("#search-input").value = "";
    try {
      const data = await API.get("/api/list", { path, sort: this.state.sort, order: this.state.order });
      this.state.items = data.items;
      this.renderBreadcrumb();
      this.renderList();
      this.renderTreeActive();
      if (!$("#detail").classList.contains("hidden")) this.renderDetail();
    } catch (e) {
      UI.error(e);
      if (e.status === 404 && path) this.go("");
    }
  },

  async search(q) {
    q = q.trim();
    if (!q) return this.go(this.state.path);
    try {
      const data = await API.get("/api/search", { q });
      this.state.view = "search";
      this.state.query = q;
      this.state.items = data.items;
      this.state.selected.clear();
      $("#breadcrumb").innerHTML = `<button>Kết quả tìm "${UI.esc(q)}"</button>`;
      this.renderList();
    } catch (e) { UI.error(e); }
  },

  // Tải lại màn hình hiện tại + cây thư mục + dung lượng. Ai sửa dữ liệu xong thì gọi hàm này.
  refresh() {
    if (this.state.view === "drive") this.go(this.state.path);
    else if (this.state.view === "search") this.search(this.state.query);
    else this.switchView(this.state.view);
    this.loadTree();
    if (typeof Transfer !== "undefined") Transfer.loadUsage();
  },

  open(item) {
    if (!item) return;
    if (item.is_dir) this.go(item.path);
    else Transfer.preview(item);
  },

  // ---------- Vẽ bảng file ----------
  icon(item) {
    if (item.is_dir) return `<span class="ico folder"></span>`;
    const e = item.ext || "";
    const kind = ({ png: "img", jpg: "img", jpeg: "img", gif: "img", webp: "img", svg: "img",
      pdf: "pdf", doc: "doc", docx: "doc", txt: "doc", md: "doc", csv: "doc", xlsx: "doc", pptx: "doc",
      c: "code", cpp: "code", h: "code", py: "code", js: "code", html: "code", css: "code", sh: "code", json: "code",
      mp4: "media", mp3: "media", mov: "media", wav: "media", webm: "media", zip: "zip", rar: "zip", gz: "zip" })[e] || "";
    return `<span class="ico ${kind}">${UI.esc(e.slice(0, 4).toUpperCase())}</span>`;
  },

  header(key, label, cls = "") {
    const arrow = this.state.sort === key ? `<span class="arrow">${this.state.order === "asc" ? "↑" : "↓"}</span>` : "";
    return `<th data-sort="${key}" class="${cls}">${label} ${arrow}</th>`;
  },

  // NOTE: Chuyển đổi giữa chế độ danh sách và lưới
  setLayout(layout) {
    this.state.layout = layout;
    $("#list-view-btn").classList.toggle("active", layout === "list");
    $("#grid-view-btn").classList.toggle("active", layout === "grid");
    this.renderList();
  },
  
  // NOTE: Hiển thị file theo dạng danh sách hoặc lưới
  renderList() {
    const { items, view, layout = "list" } = this.state;
    const list = $("#list");
    const type = $("#file-type-filter").value;
    const extensions = {
      image: ["png", "jpg", "jpeg", "gif", "webp", "svg", "bmp"],
      document: ["pdf", "doc", "docx", "txt", "rtf", "odt", "xls", "xlsx", "ppt", "pptx", "csv"],
      code: ["js", "py", "html", "css", "c", "cpp", "h", "java", "json", "xml", "sh", "sql"]
    };
    const filteredItems = type === "all" ? items : items.filter(it => {
      const ext = it.name.split(".").pop().toLowerCase();
      return !it.is_dir && extensions[type]?.includes(ext);
    });
    list.classList.toggle("grid-view", layout === "grid");
    if (!filteredItems.length) {
      list.innerHTML = `<div class="empty">${view === "search" ? "Không tìm thấy kết quả nào" : "Thư mục trống." + (Auth.isAdmin() ? " Kéo thả file vào đây để tải lên." : "")}</div>`;
      return this.renderToolbar(filteredItems.length);
    }

    const search = view === "search";
    list.innerHTML = `<table><thead><tr>
      ${this.header("name", "Tên")}
      ${search ? '<th class="nosort hide-sm">Vị trí</th>' : ""}
      ${this.header("mtime", "Sửa đổi lần cuối", "hide-sm")}
      ${this.header("size", "Kích thước")}
   </tr></thead><tbody>
      ${filteredItems.map((it, i) => `
        <tr class="row ${this.state.selected.has(it.path) ? "sel" : ""}" data-i="${it}">
        <td class="name"><div class="nm">${this.icon(it)}<span class="n">${UI.esc(it.name)}</span></div></td>
        ${search ? `<td class="hide-sm muted">${UI.esc(it.path.split("/").slice(0, -1).join("/") || "Drive của tôi")}</td>` : ""}
        <td class="hide-sm muted">${UI.time(it.mtime)}</td>
        <td class="muted">${it.is_dir ? "—" : UI.size(it.size)}</td>
      </tr>`).join("")}
    </tbody></table>`;
    this.renderToolbar(filteredItems.length);
  },

  itemOf(row) { return this.state.items[+row.dataset.i]; },
  selectedItems() { return this.state.items.filter(it => this.state.selected.has(it.path)); },

  onClick(e) {
    const th = e.target.closest("th[data-sort]");
    if (th && this.state.view === "drive") {
      const key = th.dataset.sort;
      this.state.order = this.state.sort === key && this.state.order === "asc" ? "desc" : "asc";
      this.state.sort = key;
      return this.go(this.state.path);
    }
    const row = e.target.closest("tr.row");
    if (!row) { this.state.selected.clear(); return this.paintSelection(); }
    const item = this.itemOf(row), sel = this.state.selected;
    if (e.shiftKey && this.lastClicked != null) {        // Shift: chọn cả đoạn
      const [a, b] = [this.lastClicked, +row.dataset.i].sort((x, y) => x - y);
      for (let i = a; i <= b; i++) sel.add(this.state.items[i].path);
    } else if (e.ctrlKey || e.metaKey) {                   // Ctrl/Cmd: chọn thêm
      sel.has(item.path) ? sel.delete(item.path) : sel.add(item.path);
    } else {
      sel.clear(); sel.add(item.path);
    }
    this.lastClicked = +row.dataset.i;
    this.paintSelection();
  },

  // Chỉ đổi class, không vẽ lại bảng (vẽ lại sẽ làm hỏng double-click)
  paintSelection() {
    $$("#list tr.row").forEach(r => r.classList.toggle("sel", this.state.selected.has(this.itemOf(r).path)));
    this.renderToolbar();
    if (!$("#detail").classList.contains("hidden")) this.renderDetail();
  },

  availableActions(sel) {
    return this.actions.filter(a => (!a.admin || Auth.isAdmin()) && a.when(sel));
  },

  renderToolbar(count = this.state.items.length) {
    const tb = $("#toolbar");
    if (this.state.view === "trash" || this.state.view === "logs") return;
    const sel = this.selectedItems();
    if (!sel.length) {
      tb.innerHTML = `<span class="count">${count} mục</span>`;
      return;
    }
    tb.innerHTML = `<span class="count">Đã chọn ${sel.length}</span>` +
      this.availableActions(sel).map(a =>
        `<button class="btn ${a.danger ? "danger" : ""}" data-act="${a.id}">${a.label}</button>`).join("");
    $$("[data-act]", tb).forEach(b => b.onclick = () => this.run(b.dataset.act));
  },

  run(id) {
    const action = this.actions.find(a => a.id === id);
    const sel = this.selectedItems();
    $("#ctx").classList.add("hidden");
    if (action && action.when(sel)) Promise.resolve(action.run(sel)).catch(UI.error);
  },

  onContext(e) {
    const row = e.target.closest("tr.row");
    if (!row) return;
    e.preventDefault();
    const item = this.itemOf(row);
    if (!this.state.selected.has(item.path)) { this.state.selected.clear(); this.state.selected.add(item.path); this.paintSelection(); }
    const acts = this.availableActions(this.selectedItems());
    const ctx = $("#ctx");
    ctx.innerHTML = acts.map(a => `${a.separator ? "<hr>" : ""}<button class="${a.danger ? "danger" : ""}" data-act="${a.id}">${a.label}</button>`).join("");
    $$("[data-act]", ctx).forEach(b => b.onclick = () => this.run(b.dataset.act));
    ctx.classList.remove("hidden");
    const x = Math.min(e.clientX, innerWidth - ctx.offsetWidth - 8);
    const y = Math.min(e.clientY, innerHeight - ctx.offsetHeight - 8);
    ctx.style.left = x + "px"; ctx.style.top = y + "px";
  },

  onKey(e) {
    if (e.target.matches("input, textarea") || !$("#modal").classList.contains("hidden")
      || !$("#preview").classList.contains("hidden") || $("#app").classList.contains("hidden")) return;
    const map = { Delete: "delete", Backspace: "delete", F2: "rename", Enter: "open" };
    if (map[e.key] && this.selectedItems().length) { e.preventDefault(); this.run(map[e.key]); }
  },

  // ---------- Breadcrumb ----------
  renderBreadcrumb() {
    const parts = this.state.path ? this.state.path.split("/") : [];
    let acc = "";
    const crumbs = [`<button data-p="">Drive của tôi</button>`].concat(parts.map(p => {
      acc = acc ? acc + "/" + p : p;
      return `<span class="sep">›</span><button data-p="${UI.esc(acc)}">${UI.esc(p)}</button>`;
    }));
    $("#breadcrumb").innerHTML = crumbs.join("");
    $$("#breadcrumb button").forEach(b => b.onclick = () => this.go(b.dataset.p));
  },

  // ---------- Cây thư mục bên trái ----------
  async loadTree() {
    try {
      const root = await API.get("/api/tree", { depth: 5 });
      const walk = (node, level) => {
        const children = node.children || [];
        return `<div class="tree-node">
          <div class="tree-row" style="padding-left:${10 + level * 14}px">
            <button class="tree-toggle" ${children.length ? "" : "disabled"}>${children.length ? "▸" : ""}</button>
            <button class="tree-item" data-p="${UI.esc(node.path)}">${UI.esc(node.name)}</button>
          </div>
          ${children.length ? `<div class="tree-children" hidden>${children.map(c => walk(c, level + 1)).join("")}</div>` : ""}
        </div>`;
    };      
      $("#tree").innerHTML = root.children.map(c => walk(c, 0)).join("") || "Chưa có thư mục";
      $$("#tree .tree-toggle").forEach(b => b.onclick = () => {
        const box = b.closest(".tree-node").querySelector(":scope > .tree-children");
        if (box) { box.hidden = !box.hidden; b.textContent = box.hidden ? "▸" : "▾"; }
      });
      $$("#tree .tree-item").forEach(b => b.onclick = () => this.go(b.dataset.p));
      this.renderTreeActive();
    } catch (e) {}
  },

  renderTreeActive() {
    $$("#tree .tree-item").forEach(b =>
      b.classList.toggle("active", this.state.view === "drive" && b.dataset.p === this.state.path)
    );
  },

  // ---------- Bảng chi tiết bên phải ----------
  toggleDetail() {
    const d = $("#detail");
    d.classList.toggle("hidden");
    if (!d.classList.contains("hidden")) this.renderDetail();
  },

  async renderDetail() {
    const sel = this.selectedItems();
    const box = $("#detail");
    if (sel.length > 1) { box.innerHTML = `<h3>Đã chọn ${sel.length} mục</h3>`; return; }
    const path = sel.length ? sel[0].path : this.state.path;
    try {
      const d = await API.get("/api/info", { path });
      const isAdmin = Auth.isAdmin();
      const isImg = ["png", "jpg", "jpeg", "gif", "webp", "svg"].includes(d.ext);
      box.innerHTML = `
        <h3>${this.icon(d)}<span>${UI.esc(d.name || "Drive của tôi")}</span></h3>
        ${isImg ? `<img class="thumb" src="${API.link("/api/raw", { path: d.path })}" alt="">` : ""}
        <dl>
          <dt>Loại</dt><dd>${d.is_dir ? "Thư mục" : (d.ext ? d.ext.toUpperCase() : "File")}</dd>
          ${d.is_dir ? `<dt>Số mục</dt><dd>${d.children}</dd>` : `<dt>Kích thước</dt><dd>${UI.size(d.size)} (${d.size.toLocaleString("vi-VN")} byte)</dd>`}
          <dt>Vị trí</dt><dd>/${UI.esc(d.path)}</dd>
          <dt>Sửa đổi</dt><dd>${UI.fullTime(d.mtime)}</dd>
          <dt>Truy cập</dt><dd>${UI.fullTime(d.atime)}</dd>
          <dt>Quyền</dt><dd><code>${UI.esc(d.permissions)}</code></dd>
          <dt>Quyền hạn</dt><dd>${isAdmin ? "Xem, tải xuống, tạo, sửa, xóa và quản lý tệp" : "Xem và tải xuống"}</dd>
          <dt>Chủ sở hữu</dt><dd>${UI.esc(d.owner)}</dd>
          <dt>Inode</dt><dd>${d.inode}</dd>
          ${d.locked_by ? `<dt>Đang sửa</dt><dd style="color:var(--danger)">${UI.esc(d.locked_by)}</dd>` : ""}
        </dl>`;
    } catch (e) { box.innerHTML = `<p class="error">${UI.esc(e.message)}</p>`; }
  },
};

App.registerAction({ id: "open", label: "Mở", when: s => s.length === 1, run: s => App.open(s[0]) });
App.registerAction({
  id: "info", label: "Xem thông tin", when: s => s.length === 1,
  run: () => { $("#detail").classList.remove("hidden"); App.renderDetail(); },
});

// Phụ trách: TV4 (tải lên, tải xuống, xem trước, dung lượng)

const Transfer = {
  // Tải lên bằng XMLHttpRequest vì fetch() chưa báo được tiến độ (%) upload
  uploadTo(path, files) {
    return new Promise((resolve, reject) => {
      const form = new FormData();
      form.append("path", path);
      files.forEach(f => form.append("files", f, f.name));
      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/upload");
      const row = this.progressRow(files.length === 1 ? files[0].name : `${files.length} file`);
      xhr.upload.onprogress = e => { if (e.lengthComputable) row.set(e.loaded / e.total); };
      xhr.onload = () => {
        let json = {};
        try { json = JSON.parse(xhr.responseText); } catch { }
        if (xhr.status === 200 && json.ok) { row.done(true); resolve(json.data); }
        else { row.done(false, json.error); reject(new Error(json.error || "Tải lên thất bại")); }
      };
      xhr.onerror = () => { row.done(false); reject(new Error("Mất kết nối khi tải lên")); };
      xhr.send(form);
    });
  },

  async upload(files) {
    files = [...files];
    if (!files.length) return;
    try {
      const data = await this.uploadTo(App.state.path, files);
      UI.toast(`Đã tải lên ${data.files.length} file`);
    } catch (e) { UI.error(e); }
    App.refresh();
  },

  // Tải cả thư mục: tạo lại các thư mục con trước, rồi tải file vào đúng chỗ
  async uploadFolder(files) {
    files = [...files];
    if (!files.length) return;
    const base = App.state.path;
    const join = (a, b) => (a ? a + "/" + b : b);
    const groups = {};
    files.forEach(f => {
      const dir = f.webkitRelativePath.split("/").slice(0, -1).join("/");
      (groups[dir] = groups[dir] || []).push(f);
    });
    const dirs = new Set();
    Object.keys(groups).forEach(d => {
      const parts = d.split("/");
      parts.forEach((_, i) => dirs.add(parts.slice(0, i + 1).join("/")));
    });
    try {
      for (const d of [...dirs].sort((a, b) => a.split("/").length - b.split("/").length)) {
        const parent = d.split("/").slice(0, -1).join("/");
        await API.post("/api/mkdir", { path: join(base, parent), name: d.split("/").pop() })
          .catch(e => { if (e.status !== 409) throw e; });   // đã có thì thôi
      }
      for (const [dir, list] of Object.entries(groups)) await this.uploadTo(join(base, dir), list);
      UI.toast(`Đã tải lên thư mục (${files.length} file)`);
    } catch (e) { UI.error(e); }
    App.refresh();
  },

  progressRow(name) {
    const box = $("#uploads");
    if (box.classList.contains("hidden")) {
      box.innerHTML = `<div class="head"><span>Đang tải lên</span><button class="btn ghost" style="color:#fff;padding:0 6px" id="up-close">Đóng</button></div>`;
      box.classList.remove("hidden");
      $("#up-close").onclick = () => box.classList.add("hidden");
    }
    const el = document.createElement("div");
    el.className = "item";
    el.innerHTML = `<div>${UI.esc(name)}</div><div class="bar"><span style="width:0"></span></div>`;
    box.appendChild(el);
    const bar = $(".bar span", el);
    return {
      set: p => (bar.style.width = Math.round(p * 100) + "%"),
      done: (ok, msg) => {
        bar.style.width = "100%";
        bar.style.background = ok ? "var(--ok)" : "var(--danger)";
        if (!ok) el.insertAdjacentHTML("beforeend", `<div class="error small">${UI.esc(msg || "Lỗi")}</div>`);
        $(".head span", box).textContent = "Tải lên xong";
      },
    };
  },

  download(item) {
    const a = document.createElement("a");
    a.href = item.is_dir ? API.link("/api/zip", { path: item.path }) : API.link("/api/download", { path: item.path });
    a.download = "";
    document.body.appendChild(a);
    a.click();
    a.remove();
    if (item.is_dir) UI.toast(`Đang nén "${item.name}" thành .zip...`);
  },

  // NÂNG CẤP: chọn nhiều mục rồi tải chung 1 file .zip
  downloadMany(items) {
    const q = new URLSearchParams();
    items.forEach(i => q.append("paths", i.path));
    const a = document.createElement("a");
    a.href = "/api/zip-many?" + q;
    a.download = "";
    document.body.appendChild(a);
    a.click();
    a.remove();
    UI.toast(`Đang nén ${items.length} mục thành 1 file .zip...`);
  },

  async preview(item) {
    const box = $("#preview-box");
    let body = `<div class="muted" style="padding:40px">Đang tải...</div>`;
    const render = () => {
      box.innerHTML = `
        <div class="preview-head">
          <span class="title">${UI.esc(item.name)}</span>
          ${Auth.isAdmin() && TEXT_EXT.includes(item.ext) ? `<button class="btn" id="pv-edit">Sửa</button>` : ""}
          <button class="btn" id="pv-dl">Tải xuống</button>
          <button class="btn" id="pv-close">Đóng</button>
        </div>
        <div class="preview-body">${body}</div>`;
      $("#pv-close").onclick = () => this.closePreview();
      $("#pv-dl").onclick = () => this.download(item);
      $("#pv-edit")?.addEventListener("click", () => Fileops.edit(item));
    };
    render();
    $("#preview").classList.remove("hidden");
    try {
      const d = await API.get("/api/preview", { path: item.path });
      if (d.kind === "image") body = `<img src="${d.url}" alt="">`;
      else if (d.kind === "video") body = `<video src="${d.url}" controls autoplay></video>`;
      else if (d.kind === "audio") body = `<audio src="${d.url}" controls autoplay style="margin:40px"></audio>`;
      else if (d.kind === "application") body = `<iframe src="${d.url}"></iframe>`;  // pdf
      else if (d.kind === "text") body = `<pre>${UI.esc(d.content)}${d.truncated ? "\n\n... (file dài, chỉ hiện phần đầu)" : ""}</pre>`;
      else body = `<div style="padding:40px;text-align:center">Không xem trước được loại file này, hãy bấm Tải xuống.</div>`;
    } catch (e) { body = `<p class="error" style="padding:40px">${UI.esc(e.message)}</p>`; }
    render();
  },

  closePreview() {
    $("#preview").classList.add("hidden");
    $("#preview-box").innerHTML = "";
  },

  async loadUsage() {
    try {
      const u = await API.get("/api/usage");
      const colors = { "Ảnh": "#d93a3a", "Tài liệu": "#2f6ee8", "Video/Âm thanh": "#8e44ad", "Code": "#138a72", "Khác": "#8a94a8" };
      const segs = Object.entries(u.by_type).filter(([, v]) => v > 0)
        .map(([k, v]) => `<span title="${k}: ${UI.size(v)}" style="width:${Math.max(1, v / u.quota * 100)}%;background:${colors[k]}"></span>`).join("");
      const pct = u.used / u.quota;
      $("#usage").innerHTML = `
        <div class="bar">${segs}</div>
        Đã dùng <b>${UI.size(u.used)}</b> / ${UI.size(u.quota)}
        ${pct >= 0.9 ? `<span style="color:var(--danger)"> (sắp hết)</span>` : ""}<br>
        ${u.files} file · ${u.folders} thư mục<br>
        Ổ đĩa máy chủ còn trống ${UI.size(u.disk_free)}`;
    } catch { }
  },
};

App.registerAction({ id: "download", label: "Tải xuống", separator: true, when: s => s.length === 1 && !s[0].is_dir, run: s => Transfer.download(s[0]) });
App.registerAction({ id: "zip", label: "Tải xuống .zip", when: s => s.length === 1 && s[0].is_dir, run: s => Transfer.download(s[0]) });
App.registerAction({ id: "zip-many", label: "Tải xuống .zip", separator: true, when: s => s.length > 1, run: s => Transfer.downloadMany(s) });

document.addEventListener("DOMContentLoaded", () => {
  $("#file-input").addEventListener("change", e => { Transfer.upload(e.target.files); e.target.value = ""; });
  $("#folder-input").addEventListener("change", e => { Transfer.uploadFolder(e.target.files); e.target.value = ""; });
  document.addEventListener("keydown", e => {
    // Esc đóng xem trước (trình sửa file thì phải bấm Đóng để còn nhả khóa)
    if (e.key === "Escape" && $("#pv-close") && $("#modal").classList.contains("hidden")) Transfer.closePreview();
  });

  // Kéo thả file từ máy tính vào trang để tải lên
  let depth = 0;
  const canDrop = e => Auth.isAdmin() && App.state.view === "drive" && [...e.dataTransfer.types].includes("Files");
  document.addEventListener("dragenter", e => { if (canDrop(e)) { depth++; $("#drop").classList.remove("hidden"); } });
  document.addEventListener("dragleave", e => { if (canDrop(e) && --depth <= 0) { depth = 0; $("#drop").classList.add("hidden"); } });
  document.addEventListener("dragover", e => { if (canDrop(e)) e.preventDefault(); });
  document.addEventListener("drop", e => {
    if (!canDrop(e)) return;
    e.preventDefault();
    depth = 0;
    $("#drop").classList.add("hidden");
    Transfer.upload(e.dataTransfer.files);
  });
});

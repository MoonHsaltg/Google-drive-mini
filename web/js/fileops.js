// Phụ trách: TV3 (thao tác file)
// Tạo thư mục, đổi tên, sao chép, di chuyển, xóa vào thùng rác, khôi phục,
// và sửa file văn bản có khóa (người khác đang sửa thì không mở được).

const TEXT_EXT = ["txt", "md", "csv", "json", "py", "c", "cpp", "h", "sh", "html", "css", "js", "log", "xml", "yml", "yaml", "ini"];

const Fileops = {
  async newFolder() {
    const name = await UI.ask("Thư mục mới", "Thư mục không có tiêu đề", "Tạo");
    if (!name) return;
    try {
      await API.post("/api/mkdir", { path: App.state.path, name });
      UI.toast(`Đã tạo thư mục "${name}"`);
      App.refresh();
    } catch (e) { UI.error(e); }
  },

  async rename(item) {
    const name = await UI.ask("Đổi tên", item.name, "Đổi tên");
    if (!name || name === item.name) return;
    await API.post("/api/rename", { path: item.path, new_name: name });
    UI.toast("Đã đổi tên");
    App.refresh();
  },

  async remove(items) {
    await API.post("/api/delete", { paths: items.map(i => i.path) });
    UI.toast(items.length === 1 ? `Đã chuyển "${items[0].name}" vào thùng rác` : `Đã chuyển ${items.length} mục vào thùng rác`);
    App.refresh();
  },

  // Hộp thoại chọn thư mục đích (dùng cây thư mục của TV2)
  async pickFolder(title, okText) {
    const root = await API.get("/api/tree", { depth: 8 });
    const rows = [];
    const walk = (n, level) => {
      rows.push(`<button type="button" data-p="${UI.esc(n.path)}" style="padding-left:${10 + level * 16}px">${UI.esc(n.name)}</button>`);
      n.children.forEach(c => walk(c, level + 1));
    };
    walk(root, 0);
    return UI._open(`
      <h3>${UI.esc(title)}</h3>
      <div class="picker">${rows.join("")}</div>
      <div class="actions"><button class="btn" data-x>Hủy</button>
      <button class="btn primary" data-ok disabled>${UI.esc(okText)}</button></div>`,
      (box, close) => {
        let chosen = null;
        $$(".picker button", box).forEach(b => b.onclick = () => {
          $$(".picker button", box).forEach(x => x.classList.remove("active"));
          b.classList.add("active");
          chosen = b.dataset.p;
          $("[data-ok]", box).disabled = false;
        });
        $("[data-x]", box).onclick = () => close(null);
        $("[data-ok]", box).onclick = () => close(chosen);
      });
  },

  askConflict(message) {
    return UI._open(`
      <h3>Trùng tên ở thư mục đích</h3>
      <p>${UI.esc(message)}</p>
      <div class="actions">
        <button type="button" class="btn" data-x>Hủy</button>
        <button type="button" class="btn" data-keep>Giữ cả hai</button>
        <button type="button" class="btn danger" data-replace>Thay thế</button>
      </div>`,
      (box, close) => {
        $("[data-x]", box).onclick = () => close(null);
        $("[data-keep]", box).onclick = () => close("keep");
        $("[data-replace]", box).onclick = () => close("replace");
        $("[data-keep]", box).focus();
      });
  },

  async runCopyOrMove(action, paths, dest) {
    try {
      await API.post("/api/" + action, { paths, dest, on_conflict: "ask" });
      return true;
    } catch (err) {
      if (err.status !== 409) throw err;
      const choice = await this.askConflict(err.message);
      if (!choice) return false;
      await API.post("/api/" + action, { paths, dest, on_conflict: choice });
      return true;
    }
  },

  async copyOrMove(items, action) {
    const label = action === "copy" ? "Sao chép" : "Di chuyển";
    const dest = await this.pickFolder(`${label} ${items.length} mục tới...`, label);
    if (dest === null) return;
    try {
      const done = await this.runCopyOrMove(action, items.map(i => i.path), dest);
      if (!done) return;
      UI.toast(`Đã ${label.toLowerCase()} tới "${dest || "Drive của tôi"}"`);
      App.refresh();
    } catch (err) {
      UI.error(err);
    }
  },

  // ---------- Thùng rác ----------
  async renderTrash() {
    const items = await API.get("/api/trash");
    const admin = Auth.isAdmin();
    $("#toolbar").innerHTML = `<span class="count">${items.length} mục trong thùng rác</span>` +
      (admin && items.length ? `<button class="btn danger" id="empty-trash">Dọn sạch thùng rác</button>` : "");
    $("#empty-trash")?.addEventListener("click", async () => {
      if (!await UI.confirm("Dọn sạch thùng rác?", "Tất cả mục sẽ bị xóa vĩnh viễn, không khôi phục được.", "Xóa vĩnh viễn", true)) return;
      await API.post("/api/trash/delete", {}).catch(UI.error);
      UI.toast("Đã dọn sạch thùng rác");
      App.refresh();
    });
    if (!items.length) { $("#list").innerHTML = `<div class="empty">Thùng rác trống</div>`; return; }
    $("#list").innerHTML = `<table><thead><tr><th class="nosort">Tên</th><th class="nosort hide-sm">Vị trí cũ</th>
      <th class="nosort hide-sm">Ngày xóa</th><th class="nosort">Kích thước</th>${admin ? `<th class="nosort"></th>` : ""}</tr></thead><tbody>
      ${items.map(it => `<tr>
        <td class="name"><div class="nm">${App.icon({ is_dir: it.is_dir, ext: it.name.includes(".") ? it.name.split(".").pop().toLowerCase() : "" })}<span class="n">${UI.esc(it.name)}</span></div></td>
        <td class="hide-sm muted">/${UI.esc(it.original.split("/").slice(0, -1).join("/"))}</td>
        <td class="hide-sm muted">${UI.time(it.deleted_at)} · ${UI.esc(it.deleted_by)}</td>
        <td class="muted">${UI.size(it.size)}</td>
        ${admin ? `<td><button class="btn" data-restore="${it.id}">Khôi phục</button>
          <button class="btn ghost danger" data-forever="${it.id}">Xóa vĩnh viễn</button></td>` : ""}
      </tr>`).join("")}</tbody></table>`;
    $$("[data-restore]").forEach(b => b.onclick = async () => {
      try {
        const r = await API.post("/api/trash/restore", { id: b.dataset.restore });
        UI.toast(`Đã khôi phục về /${r.path}`);
        App.refresh();
      } catch (e) { UI.error(e); }
    });
    $$("[data-forever]").forEach(b => b.onclick = async () => {
      if (!await UI.confirm("Xóa vĩnh viễn?", "Mục này sẽ không khôi phục được nữa.", "Xóa vĩnh viễn", true)) return;
      await API.post("/api/trash/delete", { id: b.dataset.forever }).catch(UI.error);
      App.refresh();
    });
  },

  // ---------- Sửa file văn bản có khóa ----------
  async edit(item) {
    let data;
    try {
      data = await API.post("/api/lock", { path: item.path });
    } catch (e) {
      return UI.toast(e.status === 423 ? `Không mở được: ${e.message}` : e.message, true);
    }
    const box = $("#preview-box");
    box.innerHTML = `
      <div class="preview-head">
        <span class="title">Đang sửa: ${UI.esc(item.name)}</span>
        <span class="lockinfo" id="lockinfo">Bạn đang giữ khóa, người khác không sửa được</span>
        <button class="btn" id="ed-save">Lưu</button>
        <button class="btn" id="ed-close">Đóng</button>
      </div>
      <div class="preview-body"><textarea id="ed-text" spellcheck="false"></textarea></div>`;
    $("#ed-text").value = data.content;
    $("#preview").classList.remove("hidden");
    let dirty = false;
    $("#ed-text").addEventListener("input", () => (dirty = true));

    // Cứ 2 phút xin gia hạn khóa 1 lần (khóa tự hết hạn sau 5 phút)
    const renew = setInterval(() => API.post("/api/lock", { path: item.path }).catch(() => {}), 120000);

    const save = async () => {
      try {
        await API.post("/api/save", { path: item.path, content: $("#ed-text").value });
        dirty = false;
        $("#lockinfo").textContent = "Đã lưu lúc " + new Date().toLocaleTimeString("vi-VN");
      } catch (e) { UI.error(e); }
    };
    const close = async () => {
      if (dirty && !await UI.confirm("Chưa lưu", "Đóng mà không lưu thay đổi?", "Đóng không lưu", true)) return;
      clearInterval(renew);
      await API.post("/api/unlock", { path: item.path }).catch(() => {});
      $("#preview").classList.add("hidden");
      box.innerHTML = "";
      App.refresh();
    };
    $("#ed-save").onclick = save;
    $("#ed-close").onclick = close;
    $("#ed-text").addEventListener("keydown", e => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s") { e.preventDefault(); save(); }
    });
  },
};

const one = s => s.length === 1;
App.registerAction({ id: "edit", label: "Sửa nội dung", admin: true,
  when: s => one(s) && !s[0].is_dir && TEXT_EXT.includes(s[0].ext), run: s => Fileops.edit(s[0]) });
App.registerAction({ id: "rename", label: "Đổi tên", admin: true, separator: true, when: one, run: s => Fileops.rename(s[0]) });
App.registerAction({ id: "copy", label: "Sao chép tới...", admin: true, when: s => s.length > 0, run: s => Fileops.copyOrMove(s, "copy") });
App.registerAction({ id: "move", label: "Di chuyển tới...", admin: true, when: s => s.length > 0, run: s => Fileops.copyOrMove(s, "move") });
App.registerAction({ id: "delete", label: "Xóa", admin: true, danger: true, separator: true,
  when: s => s.length > 0, run: s => Fileops.remove(s) });

// Nút "+ Mới" ở thanh bên trái
document.addEventListener("DOMContentLoaded", () => {
  const menu = $("#new-menu");
  $("#new-btn").addEventListener("click", e => { e.stopPropagation(); menu.classList.toggle("hidden"); });
  document.addEventListener("click", () => menu.classList.add("hidden"));
  $$("[data-new]", menu).forEach(b => b.addEventListener("click", () => {
    menu.classList.add("hidden");
    if (b.dataset.new === "folder") Fileops.newFolder();
    else if (b.dataset.new === "upload") $("#file-input").click();
    else $("#folder-input").click();
  }));
});

// ---------- Nâng cấp 1: Kéo thả file/thư mục vào thư mục trong bảng để di chuyển ----------

document.addEventListener("DOMContentLoaded", () => {
  const list = $("#list");
  if (!list) return;

  let dragPaths = null;
  let overRow = null;
  let dragGhost = null;

  const clearGhost = () => {
    if (dragGhost) {
      dragGhost.remove();
      dragGhost = null;
    }
  };

  const createDragGhost = (leadItem, count) => {
    clearGhost();

    const wrap = document.createElement("div");
    wrap.style.cssText =
      "position:fixed;top:-9999px;left:-9999px;z-index:9999;pointer-events:none;padding:6px 10px 6px 0;";

    // Nếu kéo nhiều mục -> thêm lớp thẻ phía sau tạo hiệu ứng xếp chồng
    if (count > 1) {
      const back = document.createElement("div");
      back.style.cssText =
        "position:absolute;top:11px;left:5px;right:5px;bottom:1px;background:#eef3fd;border:1px solid #c2d7fa;border-radius:8px;";
      wrap.appendChild(back);
    }

    // Thẻ chính hiển thị icon + tên mục
    const card = document.createElement("div");
    card.style.cssText =
      "position:relative;display:inline-flex;align-items:center;gap:8px;max-width:260px;padding:8px 14px;background:#fff;border:1px solid #dadce0;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,0.15);font:500 13px/1.3 system-ui,-apple-system,sans-serif;color:#202124;";
    card.innerHTML =
      App.icon(leadItem) +
      `<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${UI.esc(leadItem.name)}</span>`;
    wrap.appendChild(card);

    // Nếu kéo nhiều mục -> gắn huy hiệu số lượng ở góc trên phải
    if (count > 1) {
      const badge = document.createElement("span");
      badge.textContent = String(count);
      badge.style.cssText =
        "position:absolute;top:0;right:2px;min-width:20px;height:20px;padding:0 6px;border-radius:999px;background:#1a73e8;color:#fff;font:600 11px/20px system-ui,-apple-system,sans-serif;text-align:center;box-shadow:0 2px 6px rgba(0,0,0,0.2);";
      wrap.appendChild(badge);
    }

    document.body.appendChild(wrap);
    dragGhost = wrap;
    return wrap;
  };

  const clearHighlight = (row) => {
    if (!row) return;
    row.style.outline = "";
    row.style.backgroundColor = "";
    if (overRow === row) overRow = null;
  };

  const setHighlight = (row) => {
    if (overRow && overRow !== row) clearHighlight(overRow);
    row.style.outline = "2px solid #1a73e8";
    row.style.backgroundColor = "rgba(26, 115, 232, 0.08)";
    overRow = row;
  };

  const syncDraggable = () => {
    const canDrag = Auth.isAdmin() && App.state.view === "drive";
    $$("tr.row", list).forEach((row) => {
      row.draggable = canDrag;
    });
  };

  // Tự động gắn lại draggable="true" mỗi khi browse.js vẽ lại bảng #list
  new MutationObserver(syncDraggable).observe(list, { childList: true, subtree: true });
  syncDraggable();

  const canDropTo = (row) => {
    if (!dragPaths || !row || !Auth.isAdmin() || App.state.view !== "drive") return null;
    const target = App.itemOf(row);
    if (!target || !target.is_dir) return null;
    if (dragPaths.includes(target.path)) return null;
    if (dragPaths.some((p) => target.path.startsWith(p + "/"))) return null;
    return target;
  };

  list.addEventListener("dragstart", (e) => {
    if (!Auth.isAdmin() || App.state.view !== "drive") return;
    const row = e.target.closest("tr.row");
    if (!row) return;

    const item = App.itemOf(row);
    if (!item) return;

    const selected = App.state.selected.has(item.path) ? App.selectedItems() : [item];
    dragPaths = selected.map((it) => it.path);

    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", JSON.stringify(dragPaths));

    // Hiển thị thẻ tên gọn (có xếp chồng + số lượng nếu kéo nhiều mục)
    const ghost = createDragGhost(item, dragPaths.length);
    e.dataTransfer.setDragImage(ghost, 20, 20);
  });

  list.addEventListener("dragover", (e) => {
    if (!dragPaths) return;
    const row = e.target.closest("tr.row");
    const target = canDropTo(row);
    if (!target) {
      clearHighlight(overRow);
      return;
    }
    e.preventDefault();
    e.stopPropagation();
    e.dataTransfer.dropEffect = "move";
    setHighlight(row);
  });

  list.addEventListener("dragleave", (e) => {
    if (!dragPaths) return;
    const row = e.target.closest("tr.row");
    if (row && !row.contains(e.relatedTarget)) {
      clearHighlight(row);
    }
  });

  list.addEventListener("drop", async (e) => {
    if (!dragPaths) return;
    const row = e.target.closest("tr.row");
    const target = canDropTo(row);
    const paths = dragPaths;

    clearHighlight(overRow);
    clearGhost();
    dragPaths = null;

    if (!target) return;
    e.preventDefault();
    e.stopPropagation();

    try {
      const done = await Fileops.runCopyOrMove("move", paths, target.path);
      if (done) {
        UI.toast(`Đã di chuyển ${paths.length} mục vào "${target.name}"`);
        App.refresh();
      }
    } catch (err) {
      UI.error(err);
    }
  });

  list.addEventListener("dragend", () => {
    dragPaths = null;
    clearHighlight(overRow);
    clearGhost();
  });
});
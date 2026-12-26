// All player choices stay in this browser. Opening the store never counts as a claim.
export default function ({ parentElement, data }) {
  const root = parentElement.querySelector(".gifts");
  const key = "dada.public-gifts.v1";
  const visitKey = "dada.opened-gifts.v1";
  let durable = true;
  function load(name) {
    try {
      const parsed = JSON.parse(localStorage.getItem(name) || "[]");
      if (Array.isArray(parsed)) return new Set(parsed.filter(v => typeof v === "string"));
    } catch { durable = false; }
    return new Set();
  }
  function save(name, items) {
    try { localStorage.setItem(name, JSON.stringify([...items])); }
    catch { durable = false; }
  }
  let saved = load(key);
  let opened = load(visitKey);
  const make = (tag, text, cls = "") => {
    const el = document.createElement(tag);
    el.className = cls;
    el.textContent = text;
    return el;
  };
  const link = (href, text, cls) => {
    const a = make("a", text, cls);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    return a;
  };
  const button = (text, action, cls) => {
    const b = make("button", text, cls);
    b.type = "button";
    b.onclick = action;
    return b;
  };
  const note = make("div", "", "note");
  note.setAttribute("role", "status");
  const started = Date.now();
  const now = () => data.now + Math.max(0, Date.now() - started);
  function isExpired(row) {
    return row.expired || (row.end && row.end <= now());
  }
  function bucket(row) {
    if (saved.has(row.code)) return "done";
    return isExpired(row) ? "archive" : row.group;
  }
  function toggle(row) {
    const undo = saved.has(row.code);
    if (undo) {
      saved.delete(row.code);
      opened.delete(row.code);
      save(visitKey, opened);
    } else saved.add(row.code);
    save(key, saved);
    note.textContent = row.code + (undo ? " 已取消標記。" : " 已標記，可在「已領」復原。");
    draw();
  }
  const labels = { verified: "優先兌換", check: "待核對", done: "已領", archive: "舊碼" };
  let current = root.dataset.view || "verified";
  function storeLink(row, brief) {
    const visited = opened.has(row.code);
    const a = link(row.url, visited ? "再開官方頁 ↗" : brief ? "帶碼兌換 ↗" : "帶碼去官方兌換 ↗", "go");
    a.addEventListener("click", event => {
      if (isExpired(row) || bucket(row) !== "verified") {
        event.preventDefault();
        draw();
        return;
      }
      opened.add(row.code);
      save(visitKey, opened);
      // Never infer a successful redemption from opening the external page.
      setTimeout(draw, 0);
    });
    return a;
  }
  function pending() {
    // The server has already sorted by expiry. Preserve that order per group.
    return data.rows.filter(row => bucket(row) === "verified" && row.url)
      .sort((a, b) => Number(opened.has(a.code)) - Number(opened.has(b.code)));
  }
  function home() {
    root.replaceChildren();
    const first = pending()[0];
    if (!first) return;
    const strip = make("div", "", "priority");
    const summary = make("div", "", "summary");
    const status = opened.has(first.code) ? "已開啟，待確認" : "官方已核對";
    summary.append(make("strong", first.code), make("div", status + " · " + first.note.slice(5), "date"));
    strip.append(summary, storeLink(first, true));
    root.append(strip);
  }
  function card(row) {
    const expired = isExpired(row);
    const done = saved.has(row.code);
    const tile = make("article", "", row.verified && !expired && !done ? "featured" : "");
    const meta = make("div", "", "meta");
    const status = expired ? "已截止" : done ? "已標記" : row.ingame ? "遊戲內輸入" :
      opened.has(row.code) ? "已開啟，尚未確認入帳" : row.verified ? row.limits || "已核對" : "尚未核對";
    meta.append(make("span", status, "tag"));
    const sources = make("details", "", "evidence");
    sources.append(make("summary", "查看來源（" + row.evidence.length + "）"));
    for (const [name, url] of row.evidence) sources.append(link(url, name + " ↗", "source"));
    const title = make("div", "", "title");
    title.append(make("strong", row.code));
    if (!expired && !done) {
      title.append(button("複製", async e => {
        const el = e.currentTarget;
        try {
          await navigator.clipboard.writeText(row.code);
          el.textContent = "已複製";
          setTimeout(() => { el.textContent = "複製"; }, 2000);
        } catch { el.textContent = "請長按序號複製"; }
      }, "copy"));
    }
    tile.append(meta, title, make("div", row.note.replace(" 截止", expired ? " 已截止" : " 截止"), "date"));
    if (row.reward && !expired) tile.append(make("p", row.reward));
    tile.append(make("div", row.decision, "reason"), sources);
    const actions = make("div", "", "actions");
    if (bucket(row) === "verified" && row.url) {
      actions.append(storeLink(row, false));
    } else if (row.ingame && !expired && !done) {
      actions.append(make("span", "請至遊戲內輸入"));
    }
    if (done || bucket(row) === "verified") {
      actions.append(button(done ? "取消已領" : "標記已領", () => toggle(row), "mark"));
      tile.append(actions);
    }
    return tile;
  }
  function draw() {
    if (data.brief) return home();
    root.dataset.view = current;
    const tabs = make("div", "", "tabs");
    for (const [id, label] of Object.entries(labels)) {
      const count = data.rows.filter(r => bucket(r) === id).length;
      const tab = button(label + " " + count, () => {
        current = id;
        note.textContent = "";
        draw();
        root.querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
      });
      tab.setAttribute("aria-pressed", String(current === id));
      tabs.append(tab);
    }
    const messages = {
      verified: "目前沒有其他已核對的通用碼。新碼確認後會自動顯示。",
      check: "目前沒有新增的待核對序號。",
      archive: "目前沒有舊碼。",
      done: "官方顯示兌換成功後，回來按「標記已領」。"
    };
    const list = data.rows.filter(row => bucket(row) === current);
    if (current === "verified") list.sort((a, b) => Number(opened.has(a.code)) - Number(opened.has(b.code)));
    const grid = make("div", "", "list");
    if (list.length) grid.append(...list.map(card));
    root.replaceChildren(tabs, note);
    if (!list.length) root.append(make("p", messages[current], "hint"));
    else if (current === "archive") root.append(make("p", "含已截止及公布超過 30 天、期限不明的序號。已截止的碼不提供兌換。", "hint"));
    else if (current === "check") root.append(make("p", "社群整理或轉載，仍待核對。期限與剩餘名額以官方回覆為準。", "hint"));
    if (!durable) root.append(make("p", "瀏覽器限制儲存，重新整理後標記可能消失。", "hint"));
    root.append(grid);
  }
  let timer;
  function refresh() {
    clearTimeout(timer);
    draw();
    const cutoff = Math.min(...data.rows.filter(r => r.end && !isExpired(r)).map(r => r.end));
    if (Number.isFinite(cutoff)) timer = setTimeout(refresh, Math.min(2147483647, Math.max(1, cutoff - now() + 10)));
  }
  function sync(event) {
    if (event.key !== key && event.key !== visitKey && event.key !== null) return;
    saved = load(key);
    opened = load(visitKey);
    refresh();
  }
  function resume() {
    if (!document.hidden && data.rows.some(r => !r.expired && isExpired(r))) refresh();
  }
  refresh();
  window.addEventListener("storage", sync);
  document.addEventListener("visibilitychange", resume);
  return () => {
    window.removeEventListener("storage", sync);
    document.removeEventListener("visibilitychange", resume);
    clearTimeout(timer);
  };
}

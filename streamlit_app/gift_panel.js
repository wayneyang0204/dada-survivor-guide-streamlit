// All player choices stay in this browser. Opening the store never counts as a claim.
export default function ({ parentElement, data }) {
  const root = parentElement.querySelector(".gifts");
  const key = "dada.public-gifts.v1";
  let saved = new Set();
  let durable = true;
  try {
    const parsed = JSON.parse(localStorage.getItem(key) || "[]");
    if (Array.isArray(parsed)) saved = new Set(parsed.filter(v => typeof v === "string"));
  } catch { durable = false; }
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
  const now = () => data.now + performance.now() - started;
  const started = performance.now();
  function isExpired(row) {
    return row.expired || (row.end && row.end <= now());
  }
  function bucket(row) {
    if (saved.has(row.code)) return "done";
    return isExpired(row) ? "archive" : row.group;
  }
  function toggle(row) {
    const undo = saved.has(row.code);
    if (undo) saved.delete(row.code);
    else saved.add(row.code);
    try { localStorage.setItem(key, JSON.stringify([...saved])); }
    catch { durable = false; }
    note.textContent = row.code + (undo ? " 已取消標記。" : " 已標記，可在「已領」復原。");
    draw();
  }
  const labels = { verified: "官方已核對", check: "待核對", done: "已領", archive: "舊碼" };
  let current = root.dataset.view || (data.rows.some(r => bucket(r) === "verified") ? "verified" :
    data.rows.some(r => bucket(r) === "check") ? "check" : "verified");
  function card(row) {
    const expired = isExpired(row);
    const done = saved.has(row.code);
    const tile = make("article", "", row.verified && !expired && !done ? "featured" : "");
    const meta = make("div", "", "meta");
    const status = expired ? "已截止" : done ? "已標記" : row.ingame ? "遊戲內輸入" :
      row.verified ? "限量 · 每人一次" : "期限待核對";
    meta.append(make("span", status, "tag"), link(row.link, row.source + " ↗", "source"));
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
    const actions = make("div", "", "actions");
    if (!expired && !done && row.url) {
      actions.append(link(row.url, "帶碼去官方兌換 ↗", "go"));
    } else if (row.ingame && !expired && !done) {
      actions.append(make("span", "請至遊戲內輸入"));
    }
    if (done || !expired) {
      actions.append(button(done ? "取消已領" : "標記已領", () => toggle(row), "mark"));
      tile.append(actions);
    }
    return tile;
  }
  function draw() {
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
      verified: "目前沒有待領的已核對通用碼。可切換到「已領」或「待核對」查看。",
      check: "目前沒有新增的待核對序號。",
      archive: "目前沒有舊碼。",
      done: "官方顯示兌換成功後，回來按「標記已領」。"
    };
    const list = data.rows.filter(row => bucket(row) === current);
    const grid = make("div", "", "list");
    if (list.length) grid.append(...list.map(card));
    root.replaceChildren(tabs, note);
    if (!list.length) root.append(make("p", messages[current], "hint"));
    else if (current === "archive") root.append(make("p", "含已截止及公布超過 30 天、期限不明的序號。已截止的碼不提供兌換。", "hint"));
    else if (current === "check") root.append(make("p", "社群整理或轉載，仍待核對。期限與剩餘名額以官方回覆為準。", "hint"));
    if (!durable) root.append(make("p", "瀏覽器限制儲存，重新整理後標記可能消失。", "hint"));
    root.append(grid);
  }
  draw();
  // Drop stale actions even if the app has not refreshed since midnight.
  const cutoff = Math.min(...data.rows.filter(r => r.end && !isExpired(r)).map(r => r.end));
  if (cutoff - now() < 2147483647) {
    const timer = setTimeout(draw, Math.max(1, cutoff - now() + 10));
    return () => clearTimeout(timer);
  }
}

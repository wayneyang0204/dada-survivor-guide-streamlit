// No account fields are sent to Streamlit. A transfer requires a local export and confirmation.
export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector(".gifts");
  let resizeForm;
  const bookKey = "dada.gift-accounts.v1";
  const tabKey = "dada.gift-selection.v1";
  const claimKey = id => "dada.public-gifts.v1" + (id ? "." + id : "");
  const openKey = id => "dada.opened-gifts.v1" + (id ? "." + id : "");
  let durable = true;
  const fallback = new Map();
  function read(name, empty) {
    if (fallback.has(name)) return fallback.get(name);
    try {
      return JSON.parse(localStorage.getItem(name)) ?? empty;
    } catch { durable = false; }
    return empty;
  }
  function write(name, value) {
    try {
      if (value === null) localStorage.removeItem(name);
      else localStorage.setItem(name, JSON.stringify(value));
      fallback.delete(name);
    } catch {
      durable = false;
      fallback.set(name, value);
    }
  }
  function load(name) {
    const parsed = read(name, []);
    return new Set(Array.isArray(parsed) ? parsed.filter(v => typeof v === "string") : []);
  }
  function save(name, items) {
    write(name, [...items]);
  }
  function readBook() {
    const book = read(bookKey, {});
    return Array.isArray(book.items) ? book.items.filter(a => a && typeof a.id === "string" && /^[a-f0-9-]{36}$/.test(a.id)
      && typeof a.name === "string" && typeof a.number === "string" && /^\d{1,24}$/.test(a.number)) : [];
  }
  function choice() {
    try { return sessionStorage.getItem(tabKey) ?? read(bookKey, {}).last; }
    catch { return read(bookKey, {}).last; }
  }
  let accounts = readBook();
  const selectedId = choice();
  let account = accounts.find(a => a.id === selectedId);
  try { sessionStorage.setItem(tabKey, account?.id || ""); } catch {}
  let key = claimKey(account?.id), visitKey = openKey(account?.id);
  let saved = load(key), opened = load(visitKey);
  const masked = a => "尾號 " + a.number.slice(-4);
  const accountLabel = a => a ? a.name + " · " + masked(a) : "訪客";
  function activate(next, persist = true) {
    account = next;
    key = claimKey(next?.id);
    visitKey = openKey(next?.id);
    saved = load(key);
    opened = load(visitKey);
    const last = next?.id || "";
    // Keep a tab on its own account when another tab switches profiles.
    try { sessionStorage.setItem(tabKey, last); } catch {}
    if (persist) write(bookKey, {items: accounts, last});
    current = "verified";
    query = "";
    limit = 6;
    editor = null;
    note.textContent = "";
  }
  function switchTo(id, code) {
    accounts = readBook();
    const next = accounts.find(a => a.id === id);
    activate(next);
    root.dataset.selected = code || "";
    if (id && !next) note.textContent = "該帳號已移除，已切回訪客。";
    refresh();
  }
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
  const day = 86400000, taipei = 8 * 3600000;
  const calendarDay = stamp => Math.floor((stamp + taipei) / day);
  function deadline(row) {
    if (!row.end || isExpired(row)) return "";
    const days = calendarDay(row.end - 1) - calendarDay(now());
    if (days === 0) return "今天截止";
    return days === 1 ? "明天截止" : days + " 天後截止";
  }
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
      if (eligible(row)) {
        current = "verified";
        root.dataset.selected = row.code;
      }
    } else saved.add(row.code);
    save(key, saved);
    note.textContent = (account ? account.name + " · " : "") + row.code + (undo ? " 已取消標記。" : " 已標記，可在「已領」復原。");
    draw();
  }
  const labels = { verified: "優先兌換", check: "待核對", done: "已領", archive: "舊碼" };
  let current = root.dataset.view || "verified";
  let query = "", limit = 6, editor = data.handoff ? "mobile" : null, batch = null;
  let receiveFirst = data.handoff === "receive";
  // No message listeners, login fields or proxy. Only a live, reviewed public
  // code can address the fixed official store. Never add a player ID to a URL.
  function publicCode(row) {
    return row.group === "verified" && !isExpired(row) && row.verified && !row.ingame && row.end > now()
      && /^[a-zA-Z0-9_-]{3,48}$/.test(row.code)
      && row.url === "https://store.habby.com/game/3?page=giftcode&giftcode=" + row.code;
  }
  function eligible(row) {
    return publicCode(row) && !saved.has(row.code);
  }
  function liveCodes() {
    const byCode = new Map();
    for (const row of data.rows.filter(publicCode).sort((a, b) => a.end - b.end)) {
      if (!byCode.has(row.code)) byCode.set(row.code, row);
    }
    return [...byCode.values()];
  }
  function nextAccount(plan = queue()) {
    const next = plan.ready.find(item => item.person.id !== account?.id);
    return next && {other:next.person, row:next.row};
  }
  function pending() {
    return liveCodes().filter(row => !saved.has(row.code));
  }
  // Derive the queue from the latest reviewed feed and the local per-account marks.
  // Never persist a second list of claims, or send a player list to Streamlit.
  function queue(imports = []) {
    const ready = [];
    const merged = new Map(imports.map(item => [item.person.id, new Set(item.marks)]));
    const profiles = [...accounts, ...imports.filter(item => item.fresh).map(item => item.person)]
      .map(person => ({person, marks: merged.get(person.id) || load(claimKey(person.id))}));
    const codes = liveCodes();
    let marked = 0, skipped = 0;
    for (const row of codes) {
      for (const {person, marks} of profiles) {
        const id = person.id + ":" + row.code;
        if (marks.has(row.code)) marked++;
        else if (batch?.skipped.has(id)) skipped++;
        else ready.push({id, person, row});
      }
    }
    return {ready, marked, skipped, total: codes.length * profiles.length};
  }
  function startBatch() {
    accounts = readBook();
    batch = {original: account?.id, skipped: new Set(), copy: true};
    refresh();
  }
  function batchEntry() {
    const entry = make("div", "", "batch-entry");
    const plan = queue();
    if (!plan.ready.length || plan.total < 2) return entry;
    const info = make("div", "", "batch-info");
    const first = plan.ready[0];
    info.append(make("b", "全帳號待領 " + plan.ready.length + " 筆"),
      make("span", "首筆　" + accountLabel(first.person) + " · " + first.row.code, "batch-first"),
      make("span", "逐筆複製編號，請自行驗證送出。"));
    entry.append(info, button("連續兌換", startBatch, "go"));
    return entry;
  }
  function leaveBatch() {
    const original = batch.original;
    batch = null;
    accounts = readBook();
    activate(accounts.find(a => a.id === original), false);
    refresh();
  }
  function batchHead(plan) {
    const head = make("div", "", "batch-head");
    const info = make("div", "", "batch-info");
    info.setAttribute("role", "status");
    info.append(make("b", "全帳號連續兌換"),
      make("span", "待領 " + plan.ready.length + " 筆 · 已標記 " + plan.marked + " 筆" +
        (plan.skipped ? " · 略過 " + plan.skipped + " 筆" : "")));
    head.append(info, button("返回清單", leaveBatch, "quiet"));
    const bar = make("progress");
    bar.setAttribute("aria-label", "已標記領取進度");
    bar.max = plan.total || 1;
    bar.value = plan.marked;
    head.append(bar);
    return head;
  }
  function advance(item, confirmed) {
    if (!batch || batch.cursor !== item.id) return;
    accounts = readBook();
    const person = accounts.find(p => p.id === item.person.id);
    if (!person || person.number !== item.person.number || !publicCode(item.row)) {
      leaveBatch();
      note.textContent = "帳號或期限已變更，這筆沒有標記。請重新核對。";
      return;
    }
    const marks = load(claimKey(person.id));
    if (confirmed && !marks.has(item.row.code)) {
      marks.add(item.row.code);
      save(claimKey(person.id), marks);
      batch.last = item;
    } else if (!confirmed) batch.skipped.add(item.id);
    batch.cursor = null;
    batch.copy = true;
    refresh();
  }
  function undoBatch() {
    const {person, row, id} = batch.last;
    const marks = load(claimKey(person.id));
    if (marks.delete(row.code)) save(claimKey(person.id), marks);
    const visits = load(openKey(person.id));
    if (visits.delete(row.code)) save(openKey(person.id), visits);
    batch.last = null;
    batch.cursor = id;
    refresh();
  }
  function drawBatch() {
    const plan = queue();
    const item = plan.ready.find(job => job.id === batch.cursor) || plan.ready[0];
    const copy = batch.copy;
    batch.copy = false;
    root.replaceChildren(batchHead(plan));
    if (!durable) root.append(make("p", "瀏覽器未能儲存，關閉後可能遺失進度。", "hint"));
    if (item) {
      activate(item.person, false);
      batch.cursor = item.id;
      redeem([item.row], item, copy);
    } else {
      batch.cursor = null;
      const box = make("div", "", "finished");
      box.append(make("b", plan.skipped ? "還有 " + plan.skipped + " 筆略過，未標記已領。" :
        plan.total ? "有效序號都已標記，請以官方發放結果為準。" : "目前沒有可連續兌換的序號。"));
      if (plan.skipped) box.append(button("繼續略過的項目", () => {
        batch.skipped.clear();
        batch.copy = true;
        refresh();
      }, "go"));
      root.append(box);
    }
    if (batch.last && accounts.some(a => a.id === batch.last.person.id && a.number === batch.last.person.number)) {
      const last = make("div", "", "batch-last");
      last.append(make("span", "上一筆已標記「" + batch.last.person.name + "」 · " + batch.last.row.code),
        button("復原上一筆", undoBatch, "quiet"));
      root.append(last);
    }
  }
  function rememberOpen(row) {
    opened.add(row.code);
    save(visitKey, opened);
  }
  function home() {
    root.replaceChildren();
    const plan = queue();
    const pendingRow = pending()[0];
    const alternative = !pendingRow && nextAccount(plan);
    const first = pendingRow || alternative?.row;
    if (!first) {
      root.append(make("div", pendingClaimMessage(), "settled"));
      return;
    }
    const strip = make("div", "", "priority");
    const summary = make("div", "", "summary");
    const status = plan.ready.length > 1 ? "全帳號待領 " + plan.ready.length + " 筆" :
      alternative ? alternative.other.name + " 待領" :
      account ? account.name + (opened.has(first.code) ? " 待確認" : " 待領") :
      opened.has(first.code) ? "已開啟，待確認" : "官方已核對";
    const shown = plan.ready.length > 1 ? plan.ready[0].row : first;
    summary.append(make("strong", shown.code), make("div", status + " · " + shown.note.slice(5), "date"));
    strip.append(summary, button(plan.ready.length > 1 ? "查看待領" : alternative ? "換帳號領" : "立即兌換", () => {
      if (plan.ready.length > 1) {
        if (!publicCode(shown)) return refresh();
        return setTriggerValue("redeem", true);
      }
      if (alternative) {
        accounts = readBook();
        const next = accounts.find(a => a.id === alternative.other.id);
        if (!next) return refresh();
        activate(next);
      }
      if (!eligible(first)) return refresh();
      setTriggerValue("redeem", true);
    }, "go"));
    root.append(strip);
  }
  function pendingClaimMessage() {
    return data.rows.some(r => saved.has(r.code) && !isExpired(r))
      ? "目前推薦的序號都已標記為已領" : "目前沒有已核對且仍在期限內的序號";
  }
  function manage(mode) {
    editor = mode;
    note.textContent = "";
    draw();
  }
  function transferAccounts() {
    // gift_ui assembles this module with the local QR library only for the full page.
    const marks = id => load(claimKey(id));
    function apply(rows, preview, redeemNow) {
      if (!durable) throw Error("這個瀏覽器無法保留帳號。請允許網站儲存資料後重試。");
      const latest = readBook();
      const plan = planGifts(rows, latest, marks);
      if (plan.some((item,i) => item.fresh !== preview[i].fresh || item.added !== preview[i].added ||
          item.person.name !== preview[i].person.name || (!item.fresh && item.person.id !== preview[i].person.id))) {
        throw Error("本機帳號已在其他分頁變更，請返回重新預覽。");
      }
      const selected = latest.find(a => a.id === account?.id);
      const result = writeGiftPlan(localStorage, plan, latest, bookKey, claimKey, selected?.id);
      accounts = result.items;
      activate(accounts.find(a => a.id === result.selected), false);
      if (redeemNow && queue().ready.length) return startBatch();
      note.textContent = "匯入完成。新增 " + plan.filter(item => item.fresh).length + " 組帳號，補上 " +
        plan.reduce((total,item) => total + item.added, 0) + " 筆已領紀錄。";
      refresh();
    }
    showGiftTransfer({root, make, button, qr:DadaQR, book:readBook, marks, apply, receiveFirst,
      pendingCount: plan => queue(plan).ready.length, close:() => manage(null), add:() => manage("new")});
    receiveFirst = false;
  }
  function accountForm() {
    const editing = editor === "edit";
    const target = editing ? account : null;
    const box = make("div", "", "account-editor");
    const head = make("div", "", "editor-head");
    head.append(make("strong", editing ? "編輯帳號" : "新增帳號"),
      button("取消", () => manage(null), "quiet"));
    const fields = make("div", "", "account-fields");
    function field(label, value, placeholder, length) {
      const group = make("label", label);
      const input = make("input");
      input.type = "text";
      input.autocomplete = "off";
      input.maxLength = length;
      input.placeholder = placeholder;
      input.value = value;
      input.setAttribute("aria-label", label);
      group.append(input);
      fields.append(group);
      return input;
    }
    const name = field("帳號暱稱", target?.name || "", "例如 主力、分身", 16);
    const number = field("遊戲編號", target?.number || "", "從遊戲個人資料貼上", 32);
    number.inputMode = "numeric";
    const hint = make("p", "暱稱、編號和領取紀錄只存在此瀏覽器。共用裝置請勿儲存。請勿填入密碼或驗證碼。", "reason");
    const error = make("p", "", "form-error");
    error.setAttribute("role", "alert");
    const actions = make("div", "", "editor-actions");
    const submit = button(editing ? "儲存變更" : "儲存並切換", () => {
      const alias = name.value.trim();
      const digits = number.value.normalize("NFKC").replace(/\s/g, "");
      const latest = readBook();
      if (!alias) { error.textContent = "請填寫方便辨識的暱稱。"; name.focus(); return; }
      if (!/^\d{1,24}$/.test(digits)) {
        error.textContent = "遊戲編號只填數字，請再核對一次。";
        number.focus(); return;
      }
      const duplicate = latest.find(a => a.id !== target?.id && a.number === digits);
      if (duplicate) { error.textContent = "這組編號已存在「" + duplicate.name + "」，請直接切換。"; return; }
      if (target && !latest.some(a => a.id === target.id && a.number === target.number && a.name === target.name)) {
        error.textContent = "這組帳號已在其他分頁變更，請取消後重新選擇。"; return;
      }
      const entry = {id: target?.id || crypto.randomUUID(), name: alias, number: digits};
      accounts = target ? latest.map(a => a.id === entry.id ? entry : a) : [...latest, entry];
      activate(entry);
      refresh();
    }, "go");
    actions.append(submit);
    box.append(head, fields, hint);
    if (editing) {
      box.append(make("p", "修正編號會保留此帳號的領取紀錄。要記錄另一組帳號，請使用「新增帳號」。", "reason"));
      actions.prepend(button("移除帳號", () => {
        const confirm = make("div", "", "delete-check");
        confirm.append(make("b", "移除「" + accountLabel(target) + "」？"),
          make("p", "這會清除此瀏覽器內這組帳號的領取紀錄，不影響遊戲帳號。"));
        const buttons = make("div", "", "editor-actions");
        buttons.append(button("保留帳號", () => manage("edit"), "quiet"),
          button("確認移除", () => {
            accounts = readBook().filter(a => a.id !== target.id);
            write(claimKey(target.id), null);
            write(openKey(target.id), null);
            activate(accounts[0]);
            refresh();
          }, "remove"));
        confirm.append(buttons);
        box.replaceChildren(confirm);
      }, "remove"));
    } else if (load(claimKey()).size) {
      box.append(make("p", "原先未指定帳號的領取紀錄保留在「訪客」。", "reason"));
    }
    box.append(error, actions);
    root.replaceChildren(box);
    name.focus();
  }
  function accountBar() {
    const bar = make("div", "", "account-bar");
    const label = make("div", "", "account-label");
    const badge = make("span", account ? Array.from(account.name)[0] : "訪", "account-badge");
    badge.setAttribute("aria-hidden", "true");
    label.append(badge);
    if (accounts.length) {
      const select = make("select");
      select.setAttribute("aria-label", "切換兌換帳號");
      for (const item of [...accounts, null]) {
        const option = make("option", accountLabel(item));
        option.value = item?.id || "";
        option.selected = option.value === (account?.id || "");
        select.append(option);
      }
      select.addEventListener("change", () => switchTo(select.value, root.dataset.selected));
      label.append(select);
    } else {
      const intro = make("div", "", "account-copy");
      intro.append(make("b", "我的帳號"), make("span", "分開記錄每組帳號的領取進度"));
      label.append(intro);
    }
    bar.append(label);
    const controls = make("div", "", "account-controls");
    if (accounts.length) {
      const tools = button("帳號管理", () => {
        const expanded = bar.dataset.expanded !== "yes";
        bar.dataset.expanded = expanded ? "yes" : "no";
        tools.setAttribute("aria-expanded", String(expanded));
      }, "account-tools");
      tools.setAttribute("aria-expanded", "false");
      bar.dataset.expanded = "no";
      bar.append(tools);
    }
    if (account) controls.append(button("編輯", () => manage("edit"), "quiet"));
    controls.append(button("手機接續", () => manage("mobile"), "mobile-link"));
    controls.append(button("新增帳號", () => manage("new"), "add-account"));
    bar.append(controls);
    return bar;
  }
  function accountProgress(row, expanded = false) {
    const area = make("details", "", "progress-area");
    area.open = expanded;
    const people = accounts.map(person => ({
      person, done: load(claimKey(person.id)).has(row.code)
    }));
    const count = people.filter(item => item.done).length;
    const title = make("summary", "", "progress-title");
    title.append(make("b", "各帳號進度"), make("span", count + " / " + accounts.length + " 已領"));
    const choices = make("div", "", "account-choices");
    for (const {person, done} of people) {
      const active = person.id === account?.id;
      const pick = button("", () => {
        if (active) return;
        switchTo(person.id, row.code);
      }, "account-pick" + (done ? " collected" : ""));
      pick.setAttribute("aria-pressed", String(active));
      const visited = active || load(openKey(person.id)).has(row.code);
      const status = done ? "已領" : visited ? "待確認" : "待領";
      pick.setAttribute("aria-label", accountLabel(person) + " " + status);
      pick.append(make("b", person.name), make("span", status));
      choices.append(pick);
    }
    area.append(title, choices);
    return area;
  }
  function playerShortcut(person) {
    const strip = make("div", "", "player-shortcut");
    const caption = make("div", "", "account-copy");
    const value = make("span", masked(person));
    caption.append(make("b", person.name), value);
    let reset;
    async function copyNumber() {
      clearTimeout(reset);
      value.textContent = masked(person);
      try {
        await navigator.clipboard.writeText(person.number);
        copy.textContent = "已複製";
        reset = setTimeout(() => { copy.textContent = "複製編號"; }, 2500);
      } catch {
        value.textContent = person.number;
        copy.textContent = "請長按編號複製";
        reset = setTimeout(() => { value.textContent = masked(person); copy.textContent = "複製編號"; }, 15000);
      }
    }
    const copy = button("複製編號", copyNumber, "copy-number");
    copy.setAttribute("aria-live", "polite");
    strip.append(caption, copy);
    return {strip, copyNumber};
  }
  function card(row, picker = null) {
    const expired = isExpired(row);
    const done = saved.has(row.code);
    const tile = make("article", "", row.verified && !expired && !done ? "featured" : "");
    const meta = make("div", "", "meta");
    const status = expired ? "已截止" : done ? "已標記" : row.ingame ? "遊戲內輸入" :
      row.verified ? row.limits || "已核對" : "尚未核對";
    meta.append(make("span", status, "tag"));
    if (row.verified && !expired && !done) meta.append(make("b", deadline(row), "countdown"));
    const sources = make("details", "", "evidence");
    sources.append(make("summary", "查看來源（" + row.evidence.length + "）"));
    for (const [name, url] of row.evidence) sources.append(link(url, name + " ↗", "source"));
    const title = make("div", "", "title");
    title.append(picker || make("strong", row.code));
    if (!expired && !done && bucket(row) !== "archive") {
      title.append(button("複製", async e => {
        const el = e.currentTarget;
        try {
          await navigator.clipboard.writeText(row.code);
          el.textContent = "已複製";
          setTimeout(() => { el.textContent = "複製"; }, 2000);
        } catch { el.textContent = "請長按序號複製"; }
      }, "copy"));
    }
    tile.append(meta, title, make("div", expired && row.end ? row.note.replace(/ (已)?截止$/, " 已截止") : row.note, "date"));
    if (row.reward && !expired) tile.append(make("p", row.reward, "rewards"));
    sources.append(make("div", expired ? "已過兌換期限" : row.decision, "reason"));
    tile.append(sources);
    const actions = make("div", "", "actions");
    if (row.ingame && !expired && !done) {
      tile.append(make("span", "請至遊戲內輸入"));
    }
    if (done || (row.ingame && bucket(row) === "verified")) {
      actions.append(button(done ? "取消已領" : "標記已領", () => toggle(row), "mark"));
      tile.append(actions);
    }
    return tile;
  }
  function redeem(rows, job = null, copyNow = false) {
    const selected = rows.find(row => row.code === root.dataset.selected) || rows[0];
    if (!selected || !eligible(selected)) return;
    root.dataset.selected = selected.code;
    const layout = make("div", "", job ? "redeem-layout in-batch" : "redeem-layout");
    let chooser;
    if (rows.length > 1) {
      chooser = make("div", "", "choose-code");
      const select = make("select");
      select.setAttribute("aria-label", "切換兌換碼");
      for (const row of rows) {
        const option = make("option", row === selected ? row.code : row.code + " · " + deadline(row));
        option.value = row.code;
        option.selected = row.code === selected.code;
        select.append(option);
      }
      select.addEventListener("change", () => {
        root.dataset.selected = select.value;
        refresh();
      });
      chooser.append(select);
    }
    const details = card(selected, chooser);
    if (!job && accounts.length > 1) details.append(accountProgress(selected));
    const panel = make("section", "", "official");
    const shortcut = account && playerShortcut(account);
    const jump = button(account ? "複製編號並前往表單" : "前往官方表單", () => {
      if (!eligible(selected)) return refresh();
      shortcut?.copyNumber();
      panel.scrollIntoView({block: "start", behavior: "instant"});
    }, "jump");
    const help = make("div", "", "form-help");
    help.append(make("b", job ? "本筆帳號 · " + accountLabel(account) : "序號已帶入官方表單"),
      make("p", job ? "把編號貼到官方表單，核對尾號並完成圖片驗證。提交成功才按已領，接著會複製下一筆編號。" :
        account ? "按「複製編號」貼到官方表單，核對編號並填寫圖片驗證碼，再按「提交」。" :
        "填入遊戲編號和圖片驗證碼，按「提交」。資料只送到官方商城。"));
    if (!job) details.append(jump);
    details.append(help);
    const head = make("div", "", "official-head");
    const direct = link(selected.url, "另開官方頁", "fallback");
    direct.addEventListener("click", e => {
      if (!eligible(selected)) { e.preventDefault(); refresh(); }
    });
    head.append(make("b", "官方兌換表單"), direct);
    const frame = make("iframe");
    frame.title = "噠噠特攻官方兌換表單";
    frame.referrerPolicy = "no-referrer";
    frame.setAttribute("sandbox", "allow-scripts allow-forms allow-same-origin");
    frame.src = selected.url;
    // The store has a minimum modal width even in narrow frames. Scale its
    // entire viewport so that the input fields and submit button stay usable.
    const viewport = make("div", "", "official-viewport");
    viewport.append(frame);
    const state = make("div", "", "visit-state");
    state.setAttribute("role", "status");
    state.append(make("b", selected.code), make("span", "待確認領取"));
    panel.append(head, state);
    if (shortcut) panel.append(shortcut.strip);
    panel.append(viewport);
    const complete = make("div", "", "confirm");
    if (job) {
      complete.append(make("span", "請確認「" + account.name + "」" + masked(account) + " 已兌換成功", "reason"),
        button("先略過", () => advance(job, false), "quiet"),
        button("確認已領，繼續", () => advance(job, true), "mark"));
    } else {
      const action = button("標記已領", () => {
        if (!eligible(selected)) return refresh();
        toggle(selected);
        // Keep the new code and the acknowledgement visible after the form changes.
        note.scrollIntoView({block: "nearest", behavior: "instant"});
      }, "mark");
      complete.append(make("span", account ? "官方顯示成功後，記在「" + account.name + "」" :
        rows.length > 1 ? "確認成功後標記，再換下一組" : "官方顯示成功後再標記", "reason"), action);
    }
    layout.append(details, panel, complete);
    root.append(layout);
    function fitForm() {
      const width = viewport.clientWidth;
      if (!width) return;
      const scale = Math.min(1, width / 404);
      viewport.style.height = Math.ceil(556 * scale) + "px";
      frame.style.width = Math.max(404, width) + "px";
      frame.style.transform = "scale(" + scale + ")";
    }
    fitForm();
    resizeForm = new ResizeObserver(fitForm);
    resizeForm.observe(viewport);
    // A closed store dialog can be reopened without leaving the guide.
    const reopen = button("重開表單", () => {
      if (!eligible(selected)) return refresh();
      frame.src = selected.url;
    }, "fallback");
    head.insertBefore(reopen, direct);
    rememberOpen(selected);
    if (job && copyNow) {
      shortcut.copyNumber();
      panel.scrollIntoView({block: "start", behavior: "instant"});
    } else if (job) {
      const hint = make("p", "表單已更新，請重新複製並核對本筆編號。", "batch-reminder");
      hint.setAttribute("role", "status");
      panel.insertBefore(hint, shortcut.strip);
    }
  }
  function finished(row) {
    const next = nextAccount();
    const box = make("div", "", "finished");
    const heading = make("div", "", "finish-head");
    heading.append(make("b", next ? accountLabel(account) + " 已標記所有推薦序號" :
      "所有已儲存帳號都已標記領取。"));
    if (next) heading.append(button("切換到「" + next.other.name + "」",
      () => switchTo(next.other.id, next.row.code), "go"));
    const relevant = next?.row || row;
    box.append(heading, make("strong", relevant.code), accountProgress(relevant, true));
    return box;
  }
  function draw() {
    resizeForm?.disconnect();
    if (data.brief) return home();
    if (editor === "mobile") return transferAccounts();
    if (editor) return accountForm();
    if (batch) return drawBatch();
    root.dataset.view = current;
    const tabs = make("div", "", "tabs");
    for (const [id, label] of Object.entries(labels)) {
      const count = new Set(data.rows.filter(r => bucket(r) === id).map(row => row.code)).size;
      const tab = button(label + " " + count, () => {
        if (current === id) return;
        current = id;
        query = "";
        limit = 6;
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
    const list = data.rows.filter(row => bucket(row) === current && !eligible(row));

    const grid = make("div", "", "list");
    root.replaceChildren(accountBar(), tabs, note);
    if (current === "verified") root.append(batchEntry());
    if (!durable) root.append(make("p", "此瀏覽器限制儲存，重新整理後可能遺失帳號與領取紀錄。", "hint"));
    const active = current === "verified" ? pending() : [];
    const marked = current === "verified" && accounts.length &&
      (data.rows.find(row => row.code === root.dataset.selected && publicCode(row) && saved.has(row.code))
        || data.rows.find(row => publicCode(row) && saved.has(row.code)));
    if (active.length) redeem(active);
    if (!list.length && !active.length && marked) root.append(finished(marked));
    else if (!list.length && !active.length) root.append(make("p", messages[current], "hint"));
    else if (current === "archive") root.append(make("p", "含已截止及公布超過 30 天、期限不明的序號。已截止的碼不提供兌換。", "hint"));
    else if (current === "check") root.append(make("p", "社群整理或轉載，仍待核對。期限與剩餘名額以官方回覆為準。", "hint"));
    if (!list.length) return;
    const more = button("顯示更多", () => { limit += 6; updateGrid(); }, "more");
    function updateGrid() {
      const matches = list.filter(row => row.code.toLowerCase().includes(query.toLowerCase().trim()));
      grid.replaceChildren(...matches.slice(0, limit).map(row => card(row)));
      if (!matches.length && list.length) grid.append(make("p", "這個分類找不到相符的序號。", "hint"));
      more.hidden = matches.length <= limit;
      more.textContent = "再看 " + Math.min(6, Math.max(0, matches.length - limit)) + " 筆";
    }
    if (list.length > 6 || (list.length && current === "archive")) {
      const filter = make("input", "", "filter");
      filter.type = "search";
      filter.placeholder = "搜尋這個分類的序號";
      filter.setAttribute("aria-label", filter.placeholder);
      filter.autocomplete = "off";
      filter.value = query;
      filter.addEventListener("input", () => { query = filter.value; limit = 6; updateGrid(); });
      root.append(filter);
    } else query = "";
    root.append(grid, more);
    updateGrid();
  }
  let timer, nextCheck = Infinity, expiry = Infinity;
  function tick() {
    // A calendar-day label change must not erase a partially completed form.
    if (now() >= expiry && !editor) return refresh();
    const selected = pending().find(row => row.code === root.dataset.selected);
    const badge = root.querySelector(".countdown");
    if (selected && badge) badge.textContent = deadline(selected);
    schedule();
  }
  function schedule() {
    clearTimeout(timer);
    expiry = Math.min(...data.rows.filter(r => r.end && !isExpired(r)).map(r => r.end));
    const midnight = (calendarDay(now()) + 1) * day - taipei;
    nextCheck = Number.isFinite(expiry) ? Math.min(expiry, midnight) : Infinity;
    if (Number.isFinite(nextCheck)) timer = setTimeout(tick, Math.max(1, nextCheck - now() + 10));
  }
  function refresh() {
    draw();
    schedule();
  }
  function sync(event) {
    const bookChanged = event.key === bookKey || event.key === null;
    const marksChanged = event.key?.startsWith(claimKey() + ".");
    if (!bookChanged && !marksChanged && event.key !== key && event.key !== visitKey) return;
    if (event.key === visitKey && !data.brief) return;
    if (bookChanged) {
      accounts = readBook();
      const updated = accounts.find(item => item.id === account?.id);
      if (updated?.number !== account?.number || updated?.name !== account?.name || event.key === null) {
        batch = null;
        activate(updated, false);
        note.textContent = "其他分頁已變更帳號，請再次核對目前的編號。";
        return refresh();
      }
    }
    saved = load(key);
    opened = load(visitKey);
    if (editor) return;
    // Keep the current official form and any partially typed fields intact.
    if (!data.brief && event.key !== key && root.querySelector(".official")) {
      if (batch) {
        root.querySelector(".batch-head")?.replaceWith(batchHead(queue()));
        return;
      }
      root.querySelector(".batch-entry")?.replaceWith(batchEntry());
      root.querySelector(".account-bar")?.replaceWith(accountBar());
      const row = pending().find(r => r.code === root.dataset.selected);
      const area = root.querySelector(".progress-area");
      if (accounts.length < 2) area?.remove();
      else if (row && area) area.replaceWith(accountProgress(row, area.open));
      else if (row) root.querySelector(".form-help")?.before(accountProgress(row));
      return;
    }
    refresh();
  }
  function resume() {
    if (!document.hidden && now() >= nextCheck) tick();
  }
  refresh();
  window.addEventListener("storage", sync);
  document.addEventListener("visibilitychange", resume);
  return () => {
    resizeForm?.disconnect();
    window.removeEventListener("storage", sync);
    document.removeEventListener("visibilitychange", resume);
    clearTimeout(timer);
  };
}

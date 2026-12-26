// Transfers are user-initiated snapshots. Only the public address is a URL.
export const giftAddress = "https://dada-survivor-guide.streamlit.app/?guide=gift-codes";
const prefix = "DADAGIFT1.";
const byteLimit = 262144;
const utf8 = new TextEncoder();
const invalid = "這份資料無法匯入，請重新傳出。";
const wrongPin = "無法解鎖，請核對 12 位解鎖碼和移轉資料是否來自同一次傳出。";
const supportedCode = /^[一-鿿a-zA-Z0-9 ！!，、。_-]{2,48}$/u;

function checkRows(rows) {
  if (!Array.isArray(rows) || !rows.length || rows.length > 500) throw Error(invalid);
  const seen = new Set();
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== 3) throw Error(invalid);
    const [name, number, claims] = row;
    if (typeof name !== "string" || !name.trim() || name.length > 16 ||
        /[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(name) ||
        typeof number !== "string" || !/^\d{1,24}$/.test(number) || seen.has(number) ||
        !Array.isArray(claims) || claims.some(code => typeof code !== "string" || !supportedCode.test(code))) {
      throw Error(invalid);
    }
    seen.add(number);
  }
  return rows;
}

async function transferKey(pin, salt) {
  if (!crypto.subtle) throw Error("請用新版瀏覽器開啟攻略站的安全連線。");
  if (!/^\d{12}$/.test(pin)) throw Error("請輸入完整的 12 位解鎖碼。");
  const base = await crypto.subtle.importKey("raw", utf8.encode(pin), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({name: "PBKDF2", salt, iterations: 600000, hash: "SHA-256"},
    base, {name: "AES-GCM", length: 256}, false, ["encrypt", "decrypt"]);
}

export async function sealGifts(rows) {
  const clear = utf8.encode(JSON.stringify(checkRows(rows)));
  const pin = Array.from(crypto.getRandomValues(new Uint32Array(3)),
    n => String(n % 10000).padStart(4, "0")).join("");
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await transferKey(pin, salt);
  const ciphertext = await crypto.subtle.encrypt({name:"AES-GCM", iv}, key, clear);
  const bytes = new Uint8Array(28 + ciphertext.byteLength);
  bytes.set(salt);
  bytes.set(iv, 16);
  bytes.set(new Uint8Array(ciphertext), 28);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192) {
    binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
  }
  const text = prefix + btoa(binary);
  if (text.length > byteLimit) throw Error("紀錄超過移轉容量，請先保留原裝置資料。");
  return {pin, text};
}

export async function openGifts(text, pin) {
  if (typeof text !== "string" || !text.startsWith(prefix) || text.length > byteLimit ||
      text.length < prefix.length + 60) throw Error(invalid);
  let bytes;
  try { bytes = Uint8Array.from(atob(text.slice(prefix.length)), c => c.charCodeAt(0)); }
  catch { throw Error(invalid); }
  const key = await transferKey(pin, bytes.slice(0, 16));
  let rows;
  try {
    const clear = await crypto.subtle.decrypt({name:"AES-GCM", iv:bytes.slice(16, 28)}, key, bytes.slice(28));
    rows = JSON.parse(new TextDecoder().decode(clear));
  } catch { throw Error(wrongPin); }
  return checkRows(rows);
}

// Preserve the receiving device's names, unique profile IDs and unrelated marks.
export function planGifts(rows, accounts, loadMarks) {
  const byNumber = new Map(accounts.map(person => [person.number, person]));
  return checkRows(rows).map(([name, number, marks]) => {
    const existing = byNumber.get(number);
    const person = existing || {id:crypto.randomUUID(), name:name.trim(), number};
    const current = existing ? loadMarks(existing.id) : new Set();
    const merged = new Set([...current, ...marks]);
    return {person, fresh:!existing, marks:[...merged], added:merged.size - current.size};
  });
}

// Quota failures should not silently leave a partial account book.
export function writeGiftPlan(storage, plan, accounts, bookKey, claimKey, last) {
  const created = plan.filter(item => item.fresh).map(item => item.person);
  const items = [...accounts, ...created];
  const changes = plan.filter(item => item.added).map(item => [claimKey(item.person.id), item.marks]);
  const selected = last || plan[0].person.id;
  changes.push([bookKey, {items, last:selected}]);
  const previous = [];
  try {
    for (const [key, value] of changes) {
      const old = storage.getItem(key);
      storage.setItem(key, JSON.stringify(value));
      previous.push([key, old]);
    }
  } catch {
    for (const [key, old] of previous.reverse()) {
      try {
        if (old === null) storage.removeItem(key);
        else storage.setItem(key, old);
      } catch { /* storage may have been disabled */ }
    }
    throw Error("儲存失敗，請檢查瀏覽器儲存空間與權限，並保留原裝置的紀錄。");
  }
  return {items, selected};
}

async function readGiftImage(file, qr) {
  if (file.size > 20971520 || !/^image\/(png|jpeg|gif|webp|heic|heif|avif)$/i.test(file.type)) {
    throw Error("圖片過大或格式不支援，請改用移轉碼截圖。");
  }
  let bitmap, result;
  try {
    bitmap = await createImageBitmap(file);
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    const ctx = canvas.getContext("2d");
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    result = qr.decode(ctx.getImageData(0, 0, canvas.width, canvas.height));
  } catch {
    throw Error("讀不到移轉碼。請靠近畫面拍清楚四角，或改用加密檔。");
  } finally { bitmap?.close(); }
  if (!result.startsWith(prefix)) throw Error("請選擇「傳出紀錄」產生的移轉碼，開站條碼不含帳號。");
  return result;
}

// A shortcut only selects a screen. Neither transfer material nor device IDs are in the link.
export const receiveAddress = giftAddress + "&handoff=receive";

export function showGiftTransfer({root, make, button, qr, book, marks, apply, close, add, receiveFirst, pendingCount}) {
  const box = make("div", "", "handoff");
  const head = make("div", "", "editor-head");
  head.append(make("strong", receiveFirst ? "接收帳號與已領紀錄" : "手機接續"),
    button(receiveFirst ? "只看兌換碼" : "返回兌換", close, "quiet"));
  const tabs = make("div", "", "handoff-tabs");
  const body = make("div", "", "handoff-body");
  box.append(head);
  if (!receiveFirst) box.append(tabs);
  box.append(body, make("p", "資料保存在各自的瀏覽器。之後有新紀錄時，可再移轉合併。", "reason"));
  root.replaceChildren(box);
  const compact = root.clientWidth > 0 && root.clientWidth < 540;
  // Reuse the same encrypted snapshot while switching tabs, but never persist it.
  let outgoing, snapshot, incoming = "";
  const choices = [["open", "手機開站"], ["send", "傳出紀錄"], ["get", "接收紀錄"]];

  function image(payload, alt) {
    const img = make("img", "", "handoff-qr");
    img.alt = alt;
    img.src = qr.encode(payload, "data-url", {border:4, scale:5, ecc:"medium"});
    return img;
  }
  function screen(mode) {
    tabs.replaceChildren();
    for (const [key, name] of choices) {
      const pick = button(name, () => { if (mode !== key) return screen(key); });
      pick.setAttribute("aria-pressed", String(mode === key));
      tabs.append(pick);
    }
    const view = make("div", "", "handoff-view");
    body.replaceChildren(view);
    if (mode === "get") receive(view);
    else if (mode === "send") return send(view);
    else {
      const count = book().length;
      const help = make("div", "", "handoff-steps");
      if (count) {
        help.append(make("span", "第 1 步，共 2 步", "handoff-kicker"),
          make("b", "先用手機相機掃碼開站"),
          make("p", "手機會直接開啟接收畫面。等手機準備好，再用下方按鈕傳出 " + count + " 組帳號和已領紀錄。"),
          button("手機已開啟，顯示移轉碼", () => screen("send"), "go"),
          make("p", "這張開站條碼只含網址。", "reason"));
      } else {
        help.append(make("b", "用手機相機掃碼開啟兌換中心"),
          make("p", "這張條碼只含網址。這台裝置還沒有儲存帳號，可先新增或從別台裝置接收。"),
          button("新增帳號", add, "go"),
          button("從別台裝置接收", () => screen("get"), "mark"));
      }
      view.append(image(count ? receiveAddress : giftAddress, "手機開啟兌換中心的網址條碼"), help);
    }
  }
  async function send(view) {
    const rows = book().map(person => [person.name, person.number, [...marks(person.id)]]);
    if (!rows.length) {
      const empty = make("div", "", "handoff-steps");
      empty.append(make("b", "本機還沒有已儲存的帳號"),
        button("新增帳號", add, "go"), button("從別台裝置接收", () => screen("get"), "mark"));
      view.append(empty);
      return;
    }
    view.append(make("p", "正在本機加密…"));
    const current = JSON.stringify(rows);
    let bundle;
    try {
      if (snapshot !== current || !outgoing) {
        snapshot = current;
        outgoing = sealGifts(rows);
      }
      bundle = await outgoing;
    } catch (e) {
      outgoing = null;
      view.replaceChildren(make("p", e.message === invalid ? invalid : "無法加密，請使用新版瀏覽器並檢查紀錄容量。", "form-error"));
      return;
    }
    if (view.parentNode !== body) return;
    const picture = make("div", "", "handoff-picture");
    const help = make("div", "", "handoff-steps");
    const canScan = bundle.text.length <= 1250;
    const showCode = () => {
      if (canScan) picture.replaceChildren(image(bundle.text, "加密的帳號移轉碼"));
      else picture.replaceChildren(make("b", "資料較多，請改用加密檔移轉。"));
    };
    showCode();
    let revealed = false;
    const reveal = button("顯示解鎖碼", () => {
      revealed = !revealed;
      if (revealed) {
        picture.replaceChildren(make("b", "在手機輸入這 12 位數字"),
          make("strong", bundle.pin.match(/.{4}/g).join(" "), "unlock"),
          make("p", "請勿與移轉碼或加密檔一起分享。", "reason"));
      } else showCode();
      reveal.textContent = revealed ? (canScan ? "再看移轉碼" : "隱藏解鎖碼") : "顯示解鎖碼";
    }, "go");
    const download = make("a", "下載加密檔", "mark");
    download.download = "噠噠特攻帳號移轉.txt";
    download.href = "data:text/plain;charset=utf-8," + encodeURIComponent(bundle.text);
    help.append(make("span", "第 2 步，共 2 步", "handoff-kicker"),
      make("b", "傳出 " + rows.length + " 組帳號與已領紀錄"),
      make("p", canScan ? "在手機的接收畫面按「拍下移轉碼」。讀取成功後，再按下方按鈕查看解鎖碼。" :
        "將加密檔傳給自己的另一台裝置，在「接收紀錄」選取檔案，再查看解鎖碼。"),
      reveal, download, make("p", "返回兌換或重新整理後，這組解鎖碼就會消失。", "reason"));
    view.replaceChildren(picture, help);
  }

  function receiver(view, step) {
    const form = make("div", "", "handoff-steps receive");
    const rail = make("ol", "", "handoff-progress");
    ["選資料", "解鎖", "確認"].forEach((name, index) => {
      const item = make("li", "", index < step ? "passed" : "");
      if (index === step) item.setAttribute("aria-current", "step");
      item.append(make("span", index < step ? "✓" : String(index + 1)), make("b", name));
      rail.append(item);
    });
    form.append(rail);
    view.replaceChildren(form);
    return form;
  }
  function receive(view) {
    if (incoming) return unlock(view);
    const form = receiver(view, 0);
    const message = make("p", "", "form-error");
    message.setAttribute("role", "alert");
    const status = make("p", "照片與檔案只在本機讀取。", "reason");
    status.setAttribute("role", "status");
    const files = make("div", "", "handoff-files");
    let request = 0;
    function picker(label, photo, camera = false) {
      const input = make("input");
      input.type = "file";
      input.accept = photo ? "image/*" : ".txt,text/plain";
      if (camera) input.setAttribute("capture", "environment");
      input.hidden = true;
      input.addEventListener("change", async () => {
        const file = input.files?.[0];
        if (!file) return;
        const ticket = ++request;
        input.value = "";
        message.textContent = "";
        status.textContent = "在本機讀取中…";
        try {
          if (!photo && file.size > byteLimit) throw Error(invalid);
          const result = photo ? await readGiftImage(file, qr) : (await file.text()).trim();
          if (ticket !== request || view.parentNode !== body || form.parentNode !== view) return;
          if (!result.startsWith(prefix)) throw Error(invalid);
          incoming = result;
          unlock(view);
        } catch (e) {
          if (ticket !== request) return;
          status.textContent = "";
          message.textContent = photo ? e.message : "請選擇原裝置下載的加密檔。";
        }
      });
      files.append(button(label, () => input.click(), camera ? "go camera" : "mark"), input);
    }
    if (compact) picker("拍下移轉碼", true, true);
    picker(compact ? "從相簿選取" : "選擇移轉碼圖片", true);
    picker("選擇加密檔", false);
    form.append(make("b", "先在原裝置顯示移轉碼"),
      make("p", compact ? "在原裝置點「傳出紀錄」。拍照時讓整張移轉碼入鏡，四角都要清楚。" :
        "在原裝置點「傳出紀錄」，再選取移轉碼圖片或下載的加密檔。"),
      files, status, message);
  }

  function unlock(view) {
    const form = receiver(view, 1);
    const message = make("p", "", "form-error");
    message.setAttribute("role", "alert");
    const pin = make("input");
    pin.type = "password";
    pin.inputMode = "numeric";
    pin.autocomplete = "off";
    pin.maxLength = 18;
    pin.placeholder = "12 位數字";
    pin.setAttribute("aria-label", "移轉解鎖碼");
    const progress = make("span", "0 / 12", "reason");
    const digits = () => pin.value.normalize("NFKC").replace(/[\s-]/g, "");
    const reveal = button("顯示", () => {
      pin.type = pin.type === "password" ? "text" : "password";
      reveal.textContent = pin.type === "password" ? "顯示" : "隱藏";
    }, "quiet");
    const field = make("div", "", "handoff-pin");
    field.append(pin, reveal);
    const meta = make("div", "", "handoff-meta");
    meta.append(make("b", "輸入解鎖碼"), progress);
    const reset = button("重新選擇移轉資料", () => { incoming = ""; receive(view); }, "quiet");
    let verifying = false;
    async function verify() {
      if (verifying) return;
      const value = digits();
      if (!/^\d{12}$/.test(value)) { message.textContent = "請輸入完整的 12 位數字。"; return; }
      verifying = true;
      pin.readOnly = true;
      progress.textContent = "解鎖中…";
      try {
        const rows = await openGifts(incoming, value);
        if (view.parentNode !== body || form.parentNode !== view) return;
        pin.value = "";
        preview(view, rows);
      } catch {
        pin.readOnly = false;
        verifying = false;
        progress.textContent = "12 / 12";
        message.textContent = "解鎖失敗。請核對原裝置的 12 位數字，或重新選擇資料。";
        pin.select();
      }
    }
    pin.addEventListener("input", () => {
      const value = digits();
      message.textContent = /^\d{0,12}$/.test(value) ? "" : "解鎖碼只需 12 位數字。";
      progress.textContent = value.length + " / 12";
      if (/^\d{12}$/.test(value)) return verify();
    });
    pin.addEventListener("keydown", e => {
      if (e.key === "Enter") { e.preventDefault(); verify(); }
    });
    form.append(meta, make("p", "在原裝置按「顯示解鎖碼」。輸入或貼上 12 位數字後會自動預覽，確認前不會匯入。"),
      field, message, reset);
    pin.focus();
  }

  function preview(view, rows) {
    const plan = planGifts(rows, book(), marks);
    const fresh = plan.filter(item => item.fresh).length;
    const count = plan.reduce((total,item) => total + item.added, 0);
    const remaining = pendingCount(plan);
    const summary = receiver(view, 2);
    const changed = fresh || count;
    summary.append(make("b", changed ? "新增 " + fresh + " 組帳號 · 補上 " + count + " 筆已領紀錄" :
      "紀錄已相同，無須重複匯入"),
      make("p", "請核對帳號尾號。同一編號會保留本機暱稱和原有紀錄。"));
    const list = make("div", "", "handoff-review");
    for (const item of plan) {
      const row = make("div");
      row.append(make("b", item.person.name + " · 尾號 " + item.person.number.slice(-4)),
        make("span", (item.fresh ? "新增" : "已存在") + (item.added ? " · 補 " + item.added + " 筆" : ""), "reason"));
      list.append(row);
    }
    const error = make("p", "", "form-error");
    error.setAttribute("role", "alert");
    function finish(start) {
      try { apply(rows, plan, start); }
      catch (e) { error.textContent = e.message; }
    }
    summary.append(list, error);
    if (remaining) {
      summary.append(make("p", "全帳號有 " + remaining + " 筆待領。開始後會複製第一筆遊戲編號，官方驗證仍需自行完成。", "reason"),
        button(changed ? "匯入並開始兌換" : "直接開始兌換", () => finish(true), "go"));
    }
    if (changed) summary.append(button(remaining ? "只匯入紀錄" : "確認匯入", () => finish(false), remaining ? "mark" : "go"));
    summary.append(button(changed ? "取消並返回" : "返回兌換清單", close, "quiet"));
  }
  screen(receiveFirst || compact ? "get" : "open");
}

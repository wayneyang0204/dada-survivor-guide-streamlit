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

export function showGiftTransfer({root, make, button, qr, book, marks, apply, close}) {
  const box = make("div", "", "handoff");
  const head = make("div", "", "editor-head");
  head.append(make("strong", "手機接續"), button("返回兌換", close, "quiet"));
  const tabs = make("div", "", "handoff-tabs");
  const body = make("div", "", "handoff-body");
  const foot = make("p", "只在你確認匯入時合併。日後若有新進度，請再移轉一次。", "reason");
  box.append(head, tabs, body, foot);
  root.replaceChildren(box);

  function image(payload, alt) {
    const img = make("img", "", "handoff-qr");
    img.alt = alt;
    img.src = qr.encode(payload, "data-url", {border:4, scale:5, ecc:"medium"});
    return img;
  }
  const choices = [["open", "手機開站"], ["send", "傳出紀錄"], ["get", "接收紀錄"]];
  function screen(mode) {
    tabs.replaceChildren();
    for (const [key, name] of choices) {
      const pick = button(name, () => { if (mode !== key) screen(key); });
      pick.setAttribute("aria-pressed", String(mode === key));
      tabs.append(pick);
    }
    const view = make("div", "", "handoff-view");
    body.replaceChildren(view);
    if (mode === "get") receive(view);
    else if (mode === "send") send(view);
    else {
      const help = make("div", "", "handoff-steps");
      help.append(make("b", "用手機相機掃碼，直接開啟兌換中心"),
        make("p", "開站條碼只含網址，沒有帳號資料。需要帶走帳號與已領紀錄時，請照下面兩步操作。"),
        make("p", "① 在原裝置點「傳出紀錄」。"),
        make("p", "② 在手機點「手機接續」→「接收紀錄」。"),
        button("傳出紀錄", () => screen("send"), "go"));
      view.append(image(giftAddress, "手機開啟兌換中心的網址條碼"), help);
    }
  }
  async function send(view) {
    const rows = book().map(person => [person.name, person.number, [...marks(person.id)]]);
    if (!rows.length) {
      view.append(make("p", "本機還沒有已儲存帳號。要從別台裝置帶入帳號，請按「接收紀錄」。"));
      return;
    }
    view.append(make("p", "正在本機加密…"));
    let bundle;
    try { bundle = await sealGifts(rows); }
    catch (e) {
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
        picture.replaceChildren(make("b", "在接收裝置輸入這 12 位數字"),
          make("strong", bundle.pin.match(/.{4}/g).join(" "), "unlock"),
          make("p", "請勿與移轉碼或加密檔一起分享。", "reason"));
      } else showCode();
      reveal.textContent = revealed ? (canScan ? "再看移轉碼" : "隱藏解鎖碼") : "顯示解鎖碼";
    }, "go");
    const download = make("a", "下載加密檔", "mark");
    download.download = "噠噠特攻帳號移轉.txt";
    download.href = "data:text/plain;charset=utf-8," + encodeURIComponent(bundle.text);
    help.append(make("b", "傳出 " + rows.length + " 組帳號與已領紀錄"),
      make("p", canScan ? "在另一台裝置按「接收紀錄」，選擇拍照或上傳移轉碼圖片。也可以傳送加密檔。" :
        "下載加密檔後，傳給自己的另一台裝置，再按「接收紀錄」選取檔案。"),
      make("p", "接著按下方按鈕查看解鎖碼。離開此頁後無法再查看這一組。"),
      reveal, download);
    view.replaceChildren(picture, help);
  }
  function receive(view) {
    const form = make("div", "", "handoff-steps receive");
    const message = make("p", "", "form-error");
    message.setAttribute("role", "alert");
    const status = make("p", "尚未選擇移轉資料", "reason");
    status.setAttribute("role", "status");
    const pin = make("input");
    pin.type = "password";
    pin.inputMode = "numeric";
    pin.autocomplete = "off";
    pin.maxLength = 16;
    pin.placeholder = "輸入原裝置顯示的 12 位解鎖碼";
    pin.setAttribute("aria-label", "移轉解鎖碼");
    let text = "", version = 0;
    const files = make("div", "", "handoff-files");
    function picker(label, photo) {
      const input = make("input");
      input.type = "file";
      input.accept = photo ? "image/*" : ".txt,text/plain";
      input.hidden = true;
      input.addEventListener("change", async () => {
        const file = input.files?.[0];
        if (!file) return;
        const request = ++version;
        input.value = "";
        text = "";
        pin.value = "";
        message.textContent = "";
        status.textContent = "在本機讀取中…";
        try {
          if (!photo && file.size > byteLimit) throw Error(invalid);
          const result = photo ? await readGiftImage(file, qr) : (await file.text()).trim();
          if (request !== version) return;
          if (!result.startsWith(prefix)) throw Error(invalid);
          text = result;
          status.textContent = photo ? "已讀取移轉碼，請輸入解鎖碼。" : "已讀取加密檔，請輸入解鎖碼。";
        } catch (e) {
          if (request !== version) return;
          status.textContent = "未讀取移轉資料";
          message.textContent = photo ? e.message : "請選擇本攻略站下載的加密檔。";
        }
      });
      files.append(button(label, () => input.click(), "mark"), input);
    }
    picker("拍照或選圖片", true);
    picker("選擇加密檔", false);
    const unlock = button("解鎖並預覽", async () => {
      if (!text) { message.textContent = "請先選擇移轉碼照片或加密檔。"; return; }
      const request = version;
      const value = pin.value.normalize("NFKC").replace(/\s/g, "");
      if (!/^\d{12}$/.test(value)) { message.textContent = "請輸入 12 位數字。"; return; }
      unlock.disabled = true;
      message.textContent = "正在本機解鎖…";
      try {
        const rows = await openGifts(text, value);
        if (version !== request || view.parentNode !== body) return;
        text = "";
        pin.value = "";
        preview(view, rows);
      } catch {
        if (version === request) message.textContent = wrongPin;
      } finally { unlock.disabled = false; }
    }, "go");
    form.append(make("b", "從原裝置接收帳號與已領紀錄"),
      make("p", "請先在原裝置按「傳出紀錄」，再拍下移轉碼或選擇加密檔。照片與檔案只在本機讀取。"),
      files, status, pin, message, unlock);
    view.append(form);
  }
  function preview(view, rows) {
    const plan = planGifts(rows, book(), marks);
    const fresh = plan.filter(item => item.fresh).length;
    const count = plan.reduce((total,item) => total + item.added, 0);
    const summary = make("div", "", "handoff-steps receive");
    summary.append(make("b", "新增 " + fresh + " 組帳號 · 補上 " + count + " 筆已領紀錄"),
      make("p", "編號相同會保留本機暱稱和原有紀錄。請先核對尾號，再確認匯入。"));
    const list = make("div", "", "handoff-review");
    for (const item of plan) {
      const row = make("div");
      row.append(make("b", item.person.name + " · 尾號 " + item.person.number.slice(-4)),
        make("span", (item.fresh ? "新增" : "已存在") + " · 補 " + item.added + " 筆", "reason"));
      list.append(row);
    }
    const error = make("p", "", "form-error");
    error.setAttribute("role", "alert");
    summary.append(list, error);
    if (fresh || count) {
      summary.append(button("確認匯入", () => {
        try { apply(rows, plan); }
        catch (e) { error.textContent = e.message; }
      }, "go"));
    } else summary.append(make("p", "這些紀錄本機都有了，不需要再次匯入。"));
    summary.append(button("取消並返回", close, "quiet"));
    view.replaceChildren(summary);
  }
  screen(root.clientWidth > 0 && root.clientWidth < 540 ? "get" : "open");
}

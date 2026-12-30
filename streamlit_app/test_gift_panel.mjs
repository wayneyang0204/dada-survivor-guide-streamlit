// Offline component tests. Frames are inert objects. No external form is loaded.
import assert from "node:assert/strict";
import test from "node:test";
import render from "./gift_panel.js";
import { DadaQR } from "./vendor/qr.mjs";
import { showGiftTransfer, sealGifts, planGifts, writeGiftPlan } from "./gift_transfer.mjs";

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.dataset = {};
    this.style = {};
    this.clientWidth = 300;
  }
  setAttribute(key, val) { this[key] = val; }
  focus() {}
  select() {}
  scrollIntoView() { this.scrolled = true; }
  addEventListener(key, fn) { this[key] = fn; }
  append(...nodes) { for (const n of nodes) n.parentNode = this; this.children.push(...nodes); }
  prepend(...nodes) { this.children.unshift(...nodes); }
  insertBefore(child, before) { this.children.splice(this.children.indexOf(before), 0, child); }
  replaceChildren(...nodes) {
    for (const n of this.children) n.parentNode = null;
    this.children = [];
    this.append(...nodes);
  }
  replaceWith(node) { Object.assign(this, node); }
  all() { return [this, ...this.children.flatMap(node => node.all())]; }
  querySelector(selector) {
    return this.all().find(node => selector === '[aria-pressed="true"]' ? node["aria-pressed"] === "true" : "." + node.className === selector);
  }
  find(tag, text) { return this.all().find(node => node.tag === tag && (!text || node.textContent === text)); }
}

function mockBrowser() {
  const noop = () => {};
  globalThis.document = { createElement: tag => new Element(tag), addEventListener: noop, removeEventListener: noop };
  globalThis.window = { addEventListener: noop, removeEventListener: noop };
  globalThis.ResizeObserver = class { observe() {} disconnect() {} };
}

function queueFixture(t) {
  mockBrowser();
  const start = Date.parse("2026-12-20T12:00:00+08:00");
  t.mock.timers.enable({apis: ["setTimeout", "Date"], now: start});
  const copied = [], memory = new Map(), session = new Map();
  Object.defineProperty(navigator, "clipboard", {
    value: {writeText: async value => copied.push(value)}, configurable: true
  });
  t.after(() => {delete navigator.clipboard;});
  const store = map => ({
    getItem: k => map.get(k) ?? null, setItem: (k, v) => map.set(k, v), removeItem: k => map.delete(k)
  });
  globalThis.localStorage = store(memory);
  globalThis.sessionStorage = store(session);
  const book = "dada.gift-accounts.v1";
  const a = {id: crypto.randomUUID(), name: "甲", number: "000001111"};
  const b = {id: crypto.randomUUID(), name: "乙", number: "000002222"};
  const marks = person => "dada.public-gifts.v1." + person.id;
  const claims = person => JSON.parse(memory.get(marks(person)) || "[]");
  memory.set(book, JSON.stringify({items:[a,b], last:b.id}));
  const row = (code, duration = 90000) => ({code, end: start + duration, verified:true, group:"verified",
    note:"", evidence:[], url:"https://store.habby.com/game/3?page=giftcode&giftcode=" + code});
  const soon = row("Soon", 20000), later = row("Later");
  const rows = [later, row("Expired", -1), {...row("Community"), verified:false, group:"check"},
    {...row("GameOnly"), ingame:true}, {...row("WrongHost"), url:"https://example.invalid/"}, soon, soon];
  const root = new Element("section");
  const click = s => root.find("button", s).onclick();
  const mount = (brief = false, handoff = "") => {
    const close = render({parentElement: {querySelector: () => root}, data: {now: Date.now(), rows, brief, handoff},
      setTriggerValue: () => assert.fail("本機清單不得回傳資料")});
    t.after(close);
    return close;
  };
  return {memory, book, a, b, copied, claims, marks, soon, later, root, click, mount};
}

function transferFixture(t) {
  // The Streamlit renderer places the codec, transfer helpers and panel in the same module.
  const helpers = {DadaQR, showGiftTransfer, planGifts, writeGiftPlan};
  Object.assign(globalThis, helpers);
  t.after(() => { for (const name of Object.keys(helpers)) delete globalThis[name]; });
  return queueFixture(t);
}

test("直接開啟接收頁，只在確認後儲存帳號並開始待領項目", async t => {
  const {memory, book, a, b, soon, copied, claims, root, click, mount} = transferFixture(t);
  memory.clear();
  mount(false, "receive");
  assert.ok(!root.find("iframe"));
  assert.ok(root.find("button", "拍下移轉碼"));
  assert.ok(!root.all().some(node => node["aria-label"] === "移轉解鎖碼"));
  const encrypted = await sealGifts([[a.name,a.number,[soon.code]],[b.name,b.number,[]]]);
  const file = root.all().find(node => node.accept === ".txt,text/plain");
  file.files = [{size:encrypted.text.length, text:async () => encrypted.text}];
  await file.change();
  const pin = root.all().find(n => n["aria-label"] === "移轉解鎖碼");
  pin.value = encrypted.pin.slice(0, 11);
  await pin.input();
  assert.ok(!root.find("button", "只匯入紀錄"));
  pin.value = (encrypted.pin[0] === "0" ? "1" : "0") + encrypted.pin.slice(1);
  await pin.input();
  assert.match(root.querySelector(".form-error").textContent, /解鎖失敗/);
  assert.equal(pin.readOnly, false);
  assert.equal(memory.size, 0);
  assert.deepEqual(copied, []);
  pin.value = encrypted.pin.match(/.{4}/g).join(" ");
  await pin.input();
  assert.ok(root.find("button", "只匯入紀錄"));
  assert.ok(root.all().some(n => n.textContent?.includes("全帳號有 3 筆待領")));
  assert.equal(memory.size, 0);
  assert.deepEqual(copied, []);
  click("匯入並開始兌換");
  const people = JSON.parse(memory.get(book)).items;
  assert.equal(people.length, 2);
  assert.deepEqual(claims(people[0]), [soon.code]);
  assert.deepEqual(copied, [b.number]);
  assert.equal(root.find("iframe").src, soon.url);
  assert.deepEqual(claims(people[1]), []);
});

test("沒有待領項目時只提供匯入，取消後不儲存移轉的帳號與已領紀錄", async t => {
  const {memory, a, soon, later, copied, root, click, mount} = transferFixture(t);
  memory.clear();
  mount(false, "receive");
  const encrypted = await sealGifts([[a.name,a.number,[soon.code,later.code]]]);
  const file = root.all().find(node => node.accept === ".txt,text/plain");
  file.files = [{size:encrypted.text.length, text:async () => encrypted.text}];
  await file.change();
  const pin = root.all().find(n => n["aria-label"] === "移轉解鎖碼");
  pin.value = encrypted.pin;
  await pin.input();
  assert.ok(root.find("button", "確認匯入"));
  assert.ok(!root.find("button", "匯入並開始兌換"));
  click("取消並返回");
  assert.ok(root.find("button", "新增帳號"));
  // Returning to the list opens the public form as a guest.
  assert.deepEqual([...memory.keys()], ["dada.opened-gifts.v1"]);
  assert.deepEqual(JSON.parse(memory.get("dada.opened-gifts.v1")), [soon.code]);
  assert.deepEqual(copied, []);
});

test("切到開站說明再回傳出頁，移轉資料保持相同，解鎖碼重新隱藏", async t => {
  const {root, click, mount, copied} = transferFixture(t);
  root.clientWidth = 800;
  mount(false, "auto");
  await click("手機已開啟，顯示移轉碼");
  const snapshot = root.find("img").src;
  click("顯示解鎖碼");
  assert.ok(root.querySelector(".unlock"));
  click("手機開站");
  await click("傳出紀錄");
  assert.equal(root.find("img").src, snapshot);
  assert.ok(!root.querySelector(".unlock"));
  assert.deepEqual(copied, []);
});

test("首頁和單一帳號都先顯示快到期的碼，同碼只列一次並可自行改選", t => {
  const {memory, book, a, soon, later, root, mount, copied} = queueFixture(t);
  memory.set(book, JSON.stringify({items:[a], last:a.id}));
  const close = mount(true);
  assert.ok(root.find("strong", soon.code));
  close();
  mount();
  assert.equal(root.find("iframe").src, soon.url);
  const choice = root.all().find(n => n["aria-label"] === "切換兌換碼");
  assert.deepEqual(choice.children.map(n => n.value), [soon.code, later.code]);
  choice.value = later.code;
  choice.change();
  assert.equal(root.find("iframe").src, later.url);
  assert.deepEqual(copied, []);
});

test("首筆預告、各帳號進度與表單標示分開，只有本人確認才算已領", t => {
  const {a, b, root, click, mount, copied, soon, later, claims} = queueFixture(t);
  mount();
  const first = () => root.querySelector(".batch-first").textContent;
  const visit = () => root.querySelector(".visit-state");
  assert.equal(first(), "首筆　甲 · 尾號 1111 · Soon");
  assert.ok(visit().find("b", soon.code));
  assert.ok(visit().find("span", "待確認領取"));
  const frame = root.find("iframe");
  const tools = root.find("button", "帳號管理");
  assert.equal(tools["aria-expanded"], "false");
  click("帳號管理");
  assert.equal(tools["aria-expanded"], "true");
  click("帳號管理");
  assert.equal(tools["aria-expanded"], "false");
  assert.equal(root.find("iframe"), frame);
  const progress = root.querySelector(".progress-area");
  assert.equal(progress.open, false);
  assert.ok(progress.find("span", "0 / 2 已領"));
  assert.ok(progress.all().some(n => n["aria-label"] === "乙 · 尾號 2222 待確認"));
  const next = progress.all().find(n => n["aria-label"] === "甲 · 尾號 1111 待領");
  next.onclick();
  assert.deepEqual(copied, []);
  assert.deepEqual(claims(a), []);
  assert.deepEqual(claims(b), []);
  click("標記已領");
  assert.deepEqual(claims(a), [soon.code]);
  assert.deepEqual(claims(b), []);
  assert.equal(first(), "首筆　乙 · 尾號 2222 · Soon");
  assert.ok(visit().find("b", later.code));
  assert.ok(root.querySelector(".note").scrolled);
  assert.ok(root.all().every(n => !n.textContent?.includes(a.number) && !n.textContent?.includes(b.number)));
  click("連續兌換");
  assert.deepEqual(copied, [b.number]);
  assert.ok(visit().find("b", soon.code));
  assert.deepEqual(claims(b), []);
});

test("每週新碼按期限配對帳號，標記才前進，略過與復原不會算成已領", t => {
  const {memory, a, b, copied, claims, marks, soon, later, root, click, mount} = queueFixture(t);
  memory.set(marks(a), JSON.stringify([later.code]));
  const close = mount();
  assert.ok(root.find("b", "全帳號待領 3 筆"));
  assert.deepEqual(copied, []);
  click("連續兌換");
  assert.deepEqual(copied, [a.number]);
  assert.deepEqual(claims(a), [later.code]);
  assert.equal(root.find("iframe").src, soon.url);
  assert.equal(root.all().filter(node => node.tag === "iframe").length, 1);
  const stale = root.find("button", "確認已領，繼續");
  click("先略過");
  stale.onclick();
  assert.deepEqual(claims(a), [later.code]);
  assert.deepEqual(copied, [a.number, b.number]);
  assert.equal(root.find("iframe").src, soon.url);
  click("確認已領，繼續");
  assert.deepEqual(claims(b), [soon.code]);
  assert.equal(root.find("iframe").src, later.url);
  click("復原上一筆");
  assert.deepEqual(claims(b), []);
  assert.equal(root.find("iframe").src, soon.url);
  click("確認已領，繼續");
  click("確認已領，繼續");
  assert.deepEqual(claims(b), [soon.code, later.code]);
  assert.equal(root.find("iframe"), undefined);
  click("繼續略過的項目");
  assert.equal(root.find("iframe").src, soon.url);
  assert.equal(copied.at(-1), a.number);
  click("返回清單");
  assert.ok(root.find("b", "全帳號待領 1 筆"));
  close();
  mount();
  click("連續兌換");
  click("確認已領，繼續");
  assert.ok(!root.find("iframe"));
  assert.deepEqual(claims(a), [later.code, soon.code]);
  assert.equal(root.find("progress").value, 4);
  click("返回清單");
  assert.ok(!root.find("button", "連續兌換"));
});

test("到期與帳號變更不會觸發複製或替其他帳號標記", t => {
  const {memory, book, a, b, copied, claims, later, root, click, mount} = queueFixture(t);
  mount();
  click("連續兌換");
  const expiredAction = root.find("button", "確認已領，繼續");
  t.mock.timers.tick(21000);
  assert.deepEqual(copied, [a.number]);
  assert.ok(root.querySelector(".batch-reminder"));
  assert.equal(root.find("iframe").src, later.url);
  expiredAction.onclick();
  assert.deepEqual(claims(a), []);
  memory.set(book, JSON.stringify({items:[b], last:b.id}));
  click("確認已領，繼續");
  assert.deepEqual(claims(a), []);
  assert.deepEqual(claims(b), []);
  assert.deepEqual(copied, [a.number]);
});

test("同頁切換、跨日、撤銷已領與到期，僅允許核實的官方預填連結", () => {
  mockBrowser();
  const memory = new Map();
  globalThis.localStorage = { getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v) };
  const start = Date.parse("2026-12-26T23:59:30+08:00");
  let clock = start, trigger;
  const realNow = Date.now, realTimer = globalThis.setTimeout;
  Date.now = () => clock;
  globalThis.setTimeout = callback => { trigger = callback; };
  const sample = (code, end) => ({
    code, verified: true, group: "verified", note: "", end: start + end, evidence: [],
    url: "https://store.habby.com/game/3?page=giftcode&giftcode=" + code
  });
  const first = sample("SampleOne", 90000), second = sample("SampleTwo", 120000);
  const data = {now: start, rows: [first, second, sample("Expired", -1),
    {...sample("WrongHost", 150000), url: "https://example.invalid/"},
    {...sample("Unverified", 150000), verified: false, group: "check"},
    {...sample("InGame", 150000), ingame: true, url: null}]};
  const root = new Element("section");
  const parentElement = {querySelector: () => root};
  try {
    let request;
    const closeBrief = render({parentElement, data: {...data, brief: true}, setTriggerValue: (...args) => { request = args; }});
    assert.equal(root.find("iframe"), undefined);
    root.find("button", "立即兌換").onclick();
    assert.deepEqual(request, ["redeem", true]);
    closeBrief();
    const dispose = render({parentElement, data});
    const frame = root.find("iframe");
    assert.equal(frame.src, first.url);
    assert.equal(frame.referrerPolicy, "no-referrer");
    assert.ok(!frame.sandbox.includes("allow-top-navigation"));
    assert.equal(root.find("select").children.length, 2);
    clock += 31000;
    trigger();
    assert.equal(root.find("iframe"), frame);
    const select = root.find("select");
    select.value = second.code;
    select.change();
    assert.equal(root.find("iframe").src, second.url);
    assert.ok(!memory.has("dada.public-gifts.v1"));
    root.find("button", "標記已領").onclick();
    assert.equal(root.find("iframe").src, first.url);
    assert.deepEqual(JSON.parse(memory.get("dada.public-gifts.v1")), [second.code]);
    clock = first.end;
    trigger();
    assert.equal(root.find("iframe"), undefined);
    assert.equal(root.find("button", "已領 1").textContent, "已領 1");
    root.find("button", "已領 1").onclick();
    root.find("button", "取消已領").onclick();
    assert.equal(root.find("iframe").src, second.url);
    clock = second.end;
    trigger();
    assert.equal(root.find("iframe"), undefined);
    dispose();
  } finally {
    Date.now = realNow;
    globalThis.setTimeout = realTimer;
  }
});

test("多帳號切換、分開標記、舊紀錄、編輯與刪除，不傳送編號", async t => {
  mockBrowser();
  t.mock.timers.enable({apis: ["setTimeout"]});
  const copies = [];
  const clipboard = {writeText: async number => { copies.push(number); }};
  Object.defineProperty(navigator, "clipboard", {value: clipboard, configurable: true});
  t.after(() => {delete navigator.clipboard;});
  const memory = new Map(), session = new Map(), events = {};
  const store = map => ({
    getItem: k => map.get(k) ?? null, setItem: (k, v) => map.set(k, v), removeItem: k => map.delete(k)
  });
  globalThis.localStorage = store(memory);
  globalThis.sessionStorage = store(session);
  globalThis.window = {addEventListener: (key, cb) => { events[key] = cb; }, removeEventListener() {}};
  const root = new Element("section");
  const book = "dada.gift-accounts.v1", guest = "dada.public-gifts.v1";
  const code = "SampleGift";
  const row = {code, verified: true, group: "verified", end: Date.now() + 90000,
    url: "https://store.habby.com/game/3?page=giftcode&giftcode=" + code, note: "", evidence: []};
  memory.set(guest, JSON.stringify([code]));
  const requests = [];
  const setup = (brief = false) => render({parentElement: {querySelector: () => root},
    data: {now: Date.now(), rows: [row], brief}, setTriggerValue: (...args) => requests.push(args)});
  const click = title => root.find("button", title).onclick();
  const field = label => root.all().find(n => n["aria-label"] === label);
  function add(name, number) {
    click("新增帳號");
    field("帳號暱稱").value = name;
    field("遊戲編號").value = number;
    click("儲存並切換");
  }
  let close = setup();
  try {
    assert.ok(!root.find("iframe"));
    add("主力", "００００ １２３４５６");
    assert.equal(root.find("iframe").src, row.url);
    assert.ok(root.find("option", "主力 · 尾號 3456"));
    assert.ok(root.all().every(node => !node.textContent?.includes("0000123456")));
    add("重複", "0000123456");
    assert.match(root.querySelector(".form-error").textContent, /已存在/);
    field("遊戲編號").value = "invalid";
    click("儲存並切換");
    assert.match(root.querySelector(".form-error").textContent, /只填數字/);
    click("取消");
    add("分身", "0000654321");
    const [a, b] = JSON.parse(memory.get(book)).items;
    assert.equal(a.number, "0000123456");
    const frame = root.find("iframe");
    memory.set(book, JSON.stringify({items:[a,b], last:a.id}));
    events.storage({key: book});
    assert.equal(root.find("iframe"), frame);
    assert.ok(root.find("span", "尾號 4321"));
    assert.deepEqual(copies, []);
    click("複製編號並前往表單");
    await Promise.resolve();
    assert.deepEqual(copies, ["0000654321"]);
    assert.ok(root.querySelector(".official").scrolled);
    assert.ok(root.find("button", "已複製"));
    click("標記已領");
    assert.deepEqual(JSON.parse(memory.get(guest + "." + b.id)), [code]);
    assert.ok(!memory.has(guest + "." + a.id));
    assert.ok(root.find("span", "1 / 2 已領"));
    close();
    close = setup(true);
    click("換帳號領");
    assert.deepEqual(requests, [["redeem", true]]);
    close();
    close = setup();
    assert.ok(root.find("span", "尾號 3456"));
    assert.equal(root.find("iframe").src, row.url);
    clipboard.writeText = async () => { throw new Error("拒絕寫入剪貼簿"); };
    await root.find("button", "複製編號").onclick();
    assert.ok(root.find("span", "0000123456"));
    t.mock.timers.tick(15000);
    assert.ok(root.find("span", "尾號 3456"));
    assert.ok(!root.find("span", "0000123456"));
    field("分身 · 尾號 4321 已領").onclick();
    assert.equal(root.find("iframe"), undefined);
    click("切換到「主力」");
    click("標記已領");
    assert.ok(root.find("span", "2 / 2 已領"));
    click("已領 1");
    click("取消已領");
    assert.ok(root.find("span", "1 / 2 已領"));
    click("編輯");
    field("帳號暱稱").value = "新暱稱";
    click("儲存變更");
    session.clear();
    close();
    close = setup();
    assert.ok(root.find("span", "尾號 3456"));
    assert.ok(root.find("option", "新暱稱 · 尾號 3456"));
    click("編輯");
    click("移除帳號");
    click("保留帳號");
    click("移除帳號");
    click("確認移除");
    assert.ok(!memory.has(guest + "." + a.id));
    assert.ok(!memory.has("dada.opened-gifts.v1." + a.id));
    assert.deepEqual(JSON.parse(memory.get(guest + "." + b.id)), [code]);
    assert.deepEqual(JSON.parse(memory.get(guest)), [code]);
    assert.equal(JSON.parse(memory.get(book)).items.length, 1);
    const select = field("切換兌換帳號");
    select.value = "";
    select.change();
    assert.ok(root.find("button", "已領 1"));
    assert.ok(!root.find("button", "編輯"));
  } finally { close(); }
});

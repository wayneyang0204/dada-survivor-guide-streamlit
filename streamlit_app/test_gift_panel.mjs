// Offline component tests. Frames are inert objects. No external form is loaded.
import assert from "node:assert/strict";
import test from "node:test";
import render from "./gift_panel.js";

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
  scrollIntoView() { this.scrolled = true; }
  addEventListener(key, fn) { this[key] = fn; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(...nodes) { this.children.unshift(...nodes); }
  insertBefore(child, before) { this.children.splice(this.children.indexOf(before), 0, child); }
  replaceChildren(...nodes) { this.children = nodes; }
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

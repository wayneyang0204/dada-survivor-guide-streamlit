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
  addEventListener(key, fn) { this[key] = fn; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(...nodes) { this.children.unshift(...nodes); }
  insertBefore(child, before) { this.children.splice(this.children.indexOf(before), 0, child); }
  replaceChildren(...nodes) { this.children = nodes; }
  all() { return [this, ...this.children.flatMap(node => node.all())]; }
  querySelector(selector) {
    return this.all().find(node => selector === '[aria-pressed="true"]' ? node["aria-pressed"] === "true" : "." + node.className === selector);
  }
  find(tag, text) { return this.all().find(node => node.tag === tag && (!text || node.textContent === text)); }
}

test("同頁切換、跨日、撤銷已領與到期，僅允許核實的官方預填連結", () => {
  const memory = new Map();
  const noop = () => {};
  globalThis.localStorage = { getItem: k => memory.get(k), setItem: (k, v) => memory.set(k, v) };
  globalThis.document = { createElement: tag => new Element(tag), addEventListener: noop, removeEventListener: noop };
  globalThis.window = { addEventListener: noop, removeEventListener: noop };
  globalThis.requestAnimationFrame = cb => cb();
  globalThis.ResizeObserver = class { observe() {} disconnect() {} };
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

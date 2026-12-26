import assert from "node:assert/strict";
import test from "node:test";
import { DadaQR } from "./vendor/qr.mjs";
import { giftAddress, receiveAddress, sealGifts, openGifts, planGifts, writeGiftPlan } from "./gift_transfer.mjs";

const rows = [["測試主力", "0000123456", ["SampleOne","SampleTwo"]], ["測試分身", "0000654321", ["SampleOne"]]];
const account = {name:"本機暱稱", id:crypto.randomUUID(), number:rows[0][1]};
const other = {name:"不相關", id:crypto.randomUUID(), number:"0000001111"};
const book = "book", claim = id => "marks." + id;
const marks = id => new Set(id === account.id ? ["OtherCode","SampleOne"] : []);

function roundTrip(text) {
  const matrix = DadaQR.encode(text, "raw", {border:4, scale:5, ecc:"medium"});
  const width = matrix.length;
  const data = new Uint8ClampedArray(width*width*4);
  matrix.forEach((row,y) => row.forEach((dark,x) => {
    const p = (y * width+x) * 4;
    data[p] = data[p+1] = data[p+2] = dark ? 0 : 255;
    data[p+3] = 255;
  }));
  return DadaQR.decode({data, width, height:width});
}

test("公開開站條碼只含固定網址，加密移轉碼可完整讀回，保留前導零", async () => {
  assert.equal(roundTrip(giftAddress), "https://dada-survivor-guide.streamlit.app/?guide=gift-codes");
  assert.equal(roundTrip(receiveAddress), giftAddress + "&handoff=receive");
  const {pin,text} = await sealGifts(rows);
  assert.match(pin, /^\d{12}$/);
  assert.ok(!text.includes("0000123456") && !text.includes("測試主力") && !text.includes("SampleOne"));
  assert.deepEqual(await openGifts(roundTrip(text),pin),rows);
  assert.notEqual((await sealGifts(rows)).text, text);
});

test("錯誤解鎖碼、毀損加密檔、重複或非法遊戲編號不能匯入", async () => {
  const {pin,text} = await sealGifts(rows);
  const wrong = (pin[0] === "1" ? "2" : "1") + pin.slice(1);
  await assert.rejects(openGifts(text,wrong),/無法解鎖/);
  await assert.rejects(openGifts(text.slice(0,-8),pin),/無法解鎖/);
  await assert.rejects(openGifts(giftAddress,pin),/無法匯入/);
  for (const data of [[],[rows[0],rows[0]],[["甲","abc",[]]],[["甲","100",["<script>"]]]]) {
    assert.throws(() => planGifts(data,[],marks),/無法匯入/);
  }
});

test("接收只合併新的帳號和標記，保留訪客、原暱稱與本機帳號，重複匯入不增加", () => {
  const memory = new Map([["guest","legacy"], [claim(other.id),"other"]]);
  const storage = {getItem:k=>memory.get(k) ?? null,setItem:(k,v)=>memory.set(k,v)};
  const accounts = [account,other];
  const plan = planGifts(rows,accounts,marks);
  assert.equal(memory.size,2);
  assert.deepEqual(plan.map(p=>[p.fresh,p.added]),[[false,1],[true,1]]);
  const result = writeGiftPlan(storage,plan,accounts,book,claim,other.id);
  assert.equal(result.selected,other.id);
  assert.equal(result.items.length,3);
  assert.deepEqual(result.items[0],account);
  assert.equal(memory.get("guest"),"legacy");
  assert.equal(memory.get(claim(other.id)),"other");
  assert.deepEqual(JSON.parse(memory.get(claim(account.id))),["OtherCode","SampleOne","SampleTwo"]);
  const duplicate = planGifts(rows,result.items,id=>new Set(JSON.parse(memory.get(claim(id)))));
  assert.ok(duplicate.every(p=>!p.fresh && !p.added));
});

test("儲存空間不足時還原已寫入的紀錄", () => {
  const memory = new Map([[claim(account.id),"old"]]);
  const storage = {getItem:k=>memory.get(k) ?? null, removeItem:k=>memory.delete(k),setItem:(k,v)=>{
    if (k === book) throw Error("QuotaExceededError");
    memory.set(k,v);
  }};
  assert.throws(()=>writeGiftPlan(storage,planGifts(rows,[account],marks),[account],book,claim),/儲存失敗/);
  assert.deepEqual([...memory],[[claim(account.id),"old"]]);
});

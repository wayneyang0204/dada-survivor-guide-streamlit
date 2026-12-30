"""Extract only known names and bounded game attributes. Do not retain OCR prose."""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import re
import unicodedata

from data_engine import load_collectible_catalog

CATEGORIES = ("角色", "裝備", "收藏品", "科技配件", "寵物", "載具")
MOUNTS = ("電動平衡車", "懸浮滑板", "幻影追逐者", "末日戰馬", "毀滅戰甲")
HEROES = ("維納托", "塔洛莎", "伊狑", "楊大師", "金", "梅塔莉亞", "科萌", "凱蒂絲", "沃爾默")
SUPPORT = ("哪吒", "伏爾坎", "洛基")
XENO = ("幽暗之靈", "加肥貓", "咕咕雞", "卡皮", "噗噗豚")
PETS = XENO + ("鷹鴿鴿", "呱呱蛙", "殼殼龜", "小蝸", "柴犬", "泡泡蟹", "機器狗")
GEAR = {
    "weapon": ("雙絕槍", "追光者", "破壞之力", "混亂之劍", "苦無", "棒球棍", "霰彈槍", "太刀"),
    "neck": ("破壞者徽記", "永恆項鍊", "神罰項鍊", "審判項鍊", "石之項鍊"),
    "gloves": ("月痕護腕", "破壞者手甲", "永恆手套", "虛空手套", "時尚手套"),
    "armor": ("永虛戰甲", "永恆戰衣", "亡者風衣", "破壞者風衣"),
    "belt": ("星塵腰帶", "扭曲腰帶", "永恆腰帶", "破壞者腰帶"),
    "shoes": ("冰霜戰靴", "永恆戰靴", "破壞者具足", "能量跑鞋"),
}
SHOE_SET = ("賽博圖騰柱", "複製寶鏡", "夢境拼圖", "基因編輯器")
GUN_SET = ("暗物質傀儡", "時間線魔術方塊", "百變共生體", "預言塔羅牌")
LABELS = {
    "main":"主位特工", "active":"出戰寵物", "weapon":"武器", "neck":"項鍊", "gloves":"手套",
    "armor":"衣服", "belt":"腰帶", "shoes":"鞋子", "weapon_e":"雙絕槍永恆神鑄", "weapon_v":"雙絕槍虛空神鑄",
    "relic_cores":"神器核心", "awakening_cores":"覺醒核心", "s_shards":"主位角色碎片",
    "red_boxes":"傳奇收藏自選箱", "hearts":"收藏之心", "advanced_hearts":"高級收藏之心",
    "drone_form":"無人機形態", "drone_energy":"無人機諧振", "lightning_form":"雷電形態",
    "lightning_energy":"雷電諧振", "drone_red":"紅無人機", "forcefield_red":"紅力場",
}
STOCKS = {
    "awakening_cores":"(?:特工)?覺醒核心", "s_shards":"(?:主位)?(?:S特工|特工|角色)碎片",
    "relic_cores":"神器核心", "hearts":"(?<!高級)收藏之心", "advanced_hearts":"高級收藏之心",
    "red_boxes":"(?:傳奇|紅色)收藏自選箱",
}
ALIASES = {
    "維納託":"維納托","維託爾":"維納托","天文臺模型":"天文台模型","神祕":"神秘","伏爾甘":"伏爾坎","哪咤":"哪吒",
    "維托爾":"維納托","塔洛西婭":"塔洛莎","伊羚":"伊狑","雙生之槍":"雙絕槍","雙生槍":"雙絕槍",
    "冰川戰靴":"冰霜戰靴","暗物質魁儡":"暗物質傀儡","水力推動腳蹼":"水動推力腳蹼","攜帶式機甲箱":"便攜式機甲箱",
    "時間軸魔術方":"時間線魔術方塊","項鏈":"項鍊","虛空神铸":"虛空神鑄","幽冥之魂":"幽暗之靈",
    "VENATO":"維納托","TALOXA":"塔洛莎","MASTER YANG":"楊大師","METALLIA":"梅塔莉亞",
    "UMBRAL SOUL":"幽暗之靈","TWIN LANCE":"雙絕槍","MURICA":"鷹鴿鴿","ELAINE":"伊狑","NEZHA":"哪吒",
    "VULCAN":"伏爾坎","LOKI":"洛基","AWAKENING":"覺醒","RESONANCEENERGY":"諧振能量",
}
NUM = r"[:：=×X]?(\d{1,8})(?![\d.,%萬億千KMB])"
SKIP = re.compile(r"升級後|升星後|下一(?:階|級|星)|下級|預覽|需要|消耗|尚需|可獲得|獎勵|機率|兌換|未持有|未獲得|未解鎖|推薦|[→➜➡]|->|玩家編號|帳號|UID")
LEVEL = re.compile(r"(?:覺醒(?:等級|階段|等階)?[:第]?|R)([0-8])(?![\d.％%])(?:級|階|星)?")
STAR = re.compile(r"(?:(?:覺醒|星級)[:：]?)?([黃金紅])(?:色)?([一二三四五1-5])(?![\d.％%])(?:星)?")
TECH = ("能量制導系統", "相位輔助器", "精準制導系統", "能量擴散器", "高爆燃料", "量子偏光片", "傳導輔助器")


@lru_cache(maxsize=1)
def catalog():
    return frozenset(x["name"] for x in load_collectible_catalog())


@lru_cache(maxsize=1)
def _converter():
    from opencc import OpenCC
    return OpenCC("s2t")


def normalize(text):
    text = _converter().convert(unicodedata.normalize("NFKC", text).upper())
    for original, name in ALIASES.items():
        text = text.replace(original, name)
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    return re.sub(r"\s+", "", text)


def category(key):
    if key.startswith("mount:"):
        return "載具"
    if key.startswith("hero:") or key in ("main", "awakening_cores", "s_shards"):
        return "角色"
    if key.startswith("pet:") or key == "active":
        return "寵物"
    if key.startswith("item:") or key in ("hearts", "advanced_hearts", "red_boxes"):
        return "收藏品"
    if key in GEAR or key in ("weapon_e", "weapon_v", "relic_cores"):
        return "裝備"
    return "科技配件"


def label(key):
    return LABELS.get(key, key.partition(":")[2])


def shown(key, val):
    if val is None:
        return "略過"
    if val == -1:
        return "只認出名稱"
    if key.startswith("hero:"):
        return f"覺醒 {val} 級"
    if key.startswith(("item:", "pet:")):
        return f"黃 {val} 星" if val <= 5 else f"紅 {val-5} 星"
    if key.startswith("weapon_"):
        return f"第 {val} 階"
    if val is True:
        return "已辨識"
    return f"{val:,}" if type(val) is int else str(val)


def choices(key):
    if key in GEAR:
        return GEAR[key]
    if key in STOCKS or key in ("drone_energy", "lightning_energy"):
        from next_step import FIELDS
        return range(FIELDS[key][1][1]+1)
    if key in ("weapon_e", "weapon_v"):
        return range(6)
    if key in ("drone_red", "forcefield_red"):
        return (True,)
    if key in ("drone_form", "lightning_form"):
        return ("普通", "雙生")
    if key == "main":
        return HEROES
    if key == "active":
        return PETS
    if key.startswith("hero:") and label(key) in HEROES+SUPPORT:
        return range(-1, 9)
    if (key.startswith("item:") and label(key) in catalog()) or (key.startswith("pet:") and label(key) in PETS):
        return (-1, *range(1,11))
    if key.startswith("tech:") and label(key) in TECH:
        return (-1,)
    if key.startswith("mount:") and label(key) in MOUNTS:
        return (-1,)
    return ()


def checked_inventory(items):
    if not isinstance(items, dict) or len(items)>400:
        raise ValueError("截圖紀錄格式不符。")
    # Older backups put a mount in the armor slot. Preserve only its name,
    # without inferring ownership, active vehicle or an equipped armor piece.
    if items.get("armor") == "毀滅戰甲":
        items = dict(items)
        items.pop("armor")
        items.setdefault("mount:毀滅戰甲", -1)
    for key, value in items.items():
        if not isinstance(key, str) or len(key)>64:
            raise ValueError("截圖項目格式不符。")
        options = choices(key)
        if not options or type(value) is not type(options[0]) or value not in options:
            raise ValueError("截圖有無法核對的項目。")
    return dict(items)


@lru_cache(maxsize=1)
def _names():
    lookup = {n:"hero:"+n for n in HEROES+SUPPORT}
    lookup.update({n:"pet:"+n for n in PETS})
    lookup.update({n:"item:"+n for n in catalog()})
    lookup.update({n:key for key, values in GEAR.items() for n in values})
    lookup.update({n:"tech:"+n for n in TECH})
    lookup.update({n:"mount:"+n for n in MOUNTS})
    return lookup, re.compile("|".join(map(re.escape, sorted(lookup, key=len, reverse=True))))


def parse_rows(rows):
    """Only associate uniquely labelled values within this image, never across uploads."""
    # Never use a neighbouring card for a following line, forge level or recipe.
    if hasattr(rows, "blocks"):
        return list(dict.fromkeys(fact for block in rows.blocks for fact in parse_rows(block)))
    names, pattern = _names()
    facts = []
    lines = [(normalize(text), score) for text,score in rows if text and score >= .55]
    last = None
    for i, (line, score) in enumerate(lines):
        if SKIP.search(line):
            last = None
            continue
        def add(key, value, confidence=score):
            if value in choices(key):
                facts.append((key, value, min(confidence, score)))

        nxt, ns = lines[i+1] if i+1 < len(lines) else ("", 0)
        if SKIP.search(nxt):
            nxt = ""
        for key, term in STOCKS.items():
            found = re.fullmatch(r"(?:現有|持有|擁有|我的|庫存)?"+term + NUM + r"(?:個|顆|片|箱)?(?:/\d+)?", line)
            if found:
                add(key, int(found[1]))
            elif re.fullmatch(term + ":?", line) and (m := re.fullmatch(NUM, nxt)):
                add(key, int(m[1]), min(ns, .78))

        matches = list(pattern.finditer(line))
        for pos, m in enumerate(matches):
            name = m[0]
            key = names[name]
            prefix = line[:m.start()]
            tail = line[m.end():matches[pos+1].start() if pos+1 < len(matches) else len(line)]
            if name == "金" and not (LEVEL.match(tail) or prefix.endswith(("主位", "主位特工", "特工:"))):
                continue
            if tail.startswith(("碎片", "自選", "兌換", "專屬")) or "圖鑑" in line:
                continue
            if key in GEAR:
                add(key, name)
                last = (key, name, i, score) if len(matches)==1 else None
            elif key.startswith(("tech:", "mount:")):
                add(key, -1)
                last = None
            else:
                hero = key.startswith("hero:")
                # Only accept standalone role labels. "非主位" or a "設為出戰"
                # button has the same suffix, but neither confirms the lineup.
                if hero and name in HEROES and re.fullmatch(r"(主位(?:特工)?|主戰|出戰(?:中)?|使用中):?",prefix):
                    add("main",name)
                if key.startswith("pet:") and re.fullmatch(r"(主戰|出戰)(?:寵物|中)?:?",prefix):
                    add("active",name)
                expr = LEVEL if hero else STAR
                level = expr.search(tail)
                certainty = score
                if not level and len(matches)==1 and expr.fullmatch(nxt):
                    level, certainty = expr.fullmatch(nxt), min(score,ns)
                if level and hero:
                    value = int(level[1])
                elif level:
                    value = int(level[2].translate(str.maketrans("一二三四五","12345"))) + (5 if level[1]=="紅" else 0)
                else:
                    value = -1
                add(key, value, certainty)

        if last and last[1]=="雙絕槍" and i-last[2] <= 4:
            for key, term in (("weapon_e",r"(?:永恆(?:神鑄)?|E)"),("weapon_v",r"(?:虛空(?:神鑄)?|破壞神鑄|V)")):
                if m := re.search(r"(?<![A-Z])"+term+r"(?:等級|階級)?[:第]?([0-5])(?![.\d%])", line):
                    add(key,int(m[1]),last[3])

        if re.search("紅(?:色|品質)?無人機",line):
            add("drone_red",True)
        if re.search("紅(?:色|品質)?(?:力場|能量擴散器)",line):
            add("forcefield_red",True)
        for prefix, part in (("drone","無人機"), ("lightning","雷電")):
            match = re.search(r"(雙生|普通)?"+part+r"(態)?", line)
            if not match or re.search(r"傷害|攻擊|持續|提升|冷卻|解鎖",line):
                continue
            form = match[1] or ("雙生" if match[2] else None)
            if form:
                add(prefix+"_form",form)
            piece = line[match.end():].lstrip(")】")
            energy = r"(?:目前|當前|總)?(?:諧振(?:能量|值)?|共振能量|能量)" + NUM
            if m := re.match(energy, piece):
                add(prefix+"_energy",int(m[1]))
            elif not piece and (m := re.fullmatch(energy, nxt)):
                add(prefix+"_energy",int(m[1]),ns)
    # Crafting screens can show the skill names but no legible equipment title.
    # Require confirmation: a recipe alone does not show which weapon is worn.
    if not any(key=="weapon" for key,_,_ in facts):
        visible = "".join(t for t,_ in lines if not SKIP.search(t))
        if "破滅新生" in visible and ("創星破滅" in visible or "永恆之耀" in visible):
            facts.append(("weapon","雙絕槍",.70))
    return list(dict.fromkeys(facts))


def reconcile(pages):
    """One vote per distinct value. A conflict has no default, even if repeated."""
    grouped = defaultdict(dict)
    for page, facts in enumerate(pages, 1):
        for key, value, score in facts:
            prev = grouped[key].get(value, (0, None))
            if score > prev[0]:
                grouped[key][value] = (score, page)
    for key, values in grouped.items():
        if len(values)>1:
            values.pop(-1, None)
    for role, kind, allowed in (("main","hero:",HEROES),("active","pet:",PETS)):
        if role not in grouped:
            for key, vals in list(grouped.items()):
                if key.startswith(kind) and label(key) in allowed:
                    # A detail page proves the name, not the active lineup.
                    # Keep it selectable without preselecting it as active.
                    confidence, page = max(vals.values())
                    grouped[role][label(key)] = (min(confidence, .78), page)
    return dict(grouped)

"""Turn accepted readings into a reversible preview using the existing planner."""
from __future__ import annotations

import re

import next_step as engine
from battle_plan import elaine_note, threshold_advice
from quick_start import apply_fields
from screenshot_facts import XENO, HEROES, STOCKS, GUN_SET, SHOE_SET, checked_inventory
from tech_routes import TECH_ROUTES, next_tech_effect, recorded_tech_energy


def default_reading(key, options, profile):
    if len(options) != 1:
        return None
    value, (confidence, _) = next(iter(options.items()))
    if confidence < .84:
        return None
    existing = {"main":profile.get("survivor"), "active":profile.get("scan_inventory",{}).get("active") or profile.get("pet_name"),
                "weapon":profile.get("weapon"), "neck":profile.get("neck")}.get(key)
    if existing and existing != value:
        return None
    return value


def preview(before, values, mode):
    """Do not carry an old level, energy or material check onto a new target."""
    p = engine.clean_profile(before)
    data = checked_inventory({k:v for k,v in values.items() if v is not None})
    inventory = {**p["scan_inventory"], **data}
    out = {"mode":mode, "scan_inventory":inventory}
    if mode != p["mode"]:
        out["growth_focus"] = engine.FOCUSES[0]
    for k in (*STOCKS, "neck", "drone_red", "forcefield_red"):
        if k in data:
            out[k] = data[k]
    hero = data.get("main")
    if hero in HEROES:
        out["survivor"] = hero
        level = data.get("hero:"+hero, -1)
        if level >= 0 or hero != p["survivor"]:
            out["awakening"] = level if level >= 0 else None
    elif any(k.startswith("hero:") for k in data):
        out.pop("s_shards", None)
    for name, target in (("塔洛莎","taloxa"), ("楊大師","yang"), ("金","king")):
        if data.get("hero:"+name, -1) >= 0:
            out[target] = data["hero:"+name]
    if "weapon" in data:
        out["weapon"] = data["weapon"]
        if p["weapon"] != out["weapon"]:
            out.update(weapon_e=None, weapon_v=None, gear_materials_ready=None)
        if data["weapon"] == "雙絕槍":
            out.update({k:data[k] for k in ("weapon_e","weapon_v") if k in data})
    if "shoes" in data:
        out["ss_boots"] = data["shoes"] == "冰霜戰靴"
        if out["ss_boots"] != p["ss_boots"]:
            out["ice_armor_ready"] = None
    for name, key in (("暗物質傀儡","dark_matter"),("記憶編輯器","memory")):
        if data.get("item:"+name,-1) > 0:
            out[key] = data["item:"+name]
    if any("item:"+n in data for n in SHOE_SET):
        stars = list(p["boot_stars"]) if len(p["boot_stars"])==4 else [inventory.get("item:"+n,-1) for n in SHOE_SET]
        for i,n in enumerate(SHOE_SET):
            if data.get("item:"+n,-1) > 0:
                stars[i] = data["item:"+n]
        if min(stars) >= 0:
            out["boot_stars"] = stars
    for prefix in ("drone", "lightning"):
        form, energy = prefix+"_form", prefix+"_energy"
        if form in data:
            out[form] = data[form]
            if prefix == "drone":
                out["twin_drone"] = data[form] == "雙生"
            if p[form] != data[form]:
                out[energy] = None
            if energy in data:
                out[energy] = data[energy]
        elif energy in data:
            # An unidentified form must not inherit a previous twin milestone.
            out[energy] = data[energy]
            out[form] = None
            if prefix == "drone":
                out["twin_drone"] = None
    pet = data.get("active")
    if pet:
        kind = "異世寵物" if pet in XENO else "普通輸出寵"
        name = pet if pet=="幽暗之靈" else "其他"
        previous = p["scan_inventory"].get("active") if p["pet_name"]=="其他" else p["pet_name"]
        if pet != previous or kind != p["pet_kind"]:
            out.update(pet_star=None, pet_gain=None, pet_target=None, pet_preview_matches=None,
                       pet_materials_ready=None, pet_skills_ready=None)
        out.update(pet_kind=kind, pet_name=name)
        if name=="幽暗之靈" and data.get("pet:"+pet, -1)>0:
            out["pet_star"] = data["pet:"+pet]
    changes = apply_fields(p,out)
    result = engine.invalidate_pet_verification(p,{**p, **changes})
    result["estimated_balances"] = [k for k in result["estimated_balances"] if k not in changes]
    return result


def readable(text):
    return re.sub(r"\bR(\d)", r"覺醒 \1 級", text).replace("SS鞋","冰霜戰靴").replace("SS 鞋","冰霜戰靴")


def advice(p):
    """Only make a pairing when its relevant equipment or ability has evidence."""
    inv = p["scan_inventory"]
    tips = []
    def add(title, text):
        tips.append((title,text))
    if p["mode"] == engine.MODES[3]:
        return [("區域行動", "此模式先按當季關卡選技能。不要為這一關重置局外裝備或花覺醒核心。")]
    drone = p["drone_red"] or p["twin_drone"]
    hero = p["survivor"]
    if p["mode"] == engine.MODES[1] and inv.get("hero:伊狑",-1)>=5 and hero!="伊狑":
        add("月礦可另測伊狑", "已有兩種異寵時，再試伊狑的雙寵切換。保留原主位，固定同一首領比較增益覆蓋和整場傷害。")
    if hero!="維納托" and inv.get("hero:維納托",-1)>=6 and (p["taloxa"] or 0)>=4 and drone:
        add("可試維納托主位", "維納托帶塔洛莎的連攜被動，配無人機觸發裂傷。先和現役隊伍試打，再決定是否換主位。")
    if hero=="維納托" and drone:
        if (p["taloxa"] or 0)>=4:
            add("維納托 ＋ 塔洛莎", "主位留維納托。連攜槽已開時，裝入塔洛莎的被動，讓無人機命中施加裂傷。先在同一首領驗證。")
        elif p["taloxa"] is not None:
            add("主位留維納托", f"塔洛莎距覺醒 4 級還差 {4-p['taloxa']} 級。到門檻且連攜槽已開，再換入裂傷被動。")
        else:
            add("維納托 ＋ 無人機", "補一張塔洛莎的覺醒頁。達 4 級且有空連攜槽，才把她的裂傷被動裝上。")
    if hero=="伊狑":
        add("伊狑的協同寵物", elaine_note(p))
    if inv.get("hero:哪吒",-1)>=6 and inv.get("hero:洛基",-1)>=4:
        add("哪吒 ＋ 洛基", "試著讓神火結束後接上餘燼。若接不上，先保留現役連攜。")
    if p["weapon"]=="雙絕槍":
        if p["weapon_e"]==0:
            add("雙絕槍", "先核對永恆神鑄第 1 階材料，開局進化成形後停手，先別連升。")
        elif p["weapon_e"] is not None:
            add("雙絕槍", "已有永恆神鑄開局效果。比較首次進化時間，別再為同一效果追加核心。")
        else:
            add("雙絕槍", "補神鑄詳情，確認永恆與虛空各幾階，再決定神器核心要放哪裡。")
    if p["neck"]=="破壞者徽記":
        add("破壞者徽記 ＋ 記憶編輯器", "先保留徽記，確認低血量時還缺暴擊率再補收藏。換項鍊時只比同一首領的成績。" if p["memory"]!=10 else "記憶編輯器已達紅 5，先保留徽記，改看科技和其他收藏缺口。")
    if p["neck"] in ("神罰項鍊","審判項鍊"):
        add("項鍊的狂怒時段", "已開永恆神鑄 1 階時，看升級技能觸發的狂怒是否覆蓋爆發期。短場開局損失補不回來才改試徽記。")
    if drone and p["dark_matter"] is not None:
        add("無人機 ＋ 暗物質傀儡", "看飛彈實際占比，黃 3、黃 5 是單發傷害節點。過了黃 5 再比其他收藏缺口。")
    if p["drone_form"]=="普通" and inv.get("item:水動推力腳蹼", -1)>0:
        add("普通無人機 ＋ 水動推力腳蹼", "黃 3 加單發傷害，黃 5 加飛彈數量。已到黃 5 時先看是否還缺暴擊率。")
    for name, group, worn in (("冰霜戰靴",SHOE_SET,p["ss_boots"]), ("雙絕槍",GUN_SET,p["weapon"]=="雙絕槍")):
        if worn and sum("item:"+n in inv for n in group)>=2:
            stars = [inv.get("item:"+n,-1) for n in group]
            if group==SHOE_SET and len(p["boot_stars"])==4:
                stars = p["boot_stars"]
            if group==GUN_SET and p["dark_matter"] is not None:
                stars[0] = p["dark_matter"]
            low = [n for n,v in zip(group,stars) if 0<=v<3]
            missing = [n for n,v in zip(group,stars) if v<0]
            add(name+"四件套", ("先補截圖確認" + "、".join(missing) if missing else
                                "還缺黃 3 的是"+"、".join(low) if low else "四件均到黃 3，先停手") +
                ("。冰甲要已啟用才有效。" if group==SHOE_SET else "。還要確認混沌融合技能已開。"))
    paired = threshold_advice(p)
    if paired:
        tips.extend(paired)
    else:
        for part in TECH_ROUTES:
            result = next_tech_effect(part, recorded_tech_energy(p, part))
            if result.get("target"):
                name = part.split("（")[0]
                add(name + f"再補 {result['gap']:,} 能量", f"距 {result['target']:,} 還差 {result['gap']:,}，該檔為{result['effect']}。先看換位預覽，別讓另一件掉檔。")
    pet = inv.get("active")
    if p["pet_name"]=="幽暗之靈":
        n = p["pet_star"]
        add("幽暗之靈", "先看覺醒星色，黃 4 才有收錄的易傷節點。" if n is None else
            "先到黃 4 開永夜冠冕，核對遊戲效果和材料後再升。" if n<4 else "已到黃 4。先驗證易傷覆蓋，不急著直衝紅 5。")
    elif p["pet_name"]=="其他" and pet in ("鷹鴿鴿","呱呱蛙","殼殼龜"):
        skill = {"鷹鴿鴿":"強力與穿透","呱呱蛙":"增幅","殼殼龜":"強壯"}[pet]
        add(pet+"的助戰", f"按普通寵舊版表先試已解鎖的{skill}，遊戲技能有差異就保留原隊。")
    elif p["pet_kind"]=="異世寵物" and pet in XENO:
        add(pet+"的助戰", "先查共鳴增幅與共鳴傷害。若隊伍無法施加異常狀態，先別裝對應增傷。")
    return tips

"""No real player data or remote services are used by these tests."""
from io import BytesIO

import pytest
from PIL import Image

import next_step as engine
from screenshot_reader import BadImage, decode, read_rows
from screenshot_facts import category, normalize, parse_rows, reconcile, CATEGORIES, catalog
from screenshot_plan import preview, default_reading, advice
from test_decision_ui import boot

def read(*lines):
    return parse_rows([(s, .98) for s in lines])

def defaults(pages, profile=None):
    return {k:default_reading(k,items,profile or {}) for k,items in reconcile(pages).items()}

def test_all_groups_and_saved_data_roundtrip():
    pages = [read("主位 维纳托 觉醒6级","塔洛莎 R4","特工覺醒核心 20","角色碎片 400"),
             read("雙生之槍","永恆神鑄 第1階","虛空神鑄2階","破壞者徽記","永虛戰甲","冰川戰靴"),
             read("記憶編輯器 黃2星", "暗物質傀 儡 紅1星", "世界末日报纸", "救世主的遗物"),
             read("雙生無人機", "諧振能量 2,100", "相位輔助器（雷電態）","能量 1600"),
             read("出戰寵物 幽暗之靈","黃三星"), read("毀滅戰甲")]
    data = defaults(pages)
    assert set(map(category,data))==set(CATEGORIES)
    assert data["item:世界末日報紙"] == -1
    p = preview({},data,engine.MODES[0])
    assert (p["survivor"],p["awakening"],p["taloxa"])==("維納托",6,4)
    assert p["weapon"]=="雙絕槍" and (p["weapon_e"],p["weapon_v"])==(1,2)
    assert p["memory"]==2 and p["dark_matter"]==6 and p["pet_star"]==3
    assert p["drone_energy"]==2100 and p["lightning_energy"]==1600 and p["twin_drone"]
    assert p["scan_inventory"]["armor"]=="永虛戰甲"
    assert p["scan_inventory"]["mount:毀滅戰甲"] == -1
    assert engine.import_profile(engine.export_profile(p).encode())==p
    assert any("裂傷" in body for _,body in advice(p))
    assert any("1,650" in body for _,body in advice(p))
    assert any("黃 4" in body for _,body in advice(p))
    assert "還差 150" in engine.recommend(p)["primary"]["gap"]

def test_names_survive_script_conversion_and_unknown_player_text_is_not_retained():
    for name in catalog():
        assert normalize(name)==name
    assert not read("玩家編號 123446","密碼測試","1234","LV.80","升級後 維納托覺醒7","覺醒核心 5萬",
                    "獎勵 神器核心 500", "暗物質傀儡碎片","金幣 25000", "無人機傷害 1500")
    assert defaults([read("伊羚 等級120","幽冥之魂")])["hero:伊狑"]==-1
    assert defaults([read("哪吒覺醒6", "洛基覺醒4")]).get("main") is None
    assert defaults([read("雙絕槍", "升級預覽", "永恆神鑄2階")]).get("weapon_e") is None

def test_no_silent_conflict_resolution_or_low_confidence_levels():
    weapon_candidates = reconcile([read("創星破滅", "破滅新生")])
    assert "雙絕槍" in weapon_candidates["weapon"] and default_reading("weapon",weapon_candidates["weapon"],{}) is None
    pages=[read("主位 維納托 覺醒6級","特工覺醒核心0"), read("維納托 覺醒7級","覺醒核心30")]
    data=defaults(pages+[pages[0]])
    assert data["hero:維納托"] is None and data["awakening_cores"] is None
    assert defaults([read("維納托覺醒6","塔洛莎覺醒4")])["main"] is None
    assert defaults([read("伊狑覺醒5")],{"survivor":"維納托"})["main"] is None
    assert defaults([parse_rows([("記憶編輯器 黃3",.7)])])["item:記憶編輯器"] is None
    assert defaults([read("覺醒核心0")])["awakening_cores"]==0
    assert defaults([read("維納托"),read("覺醒6級")])["hero:維納托"]==-1

def test_changed_target_drops_stale_readiness_not_other_resources():
    before={"survivor":"維納托","awakening":7,"s_shards":600,"quantum_ready":True,
            "weapon":"雙絕槍","weapon_e":4,"weapon_v":3,"gear_materials_ready":True,
            "pet_kind":"異世寵物","pet_name":"幽暗之靈","pet_star":4,"pet_skills_ready":True,
            "pet_materials_ready":True, "relic_cores":23, "lightning_form":"普通","lightning_energy":1600}
    data=defaults([read("主位 伊狑","苦無","出戰 鷹鴿鴿","雙生雷電")])
    p=preview(before,data,engine.MODES[1])
    assert before["awakening"]==7 and p["relic_cores"]==23 and p["mode"]==engine.MODES[1]
    assert all(p[k] is None for k in ("awakening","s_shards","quantum_ready","weapon_e","weapon_v",
                                      "gear_materials_ready","pet_star","pet_skills_ready","pet_materials_ready","lightning_energy"))
    assert not any("1,650" in t for _,t in advice(p))
    assert "局外" in advice({**p,"mode":engine.MODES[3]})[0][1]


def test_name_alone_preserves_current_lineup_and_is_not_preselected_even_on_first_visit():
    pages = [read("楊大師 覺醒5"), read("幽暗之靈 黃三星")]
    data = defaults(pages)
    assert data["main"] is None and data["active"] is None
    assert data["hero:楊大師"] == 5 and data["pet:幽暗之靈"] == 3
    before = {"survivor":"維納托", "awakening":6, "pet_name":"其他", "pet_kind":"普通輸出寵"}
    p = preview(before, defaults(pages,before), engine.MODES[0])
    assert (p["survivor"],p["awakening"],p["pet_name"],p["pet_kind"]) == ("維納托",6,"其他","普通輸出寵")
    assert defaults([read("出戰寵物 柴犬"),*pages])["active"] == "柴犬"
    assert defaults([read("主位特工 楊大師"),*pages])["main"] == "楊大師"
    assert defaults([read("非主位特工 楊大師","未出戰 柴犬")])["main"] is None
    assert defaults([read("設為出戰 柴犬")])["active"] is None


def test_previous_armor_error_is_migrated_on_import_without_inventing_a_slot():
    import json
    from screenshot_facts import MOUNTS, choices
    old = {"armor":"毀滅戰甲","weapon":"苦無","item:暗物質傀儡":3}
    backup = json.dumps({"schema":1,"profile":{"scan_inventory":old,"relic_cores":13}}).encode()
    p = engine.import_profile(backup)
    assert p["relic_cores"] == 13
    assert p["scan_inventory"] == {"mount:毀滅戰甲":-1,"weapon":"苦無","item:暗物質傀儡":3}
    assert engine.import_profile(engine.export_profile(p).encode()) == p
    assert "毀滅戰甲" not in choices("armor")
    assert not read("毀滅戰甲碎片", "未解鎖 毀滅戰甲")
    for name in MOUNTS:
        assert read(name) == [("mount:"+name,-1,.98)]
        assert category("mount:"+name) == "載具"
    for invalid in ({"armor":"其他載具"},{"mount:毀滅戰甲":5},{"unknown_energy":10}):
        with pytest.raises(ValueError):
            engine.clean_profile({"scan_inventory":{**old, **invalid}})

def test_unknown_technology_is_not_applied_as_twin_and_set_needs_four_items():
    data=defaults([read("雷電諧振能量1600","冰霜戰靴","複製寶鏡黃2","夢境拼圖紅1")])
    p=preview({},data,engine.MODES[1])
    assert p["lightning_form"] is None and p["boot_stars"]==[]
    assert not any("1,650" in t for _,t in advice(p))
    updated=preview(p,defaults([read("賽博圖騰柱黃3","基因編輯器黃5")]),p["mode"])
    assert updated["boot_stars"]==[3,2,6,5]
    with pytest.raises(ValueError):
        engine.clean_profile({"scan_inventory":{"item:陌生內容":5}})
    with pytest.raises(ValueError):
        engine.clean_profile({"scan_inventory":{"hero:伊狑":True}})

def test_raster_guard_and_position_order():
    import numpy as np
    from types import SimpleNamespace
    with pytest.raises(BadImage):
        decode(b"not an image")
    with pytest.raises(BadImage):
        decode(b"")
    buf=BytesIO()
    Image.new("RGB",(420,250)).save(buf,format="PNG")
    frame=decode(buf.getvalue())
    boxes=np.array([[[160,22],[290,56]],[[20,20],[145,55]],[[20,100],[310,135]]])
    rows=read_rows(frame, SimpleNamespace(boxes=boxes,txts=["覺醒6","維納托","神秘文字"],scores=[.95,.99,.2]))
    assert rows==[("維納托 覺醒6",.95)]

def test_upload_is_session_local_cached_and_applies_only_after_click(monkeypatch):
    import screenshot_ui as ui
    calls=[]
    def fake(data):
        calls.append(len(data))
        return read("主位維納托 覺醒6","覺醒核心20","角色碎片400","雙生雷電能量1600")
    monkeypatch.setattr(ui,"recognize",fake)
    a=boot("攻略首頁")
    a.button(key="launch_scan").click().run()
    a.file_uploader[0].upload("sample.png",b"sample","image/png").run()
    assert not a.exception and "player_profile" not in a.session_state
    a.radio(key="scan_mode").set_value(engine.MODES[1]).run()
    assert calls==[6]
    assert "player_profile" not in boot("攻略首頁").session_state
    a.button(key="scan_apply").click().run()
    assert not a.exception and "scan_results" not in a.session_state
    p=a.session_state["player_profile"]
    assert p["survivor"]=="維納托" and p["awakening_cores"]==20 and p["mode"]==engine.MODES[1]
    assert a.radio(key="主導覽").value=="下一步"


def test_unmarked_roles_and_unknown_costs_do_not_prompt_a_spend(monkeypatch):
    import screenshot_ui as ui
    from test_decision_ui import by_label
    monkeypatch.setattr(ui, "recognize", lambda _: read(
        "毀滅戰甲", "永虛戰甲", "楊大師 覺醒5", "柴犬 黃3星",
        "雙生無人機 諧振能量3000", "雙生雷電 諧振能量1600", "暗物質傀儡 黃3星"))
    app = boot("攻略首頁")
    app.button(key="launch_scan").click().run()
    app.file_uploader[0].upload("synthetic.png", b"sample", "image/png").run()
    assert not app.exception
    assert by_label(app.selectbox, "主位特工").value is None
    assert by_label(app.selectbox, "出戰寵物").value is None
    assert any("先核對材料，再決定是否升級" in m.value for m in app.markdown)
    assert any("先預覽雷電" in m.value and "1,650" in m.value for m in app.markdown)
    assert "player_profile" not in app.session_state
    by_label(app.selectbox, "主位特工").set_value("楊大師").run()
    app.button(key="scan_apply").click().run()
    profile = app.session_state["player_profile"]
    assert profile["survivor"] == "楊大師" and profile["awakening"] == 5
    assert profile["pet_name"] is None
    assert profile["scan_inventory"]["armor"] == "永虛戰甲"
    assert profile["scan_inventory"]["mount:毀滅戰甲"] == -1

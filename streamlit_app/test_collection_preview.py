"""Synthetic profiles only. Do not infer star levels, equipment or costs."""
from copy import deepcopy

import pytest

import collection_preview as cards
import next_step as engine
from data_engine import load_collectible_catalog
from screenshot_facts import SHOE_SET, GUN_SET
from test_decision_ui import boot, by_label


def test_catalog_and_guide_share_only_supported_names():
    catalog = load_collectible_catalog()
    assert len(cards.SUPPORTED) == 16
    assert cards.SUPPORTED <= {x["name"] for x in catalog}
    assert cards.EFFECTS["便攜式機甲箱"] == {8: "暴擊率＋5%"}
    assert cards.matching_item(catalog, "攜帶式機甲箱")["id"] == 208
    assert cards.matching_item(catalog, "超人類藥片")["id"] == 117
    for name in cards.SUPPORTED:
        assert cards.preview(name, {}, None)["target"] is None
        assert cards.preview(name, {}, 10)["target"] is None
        assert cards.preview(name, {}, 10)["cost"] == ""
    assert not cards.preview("失重奇點", {}, 1)["effects"]


@pytest.mark.parametrize("name,current,target,effect", [
    ("暗物質傀儡", 0, 3, "單發傷害＋5%"),
    ("暗物質傀儡", 3, 5, "單發傷害＋10%"),
    ("記憶編輯器", 5, 8, "暴擊傷害"),
    ("水動推力腳蹼", 4, 5, "飛彈數量"),
    ("火元素之珠", 2, 3, "技能傷害＋10%"),
    ("克萊因瓶", 7, 8, "暴擊率＋5%"),
])
def test_next_documented_breakpoint_only(name,current,target,effect):
    card = cards.preview(name, {}, current)
    assert card["target"] == target and effect in card["effects"][target]
    assert not card["cost"]


def test_trial_does_not_reuse_an_old_quote_or_claim_set_completion():
    p = {"drone_red": True, "dark_matter": 3, "red_boxes": 5,
         "scan_inventory": {"item:" + name: 3 for name in GUN_SET[1:3]}}
    key = engine.recommend(p,"傳奇收藏自選")["primary"]["quote_key"]
    p["step_quotes"] = {key: {"cost": 8, "materials_ready": True}}
    saved = deepcopy(p)
    actual = cards.preview("暗物質傀儡", p, 3)
    assert "還差 3" in actual["cost"] and actual["set"]["count"] == 3
    assert "星級待確認　預言塔羅牌" in actual["set"]["notes"]
    trial = cards.preview("暗物質傀儡", p, 2)
    assert not trial["cost"] and trial["set"]["count"] == 2
    assert p == saved


def test_wrong_gear_and_manual_overrides():
    p = {"boot_stars": [3,3,3,2], "ss_boots": False, "neck":"永恆項鍊",
         "scan_inventory": {"item:"+SHOE_SET[-1]: 6, "item:克萊因瓶": -1}}
    assert cards.saved_star(p, SHOE_SET[-1]) == 2
    assert cards.saved_star(p, "克萊因瓶") is None
    trial = cards.preview(SHOE_SET[-1], p, 3)
    assert trial["set"]["count"] == 4 and any("冰甲未生效" in s for s in trial["set"]["notes"])
    assert "先跳過" in cards.preview("記憶編輯器", p, 2)["condition"]


def test_search_uses_current_stars_and_never_writes_trial_to_profile():
    app = boot("攻略首頁")
    profile = {"dark_matter": 3, "drone_red": True}
    app.session_state["player_profile"] = deepcopy(profile)
    by_label(app.text_input, "搜尋攻略").set_value("暗物質傀儡").run()
    assert by_label(app.selectbox, "目前星級（僅試算）").value == 3
    assert any("下一個收錄效果　黃5" in m.value for m in app.markdown)
    by_label(app.selectbox, "目前星級（僅試算）").set_value(7).run()
    assert any("下一個收錄效果　紅3" in m.value for m in app.markdown)
    assert not app.exception and app.session_state["player_profile"] == profile
    by_label(app.button, "查完整收藏圖鑑").click().run()
    assert not app.exception and by_label(app.text_input, "搜尋收藏品").value == "暗物質傀儡"
    assert by_label(app.selectbox, "目前星級（僅試算）").value == 3


def test_catalog_quick_pick_unknown_star_and_unsupported_item():
    app = boot("資料庫")
    app.button(key="index_catalog").click().run()
    by_label(app.selectbox, "快速查升星效果").set_value("超人類藥片").run()
    assert by_label(app.selectbox, "目前星級（僅試算）").value is None
    by_label(app.text_input, "搜尋收藏品").set_value("294").run()
    assert not app.exception and not any(s.label == "目前星級（僅試算）" for s in app.selectbox)
    assert any("尚無站內核對過" in c.value for c in app.caption)

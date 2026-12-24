"""End-to-end paths through the mode selector, planner, articles and search."""
from copy import deepcopy

import pytest

import battle_plan as battle
import guide_content as content
from guide_chat import answer
from quick_start import parse_snapshot
from quick_ui import check_rows
from next_step import recommend
from test_decision_ui import boot, by_label


@pytest.mark.parametrize("mode", battle.MODES)
def test_all_tactics_have_dated_or_method_guides_and_are_searchable(mode):
    label = battle.LABELS[mode]
    hits = content.search_guides(content.GUIDES, label + "怎麼配")
    assert [g["slug"] for g in hits] == list(dict.fromkeys(t.slug for t in battle.TACTICS[mode]))
    for item in battle.TACTICS[mode]:
        guide = content.get_guide(item.slug, content.GUIDES)
        assert guide and (guide["checked"] or item.slug == "boss-testing")
        result = answer(label + item.issue)
        assert result["slug"] == item.slug and item.stop in result["message"]
        assert answer("何時停", result["context"])["message"] == item.stop
    assert not battle.matching_tactics(label + "配裝不存在的物品")


def test_new_player_can_explore_then_apply_mode_and_return_to_same_issue():
    a = boot("攻略首頁")
    a.radio(key="battle_mode").set_value("遠征／月礦首領").run()
    a.radio(key="battle_issue").set_value("神火接力").run()
    assert "player_profile" not in a.session_state
    a.button(key="battle_read").click().run()
    assert a.session_state["article_slug"] == "divine-fire-team"
    by_label(a.button, "← 攻略首頁").click().run()
    assert a.radio(key="battle_issue").value == "神火接力"
    a.radio(key="battle_issue").set_value("雙寵搭配").run()
    a.button(key="start_upgrade").click().run()
    assert a.selectbox(key="setup_mode").value == "遠征／月礦首領"
    a.selectbox(key="setup_survivor").set_value("伊狑")
    a.selectbox(key="setup_awakening").set_value(5)
    by_label(a.button, "建立我的升級路線").click().run()
    assert not a.exception and a.button(key="answer_pet_0")
    assert any("紅 1" in x.value for x in a.info)
    a.button(key="check_elaine").click().run()
    assert a.number_input(key="elaine_limit_r").value == 5


def test_reorder_requires_click_and_keeps_inventory():
    a = boot("攻略首頁")
    original = {"survivor":"維納托","awakening":6,"awakening_cores":20,"mode":"末世迴響"}
    a.session_state["player_profile"] = deepcopy(original)
    a.run()
    a.radio(key="battle_mode").set_value("主線推關").run()
    assert a.session_state["player_profile"] == original
    a.button(key="start_upgrade").click().run()
    saved = a.session_state["player_profile"]
    assert saved["growth_focus"] == "生存不足" and saved["mode"] == "主線推關"
    assert saved["awakening_cores"] == 20 and saved["s_shards"] is None and not a.exception


def test_route_costs_keep_unknown_and_zero_distinct():
    data = {"survivor":"維納托","awakening":6,"awakening_cores":0}
    html = check_rows(recommend(data)["primary"])
    assert "還差 30" in html and "需 550" in html and "庫存未填" in html
    assert parse_snapshot("伊羚覺醒5")["fields"]["survivor"] == "伊狑"


def test_step_form_exposes_remaining_check_after_numeric_stock_is_updated():
    a = boot("下一步")
    a.session_state["player_profile"] = {"survivor": "維納托", "awakening": 6}
    a.run()
    by_label(a.number_input, "現有覺醒核心").set_value(20)
    by_label(a.number_input, "可用於主位的S特工碎片").set_value(400)
    by_label(a.button, "更新這一步的材料").click().run()
    card = next(m.value for m in a.markdown if 'class="stock-review"' in m.value)
    assert "還差 10" in card and "還差 150" in card and "尚未核對" in card
    assert any("請確認量子碎片" in note.value for note in a.caption)
    assert not a.exception


def test_support_preview_counts_crossed_thresholds_and_never_writes_profile():
    drone, bolt = battle.TECH_ROUTES
    report = battle.transfer_report({drone:(2100,2099), bolt:(1600,1650)})
    assert len(report["losses"]) == len(report["gains"]) == 1
    assert "2,100" in report["losses"][0] and "1,650" in report["gains"][0]
    assert "差 1" in report["pending"][0]
    assert not battle.transfer_report({drone:(2101,2100)})["losses"]
    assert len(battle.transfer_report({bolt:(0,600)})["gains"]) == 3
    with pytest.raises(ValueError):
        battle.transfer_report({drone:(None,100)})
    a = boot("攻略首頁")
    a.button(key="read_twin-tech-milestones").click().run()
    assert a.toggle(key="transfer_enabled").value
    for i, (old, new) in enumerate(((2100,2099), (1600,1650))):
        a.number_input(key=f"transfer_old_{i}_None").set_value(old)
        a.number_input(key=f"transfer_new_{i}_None").set_value(new)
    a.run()
    assert any("失去" in m.value and "2,100" in m.value for m in a.warning)
    assert any("新增" in m.value and "1,650" in m.value for m in a.success)
    assert "player_profile" not in a.session_state and not a.exception


def test_event_progress_survives_reading_guide(monkeypatch):
    from datetime import datetime
    import activity_status
    import importlib
    import live_events
    reload_module = importlib.reload
    phase = activity_status.event_phase
    stamp = datetime.fromisoformat("2026-12-25T12:00:00+08:00")
    monkeypatch.setattr(importlib, "reload", lambda m: m if m is activity_status else reload_module(m))
    monkeypatch.setattr(live_events, "unlisted_cards", lambda *args: [])
    monkeypatch.setattr(activity_status, "event_phase", lambda model, now=None: phase(model, stamp))
    a = boot("活動")
    a.toggle(key="christmas26_shop").set_value(True).run()
    a.number_input(key="christmas26_trees").set_value(4000).run()
    by_label(a.button, "查本期完整重點 →").click().run()
    by_label(a.button, "← 活動步驟").click().run()
    assert a.number_input(key="christmas26_trees").value == 4000 and not a.exception

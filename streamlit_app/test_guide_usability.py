from datetime import datetime

import pytest
import guide_content as content
from data_engine import assess_event_plan, EVENT_PLAYBOOKS
from guide_ui import preview
from test_decision_ui import boot, by_label


@pytest.mark.parametrize("query,expected", [
    ("黃收藏品要怎麼升級", "epic-collectibles"),
    ("自訂典藏館該怎麼升級", "collection-hall"),
    ("自訂收藏館要升級嗎", "collection-hall"),
    ("角色升完先升收藏還是寵物", "upgrade-roadmap"),
    ("角色升完，接著升什麼", "upgrade-roadmap"),
    ("金R3要重置換成楊大師嗎", "link-passives"),
    ("維納托 R6、塔洛莎 R4、楊大師 R1 之後的下一步", "survivor-awakening"),
    ("所有特工都要升到一般6星嗎？還是5星就好", "survivor-stars"),
    ("暗物質魁儡黃5星", "collectible-breakpoints"),
    ("我現在是金R3, 要重置換成楊大師嗎", "link-passives"),
    ("我要先升什麼", "upgrade-roadmap"),
    ("收藏品和寵物哪個先升", "upgrade-roadmap"),
    ("我現在維納托覺醒6", "survivor-awakening"),
    ("忍者龜要升到覺醒一星嗎", "divine-fire-team"),
    ("協同作戰帶誰", "synergy-vs-link"),
    ("幽暗之靈要升到幾星", "umbral-soul"),
])
def test_question_ranking(query, expected):
    assert content.search_guides(content.GUIDES,query)[0]["slug"] == expected


@pytest.mark.parametrize("time,slug,state", [
    ("2026-12-09T16:00:00+08:00","fashion-show-preview","exchange"),
    ("2026-12-10T00:00:00+08:00","kite-flyer-board-2026","active"),
    ("2026-12-15T00:00:00+08:00","button-party-2026","upcoming"),
    ("2026-12-16T00:00:00+08:00","button-party-2026","active"),
    ("2026-12-21T00:00:00+08:00","button-party-2026","exchange"),
    ("2026-12-22T00:00:00+08:00","christmas-lucky-2026","active"),
    ("2026-12-26T23:59:59+08:00","christmas-lucky-2026","active"),
    ("2026-12-27T00:00:00+08:00","christmas-lucky-2026","exchange"),
    ("2026-12-27T23:59:59+08:00","christmas-lucky-2026","exchange"),
    ("2026-12-28T00:00:00+08:00","winter-fishing-2026","active"),
    ("2027-01-01T23:59:59+08:00","winter-fishing-2026","active"),
    ("2027-01-02T00:00:00+08:00","winter-fishing-2026","exchange"),
    ("2027-01-02T23:59:59+08:00","winter-fishing-2026","exchange"),
    ("2027-01-03T00:00:00+08:00","event-budget",None),
])
def test_current_lookup_uses_activity_clock(time,slug,state):
    now = datetime.fromisoformat(time)
    guides = content.dated_guides(content.GUIDES, now)
    for query in ("本期活動","這期活動怎麼玩","新活動","現在活動怎麼做"):
        guide = content.search_guides(guides,query,now=now)[0]
        assert guide["slug"] == slug and guide.get("phase",{}).get("state") == state
        assert not content.search_guides(guides,query,"收藏典藏",now=now)
    flower = content.get_guide("flower-workshop",guides)
    assert flower["status"]=="原期已結束" and "歷史" in preview(flower)[0]
    assert "進行中" not in str(preview(flower))


@pytest.mark.parametrize("stars,spent,left,draws,unlock,gap", [
    (None, None, None, None, None, None), (3, None, None, 8, None, None),
    (2, 199, 15, 0, 1, 0), (3, 200, 14, 8, 0, 1),
    (4, 200, 15, 10, 0, 0), (5, 201, 0, 12, 0, 15),
])
def test_christmas_draws(stars, spent, left, draws, unlock, gap):
    from data_engine import christmas_draws, match_event_playbook
    assert match_event_playbook("聖誕好禮，幸運加倍！")["official_event_id"] == "6848920481"
    assert christmas_draws(stars, spent, left) == {
        "draws": draws, "unlock_gap": unlock, "direct_gap": gap,
    }


@pytest.mark.parametrize("spent,balance,opened,target,gap,stop,after_max", [
    (400, 64, 0, 825, 361, 400, 0),
    (800, 14, 399, 825, 11, 400, 0),
    (990, 8, 520, 1000, 2, 540, 0),
    (990, 13, 520, 1000, 0, 520, 0),
    (990, 14, 520, 1000, 0, 520, 0),
    (1100, 26, 600, 1200, 74, None, 74),
    (1100, 31, 600, 1200, 69, None, 69),
    (1100, 32, 600, 1200, 68, None, 68),
    (1200, 0, 620, 1200, 0, 620, 0),
])
def test_christmas_chest_rewards_are_counted_once(spent, balance, opened, target, gap, stop, after_max):
    from data_engine import christmas_target
    assert christmas_target(spent, balance, opened, target) == {
        "gap": gap, "stop": stop, "after_max": after_max, "gems": gap * 80,
    }


def test_christmas_shop_coupons_and_aliases():
    from data_engine import CHRISTMAS_SHOP, match_event_playbook
    for term in ("冬季幸運加倍", "超值助力券", "超值折價券"):
        assert match_event_playbook(term)["guide_slug"] == "christmas-lucky-2026"
    materials = sum(price * limit for name, (price, limit) in CHRISTMAS_SHOP.items()
                    if name in ("矩陣能量", "異寵化形碎片自選包", "神火特工萬用碎片"))
    assert materials == 73500
    assert CHRISTMAS_SHOP["超值助力券"] == (3400, 15)
    assert materials + 15 * CHRISTMAS_SHOP["超值助力券"][0] == 124500
    assert CHRISTMAS_SHOP["超值折價券"] == (550, 60)


def test_unknown_words_never_trigger_a_current_event():
    assert not content.search_guides(content.GUIDES,"本期活動不存在的獎勵94444")
    assert not content.search_guides(content.GUIDES,"黃收藏品要怎麼升級不存在的效果")


@pytest.mark.parametrize("query,gap", [("雙生雷電1900", "差 650"), ("無人機3000","差 1,500"), ("雷電1600", "差 50")])
def test_tech_reading_preview(query, gap):
    g=content.search_guides(content.GUIDES,query)[0]
    answer, note = preview(g,query)
    assert gap in answer and "普通配件不適用" in note
    assert not content.tech_query("普通"+query)
    assert not content.tech_query(query+"未知詞")


def test_tech_lookup_carries_scenario_without_overwriting_account():
    app=boot("攻略首頁")
    by_label(app.text_input,"搜尋攻略").set_value("雙生雷電1900").run()
    app.button(key="home_search_twin-tech-milestones").click().run()
    assert any('class="guide-verdict"' in m.value and "差 650" in m.value for m in app.markdown)
    assert 'player_profile' not in app.session_state


def test_no_gem_advice_with_free_only_or_absent_valuation():
    args=dict(current_progress=219,days_remaining=0,free_progress_per_day=0,target_progress=220,
              progress_per_paid_action=1,gems_per_paid_action=200,gems_owned=500000)
    free=assess_event_plan(**args,spending_style="無課／只用免費資源",target_reward={"gem_value":18000})
    assert free["gem_need"]==200 and "不補鑽" in free["verdict"]
    unknown=assess_event_plan(**args,spending_style="微課／可小補寶石",target_reward={})
    assert "先不補鑽" in unknown["verdict"]


def test_kite_milestones_match_the_article_table():
    model=next(m for m in EVENT_PLAYBOOKS if m["name"]=="風箏幸運棋")
    article=content.get_guide(model["guide_slug"],content.GUIDES)
    rows=next(s["rows"] for s in article["sections"] if s["title"]=="累計星數與獎勵")
    assert [n for n,_ in model["milestones"]] == [int(n) for n,_ in rows]
    for (_,reward),(_,source) in zip(model["milestones"],rows):
        assert reward.replace(" ","") in source


def test_search_to_comparison_no_inventory_or_role_required():
    app=boot("攻略首頁")
    by_label(app.text_input,"搜尋攻略").set_value("先升收藏還是寵物").run()
    app.button(key="compare_from_search").click().run()
    assert "player_profile" not in app.session_state
    app.button(key="start_focus").click().run()
    for label in ["沒有可直接放的","雙生無人機","黃3","幽暗之靈","已核對並裝好","黃3","用其他項鍊"]:
        by_label(app.button,label).click().run()
    p=app.session_state["player_profile"]
    assert p["survivor"] is None and p["weapon"] is None and p["red_boxes"] is None
    assert p["dark_matter"]==3 and p["pet_star"]==3 and not app.exception
    assert sum('class="compare-row"' in m.value for m in app.markdown)==2
    by_label(app.button,"效果一致，整段材料也已齊").click().run()
    assert any("幽暗之靈覺醒黃4" in m.value and "本次第一步" in m.value for m in app.markdown)
    app.button(key="undo_quick_answer").click().run()
    assert app.session_state["player_profile"]["pet_materials_ready"] is None
    app.button(key="exit_focus").click().run()
    assert app.button(key="answer_weapon_0")
    app.radio[0].set_value("攻略首頁").run()
    assert any("resume-line" in m.value and "暗物質傀儡升到黃5星" in m.value for m in app.markdown)


def test_guide_to_pet_questions_and_recent_history():
    app=boot("攻略首頁")
    app.button(key="home_umbral-soul").click().run()
    app.button(key="article_focus").click().run()
    app.button(key="start_focus").click().run()
    assert app.button(key="answer_pet_0") and not app.exception
    app.radio[0].set_value("攻略首頁").run()
    app.button(key="recent_umbral-soul").click().run()
    assert app.session_state["recent_guides"] == ["umbral-soul"]


def test_article_link_to_matching_table_and_restore_query():
    app=boot("攻略首頁")
    by_label(app.text_input,"搜尋攻略").set_value("暗物質黃5星").run()
    app.button(key="home_search_collectible-breakpoints").click().run()
    assert any('class="search-jump"' in m.value and '#guide-part-' in m.value for m in app.markdown)
    by_label(app.button,"← 搜尋結果").click().run()
    assert by_label(app.text_input,"搜尋攻略").value=="暗物質黃5星"


def freeze_activity(monkeypatch, stamp):
    import activity_status
    import live_events
    import importlib
    reload_module = importlib.reload
    phase = activity_status.event_phase
    def freeze_events(module):
        if module is activity_status:
            return module
        return reload_module(module)
    monkeypatch.setattr(importlib, "reload", freeze_events)
    monkeypatch.setattr(live_events, "unlisted_cards", lambda *args: [])
    monkeypatch.setattr(activity_status, "event_phase", lambda model, now=None: phase(model, datetime.fromisoformat(stamp)))


def test_winter_fishing_and_vehicle_answers():
    from data_engine import match_event_playbook
    from guide_chat import answer
    active = datetime.fromisoformat("2026-12-28T09:00:00+08:00")
    assert match_event_playbook("凜冬海域狂歡｜兌換")["official_event_id"] == "6847466788"
    assert match_event_playbook("金秋海岸狂歡")["name"] == "金秋海岸狂歡"
    assert "1月2日只兌換" in answer("釣魚怎麼玩？", now=active)["message"]
    assert "滿星先留同款碎片" in answer("載具滿星可以分解嗎？", now=active)["message"]
    exchange = answer("凜冬海域", now=datetime.fromisoformat("2027-01-02T10:00:00+08:00"))
    assert "只整理" in exchange["message"] and "領任務魚餌" not in exchange["message"]


@pytest.mark.parametrize("stamp", ["2026-12-28T12:00:00+08:00", "2027-01-02T12:00:00+08:00"])
def test_winter_shop_keeps_balances_separate(monkeypatch, stamp):
    freeze_activity(monkeypatch, stamp)
    app = boot("活動")
    assert not app.exception
    app.toggle(key="winter26_shop").set_value(True).run()
    for field, value in (("points_left", 340), ("points_price", 200), ("points_count", 2),
                         ("tokens_left", 8), ("tokens_price", 5)):
        app.number_input(key="winter26_" + field).set_value(value)
    app.run()
    result = " ".join(m.value for m in app.markdown)
    assert "釣魚積分還差 **60**" in result and "魚王之證剩 **3**" in result
    assert not app.exception and not any(t.key == "christmas26_shop" for t in app.toggle)


def test_active_kite_progress_and_article_return(monkeypatch):
    freeze_activity(monkeypatch, "2026-12-13T12:00:00+08:00")
    app=boot("活動")
    by_label(app.toggle,"只填星數，看各檔還差多少").set_value(True).run()
    by_label(app.number_input,"目前活動進度").set_value(203).run()
    assert any("差 17 星" in m.value for m in app.markdown)
    by_label(app.button,"查本期完整重點 →").click().run()
    by_label(app.button,"← 活動步驟").click().run()
    assert by_label(app.number_input,"目前活動進度").value==203
    by_label(app.toggle,"展開寶石成本試算").set_value(True).run()
    assert len(app.number_input)==7 and not app.exception
    assert any("220 星 · 神器核心自選箱" in m.value for m in app.caption)

from datetime import datetime, timezone

import guide_content
from guide_chat import SAMPLES, answer
from test_decision_ui import boot, by_label


def test_awaken_and_change_topic():
    hero = answer("維納托 R6，塔洛莎 R4")
    assert "550" in hero["message"] and "塔洛莎已到" in hero["message"]
    cost = answer("我有 20 顆覺醒核心", hero["context"])
    assert "還差 10 顆" in cost["message"]
    assert "核心已足" in answer("30核心", cost["context"])["message"]
    assert "還差 30" in answer("0核心", hero["context"])["message"]
    assert answer("連攜帶誰？", cost["context"])["slug"] == "link-passives"
    assert "R7" not in answer("20核心", answer("幽暗黃3")["context"])["message"]


def test_technology_confirms_form_and_allows_followups():
    a = answer("請問雷電 1,600，下一檔呢？")
    assert "若為" in a["message"] and "還差 50" in a["message"]
    assert "不能套用" in answer("是普通", a["context"])["message"]
    b = answer("是雙生", a["context"])
    assert "若為" not in b["message"]
    assert "2,550" in answer("下一檔呢？", b["context"])["message"]
    assert "1,900" in answer("那1900呢？", b["context"])["message"]
    assert "energy" not in answer("雷電還沒有1600")["context"]


def test_reverse_order_multiple_values_and_ambiguous_questions():
    cores = answer("我有20顆覺醒核心")
    assert "還差 10 顆" in answer("維納托 R6", cores["context"])["message"]
    party = answer("維納托 R6、塔洛莎 R4、楊大師 R1 之後的下一步")
    assert "以維納托為主位" in party["message"]
    ask = answer("還差多少", party["context"])
    assert "還差 10 顆" in answer("我有20顆", ask["context"])["message"]
    assert not answer("還差多少")["slug"]
    slots = answer("已開槽位6，持有紅收藏6，已擺入紅收藏4")
    assert "空槽" in slots["message"] and "自訂收藏館" in answer("怎麼操作", slots["context"])["message"]
    assert answer("想知道收藏品還是寵物先升")["context"]["compare"]
    assert "還差 50" in answer("我想問雷電1600還差多少")["message"]


def test_event_has_live_window_and_context():
    now = datetime(2026, 12, 13, tzinfo=timezone.utc)
    a = answer("本期活動怎麼玩？", now=now)
    assert "風箏幸運棋" in a["message"]
    assert "還差 17 星" in answer("203星", a["context"], now=now)["message"]
    stars = answer("目前活動有203星", now=now)
    assert "還差 17 星" in answer("還差多少", stars["context"], now=now)["message"]
    assert "還差 17 星" not in answer("203星", now=now)["message"]
    late = datetime(2040, 1, 1, tzinfo=timezone.utc)
    assert "還差 17 星" not in answer("203星", a["context"], now=late)["message"]
    assert "還差 17 星" not in answer("還差多少", stars["context"], now=late)["message"]


def test_answers_have_real_article_targets():
    for q in (
        *SAMPLES,
        "特工要升幾星？",
        "SS E3 到 E5",
        "暗物質魁儡黃三星",
        "幽暗之靈黃3",
        "收藏還是寵物先升？",
    ):
        a = answer(q)
        assert guide_content.get_guide(a["slug"], guide_content.GUIDES), q
        for follow in a["prompts"]:
            assert answer(follow, a["context"])["slug"], (q, follow)
    assert "13 顆" in answer("SS E3 到 E5")["message"]
    assert "黃5" in answer("暗物質黃3下一步")["message"]
    assert "黃4" in answer("幽暗之靈黃3")["message"]
    assert "沒有找到" in answer("不明物品xyz")["message"]


def test_actual_chat_input_history_return_and_privacy():
    a = boot("攻略首頁")
    profile = {"survivor": "維納托", "awakening": 6, "awakening_cores": 20}
    a.session_state["player_profile"] = profile.copy()
    a.button(key="ask_guide").click().run()
    by_label(a.button, "我該先升什麼？").click().run()
    assert "還差 10" in a.session_state["guide_turns"][-1]["message"]
    for q in ("維納托 R7", "我有 11 顆覺醒核心", "測試密碼不可顯示", "123456"):
        a.chat_input[0].set_value(q).run()
        assert not a.exception
    turns = a.session_state["guide_turns"]
    assert len(turns) == 3 and "還差 19 顆" in turns[-1]["message"]
    assert not a.query_params
    a.button(key="chat_read_survivor-awakening").click().run()
    assert not a.chat_input
    by_label(a.button, "← 回到對話").click().run()
    assert a.chat_input and a.session_state["guide_turns"] == turns
    a.button(key="clear_chat").click().run()
    assert "guide_turns" not in a.session_state
    assert a.session_state["player_profile"] == profile


def test_history_limit_switch_pages_and_separate_sessions():
    a = boot("活動")
    a.button(key="ask_guide").click().run()
    for i in range(9):
        a.chat_input[0].set_value(f"雙生雷電{1600 + i}").run()
    assert len(a.session_state["guide_turns"]) == 8
    assert a.session_state["guide_turns"][0]["question"] == "雙生雷電1601"
    a.radio(key="主導覽").set_value("攻略首頁").run()
    assert not a.exception and not a.chat_input
    a.button(key="ask_guide").click().run()
    assert a.session_state["guide_turns"][-1]["question"] == "雙生雷電1608"
    b = boot("攻略首頁")
    assert "guide_turns" not in b.session_state

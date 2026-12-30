"""Session-local route and profile navigation using synthetic values only."""
from copy import deepcopy

from decision_ui import PROFILE_SECTIONS
from test_decision_ui import boot, by_label


def test_save_and_continue_preserves_fields_and_advances_only_after_validating():
    app = boot("我的帳號")
    by_label(app.selectbox, "主位特工").set_value("維納托")
    by_label(app.number_input, "主位覺醒等級").set_value(6)
    by_label(app.number_input, "現有覺醒核心").set_value(0)
    by_label(app.button, "儲存並續填").click().run()
    assert not app.exception
    assert app.radio(key="主導覽").value == "我的帳號"
    assert app.radio(key="profile_section").value == "普通典藏館"
    saved = deepcopy(app.session_state["player_profile"])
    assert saved["awakening"] == 6 and saved["awakening_cores"] == 0 and saved["s_shards"] is None
    by_label(app.number_input, "全部已開槽位").set_value(2)
    by_label(app.number_input, "已放入普通槽位的紅收藏數").set_value(3)
    by_label(app.button, "儲存並續填").click().run()
    assert app.error and not app.exception
    assert app.radio(key="profile_section").value == "普通典藏館"
    assert app.session_state["player_profile"] == saved
    by_label(app.number_input, "已放入普通槽位的紅收藏數").set_value(1)
    by_label(app.button, "儲存並續填").click().run()
    assert app.radio(key="profile_section").value == "進階典藏館"
    assert app.session_state["player_profile"]["slots"] == 2
    by_label(app.text_input, "第一套預定放入的傳奇收藏星數（最多4件）").set_value("黃6")
    by_label(app.button, "儲存並續填").click().run()
    assert app.error and app.radio(key="profile_section").value == "進階典藏館"
    by_label(app.text_input, "第一套預定放入的傳奇收藏星數（最多4件）").set_value("黃5")
    for section in PROFILE_SECTIONS[3:]:
        by_label(app.button, "儲存並續填").click().run()
        assert not app.exception and app.radio(key="profile_section").value == section
    assert not any(b.label == "儲存並續填" for b in app.button)
    by_label(app.button, "儲存並重新排序").click().run()
    assert not app.exception and app.radio(key="主導覽").value == "下一步"
    result = app.session_state["player_profile"]
    assert (result["awakening"], result["awakening_cores"], result["slots"], result["stars1"]) == (6,0,2,[5])


def test_route_mode_and_scan_shortcuts_preserve_confirmed_data():
    app = boot()
    profile = {"survivor":"維納托", "awakening":6, "awakening_cores":0, "mode":"末世迴響",
               "scan_inventory":{"mount:毀滅戰甲":-1}, "dark_matter":3, "red_boxes":2,
               "estimated_balances":["red_boxes"]}
    app.session_state["player_profile"] = deepcopy(profile)
    app.run()
    for mode in ("新版區域行動", "主線推關", "末世迴響"):
        by_label(app.selectbox, "切換玩法").set_value(mode).run()
        assert not app.exception and app.radio(key="主導覽").value == "下一步"
        assert by_label(app.selectbox, "切換玩法").value == mode
        saved = app.session_state["player_profile"]
        assert saved["mode"] == mode
        assert all(saved[k] == v for k,v in profile.items() if k != "mode")
        if mode == "新版區域行動":
            assert app.button(key="zone_guide")
    app.button(key="launch_scan").click().run()
    assert app.session_state["scan_mode"] == "末世迴響" and app.file_uploader
    app.button(key="scan_exit").click().run()
    assert not app.exception and app.session_state["player_profile"] == saved
    assert app.radio(key="主導覽").value == "下一步"


def test_reopening_editor_after_route_change_does_not_restore_stale_mode_or_supply():
    app = boot("我的帳號")
    by_label(app.selectbox,"主位特工").set_value("維納托")
    by_label(app.number_input,"主位覺醒等級").set_value(6)
    by_label(app.number_input,"現有覺醒核心").set_value(2)
    by_label(app.button,"儲存並重新排序").click().run()
    by_label(app.number_input,"現有覺醒核心").set_value(24)
    by_label(app.button,"更新這一步的材料").click().run()
    by_label(app.selectbox,"切換玩法").set_value("新版區域行動").run()
    app.radio(key="主導覽").set_value("我的帳號").run()
    assert not app.exception and by_label(app.selectbox,"主要模式").value == "新版區域行動"
    assert by_label(app.number_input,"現有覺醒核心").value == 24
    by_label(app.button,"儲存並續填").click().run()
    assert app.session_state["player_profile"]["mode"] == "新版區域行動"
    assert app.session_state["player_profile"]["awakening_cores"] == 24

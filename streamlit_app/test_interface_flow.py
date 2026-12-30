"""Navigation and catalog regressions using synthetic, session-only state."""
from guide_ui import catalog_list_markup, table_markup
from test_decision_ui import boot, by_label


def test_bookmark_round_trip_search_recent_and_session_isolation():
    app = boot("攻略首頁")
    app.button(key="show_shelf").click().run()
    assert app.button(key="shelf_browse")
    app.button(key="ask_guide").click().run()
    assert app.session_state["guide_chat_open"] and not app.session_state["shelf_open"]
    app.button(key="ask_guide").click().run()
    app.text_input(key="home_guide_search").set_value("暗物質傀儡").run()
    app.button(key="home_search_collectible-breakpoints").click().run()
    app.button(key="article_mark").click().run()
    assert app.session_state["guide_bookmarks"] == ["collectible-breakpoints"]
    app.button(key="article_bottom_back").click().run()
    assert app.text_input(key="home_guide_search").value == "暗物質傀儡"
    app.button(key="show_shelf").click().run()
    assert not any(str(b.key).startswith("shelf_recent_") for b in app.button)
    app.button(key="shelf_saved_collectible-breakpoints").click().run()
    assert not app.session_state["shelf_open"] and app.button(key="article_mark").label == "已加書籤"
    app.button(key="article_mark").click().run()
    app.button(key="show_shelf").click().run()
    assert app.session_state["guide_bookmarks"] == [] and app.button(key="shelf_recent_collectible-breakpoints")
    assert not app.exception and "player_profile" not in app.session_state
    other = boot("攻略首頁")
    assert "guide_bookmarks" not in other.session_state and "recent_guides" not in other.session_state


def test_return_from_shelf_to_filtered_catalog_and_clear():
    app = boot("攻略首頁")
    app.button(key="launch_catalog").click().run()
    assert app.button(key="catalog_prev").disabled
    app.selectbox(key="catalog_quality").set_value("史詩").run()
    app.button(key="catalog_next").click().run()
    ids = list(app.dataframe[-1].value["編號"])
    assert app.selectbox(key="catalog_page").value == 2 and ids
    app.session_state["guide_bookmarks"] = ["collection-hall"]
    app.button(key="show_shelf").click().run()
    app.button(key="shelf_saved_collection-hall").click().run()
    by_label(app.button, "← 收藏圖鑑").click().run()
    assert app.selectbox(key="catalog_quality").value == "史詩"
    assert app.selectbox(key="catalog_page").value == 2 and list(app.dataframe[-1].value["編號"]) == ids
    app.selectbox(key="catalog_quality").set_value("全部").run()
    assert app.selectbox(key="catalog_page").value == 1
    app.text_input(key="catalog_query").set_value("294").run()
    assert list(app.dataframe[-1].value["編號"]) == [294]
    app.button(key="catalog_reset").click().run()
    assert app.text_input(key="catalog_query").value == "" and len(app.dataframe[-1].value) == 25
    app.button(key="catalog_index").click().run()
    assert not app.exception and app.selectbox(key="資料分類").value == "本站攻略"


def test_saved_route_and_screenshot_start_do_not_reset_profile():
    app = boot("攻略首頁")
    saved = {"survivor": "維納托", "mode": "末世迴響", "awakening": 6, "awakening_cores": 0}
    app.session_state["player_profile"] = saved.copy()
    app.run()
    app.button(key="saved_route").click().run()
    assert app.radio(key="主導覽").value == "下一步"
    app.button(key="show_shelf").click().run()
    app.button(key="launch_scan").click().run()
    assert app.button(key="show_shelf").disabled and not app.session_state["shelf_open"]
    app.button(key="scan_exit").click().run()
    assert not app.exception and app.session_state["player_profile"] == saved


def test_compact_tables_and_mobile_catalog_preserve_data_and_escape_labels():
    markup = table_markup(["能量", "效果"], [[1650, "傷害 < 10%"]])
    assert "short-keys" in markup and "1650" in markup and "&lt;" in markup
    assert "short-keys" not in table_markup(["項目", "效果"], [["過長的標題可以換行", 5]])
    link = catalog_list_markup([dict(id=1, name="<測試>", edition=1, edition_label="第1期",
                                     quality="史詩", image="https://example.org/i?a=1&b=2", link="https://example.org/")])
    assert "第1期" in link and "&lt;測試&gt;" in link and "a=1&amp;b=2" in link
    assert 'rel="noopener noreferrer"' in link and 'referrerpolicy="no-referrer"' in link

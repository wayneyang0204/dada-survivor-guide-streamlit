"""The scan review uses only synthetic names, quantities and local widget events."""
from types import SimpleNamespace

import streamlit as st

from screenshot_facts import parse_rows
from test_decision_ui import boot, by_label


def open_scan():
    app = boot("攻略首頁")
    return app.button(key="launch_scan").click().run()


def readings(*rows):
    return parse_rows([(text, .99) for text in rows])


def test_initial_help_and_private_upload_notice():
    app = open_scan()
    assert not app.exception and app.button(key="scan_reset").disabled
    assert any("先拍主位特工" in x.value for x in app.markdown)
    assert any("請先遮住玩家編號、聊天與付款資料" in x.value and "不另存原圖" in x.value
               for x in app.caption)
    assert any(e.label == "六類截圖怎麼拍" for e in app.expander)
    assert not any(b.key == "scan_apply" for b in app.button)


def test_append_keeps_manually_chosen_fields_but_new_conflicting_evidence_resets_only_that_field(monkeypatch):
    import screenshot_ui as ui
    batches = {b"first": readings("楊大師 覺醒5","柴犬"),
               b"next": readings("苦無"), b"another": readings("維納托 覺醒6")}
    files = []
    def append(tag):
        files.append(SimpleNamespace(file_id=tag, size=len(tag), getvalue=lambda: tag))

    # simulate the browser appending one file while preserving the original ID
    app = open_scan()
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: files)
    monkeypatch.setattr(ui, "recognize", batches.__getitem__)
    append(b"first")
    app.run()
    by_label(app.selectbox, "主位特工").set_value("楊大師")
    by_label(app.selectbox, "出戰寵物").set_value("柴犬").run()
    append(b"next")
    app.run()
    assert by_label(app.selectbox, "主位特工").value == "楊大師"
    assert by_label(app.selectbox, "出戰寵物").value == "柴犬"
    append(b"another")
    app.run()
    assert not app.exception
    assert by_label(app.selectbox, "主位特工").value is None
    assert by_label(app.selectbox, "出戰寵物").value == "柴犬"
    assert "player_profile" not in app.session_state
    assert any("略過 1 項" in m.value for m in app.markdown)


def test_summary_before_apply_and_cancel_do_not_mutate_old_configuration(monkeypatch):
    import screenshot_ui as ui
    monkeypatch.setattr(ui, "recognize", lambda _: readings("苦無", "覺醒核心 20"))
    app = open_scan()
    old = {"weapon": "雙絕槍", "scan_inventory": {"weapon":"雙絕槍"}}
    app.session_state["player_profile"] = old
    app.file_uploader[0].upload("example.png", b"mock", "image/png").run()
    by_label(app.selectbox, "武器").set_value("苦無").run()
    assert not app.exception
    assert any("雙絕槍 → 苦無" in m.value for m in app.markdown)
    assert any("新增 1 項 · 更新 1 項" in m.value for m in app.markdown)
    app.button(key="scan_exit").click().run()
    assert app.session_state["player_profile"] == old and "scan_bindings" not in app.session_state


def test_same_configuration_does_not_reset_profile_or_undo_history(monkeypatch):
    import screenshot_ui as ui
    monkeypatch.setattr(ui, "recognize", lambda _: readings("苦無"))
    app = open_scan()
    app.session_state["player_profile"] = {"weapon":"苦無","scan_inventory":{"weapon":"苦無"}}
    app.session_state["editor_revision"] = 9
    app.file_uploader[0].upload("example.png", b"mock", "image/png").run()
    assert app.button(key="scan_apply").label == "查看目前升級路線"
    app.button(key="scan_apply").click().run()
    assert not app.exception and app.radio(key="主導覽").value == "下一步"
    assert app.session_state["editor_revision"] == 9

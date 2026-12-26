"""Synthetic public posts and local UI only. No account, live code submission or personal data."""
import json
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from streamlit.testing.v1 import AppTest
from test_decision_ui import APP
import gift_codes as gifts

NOW = datetime(2026, 12, 25, 9, tzinfo=gifts.TW)
ROW = '<span class="dada-gift-date">2026/12/24</span><span class="code-text" id="code-1">SampleX26</span>'
IN_GAME = '<span class="dada-gift-date">2026/12/23</span><span class="code-text no-link">節日快樂！</span>'
FEED = ('<span class="tweet-date"><a href="/Survivor_ioJP/status/2136054296664055974#m">今日</a></span>'
        '<div class="tweet-content media-body" dir="auto">🎁ギフトコード：SampleX26\n'
        '⏰有効期間：～2027年1月1日00:59まで</div>')
MAG = ('<h2>All active Survivor.io codes</h2></p><ul><li><strong>SampleX26 -</strong> reward</li>'
       '<li><strong>majorsnow26&nbsp;-</strong> reward</li></ul><h3>Expired</h3>'
       '<ul><li>Expired123 - old</li></ul>')


def test_feeds_deduplicate_without_promoting_unverified_mirror():
    bodies = {gifts.NOTES_API: json.dumps([{"content": {"rendered": ROW + IN_GAME + ROW}}]),
              gifts.SOCIAL: FEED, gifts.MAGAZINE: MAG}
    result = gifts.discover(bodies.__getitem__)
    assert [len(items) for items in result["sources"].values()] == [1, 3, 2]
    rows = gifts.build_list(result["sources"], NOW)
    assert len(rows) == len({r["code"] for r in rows}) == 4
    item = next(r for r in rows if r["code"] == "SampleX26")
    assert item["group"] == "check" and item["note"] == "2026/12/31 23:59 截止"
    assert item["link"].startswith("https://x.com/Survivor_ioJP/status/")
    store = urlparse(item["url"])
    assert store.netloc == "store.habby.com" and store.path == "/game/3" and store.scheme == "https"
    assert parse_qs(store.query) == {"page": ["giftcode"], "giftcode": ["SampleX26"]}
    assert all(not r["url"] for r in rows if r["ingame"] or r["expired"])
    assert next(r for r in rows if r["code"] == "majorsnow26")["expired"]
    assert [s[0] for s in item["evidence"]] == ["日版公告轉載", "別說筆記", "口袋玩家"]
    assert "仍待官方核對" in item["decision"]


def embedded(**changes):
    return json.dumps(dict({
        "author_url": "https://x.com/Survivor_ioJP",
        "url": "https://x.com/Survivor_ioJP/status/2136054296664055974",
        "html": '<blockquote><p lang="ja">ギフトコード：SampleX26<br>有効期間：～2027年1月1日00:59まで</p></blockquote>',
    }, **changes))


def test_exact_official_code_and_expiry_promote_without_account_or_post_requests():
    responses = {gifts.NOTES_API: ROW, gifts.MAGAZINE: MAG, gifts.SOCIAL: FEED,
                 gifts.EMBED + "2136054296664055974": embedded()}
    result = gifts.discover(responses.__getitem__, now=NOW)
    row = next(r for r in gifts.build_list(result["sources"], NOW) if r["code"] == "SampleX26")
    assert row["group"] == "verified" and row["verified"]
    assert row["source"] == "日本官方公告" and not row["limits"]
    assert row["note"] == "2026/12/31 23:59 截止"
    later = gifts.build_list(result["sources"], datetime(2027, 1, 1, tzinfo=gifts.TW))
    assert all(r["group"] == "archive" and r["url"] is None for r in later)


@pytest.mark.parametrize("payload", [
    embedded(author_url="https://x.com/unknown"),
    embedded(url="https://x.com/Survivor_ioJP/status/2136054296664055971"),
    embedded(html="<p>ギフトコード：SampleX26 …</p>"),
    embedded().replace("SampleX26", "samplex26"),
    embedded().replace("00:59", "01:59"),
    embedded(html="<p>無効 ギフトコード：SampleX26 有効期間：～2027年1月1日00:59まで</p>"),
    "[]", "service temporarily unavailable"
])
def test_uncertain_evidence_stays_unverified(payload):
    candidate = next(gifts.parse_social(FEED))
    assert not gifts.confirm_post(candidate, lambda _: payload).verified


def test_verification_no_requests_for_expired_or_untrusted_targets():
    def forbidden(url):
        pytest.fail("unexpected request " + url)
    candidate = next(gifts.parse_social(FEED))
    assert not gifts.confirm_post(gifts.replace(candidate, link="https://invalid.example"), forbidden).verified
    def reader(url):
        if url.startswith(gifts.EMBED):
            forbidden(url)
        return FEED if url == gifts.SOCIAL else ROW
    gifts.discover(reader, now=candidate.end)


def test_earliest_deadline_first_and_no_reviving_past_deadlines():
    soon = gifts.Gift("Soon26", "日本官方公告", gifts.POST+"1", NOW, NOW + timedelta(minutes=5), verified=True)
    rows = gifts.build_list({"日版公告轉載": [soon], "別說筆記": list(gifts.parse_notes(ROW))}, NOW)
    assert [r["code"] for r in rows[:2]] == ["Soon26", gifts.CHRISTMAS_CODE]
    assert rows[2]["group"] == "check"
    assert rows[-1]["expired"]


def test_unknown_source_partial_outage_and_fallback():
    def read(url):
        if url == gifts.NOTES_API:
            return "[]"
        if url == gifts.NOTES:
            return ROW
        if url == gifts.SOCIAL:
            return "<html>changed</html>"
        raise TimeoutError
    feeds = gifts.discover(read)["sources"]
    assert feeds["別說筆記"][0].code == "SampleX26"
    assert feeds["日版公告轉載"] is feeds["口袋玩家"] is None
    assert [r["code"] for r in gifts.build_list(feeds, NOW) if r["group"] == "verified"] == [gifts.CHRISTMAS_CODE]


def test_untrusted_markup_and_case():
    assert not list(gifts.parse_social(FEED.replace("Survivor_ioJP", "unrelated")))
    assert not list(gifts.parse_social(FEED.replace("SampleX26", "SampleX26&url=x")))
    assert not list(gifts.parse_notes(ROW.replace("SampleX26", "Abc&lt;img&gt;")))
    assert not list(gifts.parse_notes(ROW.replace("SampleX26", "Foo&amp;id=12")))
    assert not list(gifts.parse_notes(ROW.replace("2026/12/24", "2026/12/32")))
    assert not list(gifts.parse_notes(IN_GAME.replace("2026/12/23", "常態活動")))
    rows = gifts.build_list({"別說筆記": list(gifts.parse_notes(ROW + ROW.lower()))}, NOW)
    assert {r["code"] for r in rows if r["group"] == "check"} == {"SampleX26", "samplex26"}


def test_dates_case_and_offline_expiry():
    first = gifts.REVIEWED[0]
    def active(when):
        return [r for r in gifts.build_list({}, when) if r["group"] == "verified"]
    assert not active(first.posted - timedelta(seconds=1))
    assert active(first.posted)[0]["code"] == first.code
    assert active(first.end - timedelta(microseconds=1))[0]["url"] == gifts.STORE + first.code
    assert not active(first.end)
    expired = gifts.build_list({"口袋玩家": list(gifts.parse_magazine(MAG.replace("SampleX26", first.code)))}, first.end)
    assert all(r["expired"] and not r["url"] for r in expired)
    with pytest.raises(ValueError):
        gifts.build_list({}, NOW.replace(tzinfo=None))


def test_archive_is_not_proof_of_expiry():
    leads = list(gifts.parse_notes(ROW.replace("2026/12/24", "2026/09/30")))
    item = next(r for r in gifts.build_list({"別說筆記": leads}, NOW) if r["code"] == "SampleX26")
    assert item["group"] == "archive" and not item["expired"] and item["url"]


def test_chat_links_to_gifts_and_keeps_sensitive_input_guard():
    from guide_chat import answer
    assert answer("所有的兌換碼可以自動抓取並幫我兌換嗎")["context"]["gifts"]
    assert not answer("兌換碼的驗證碼是什麼")["context"].get("gifts")
    assert "無法代為驗證" in answer("自動兌換")["message"]
    assert "確認已領，繼續" in answer("所有帳號可以批次兌換嗎")["message"]
    assert "連續兌換" in answer("自動兌換")["message"]
    assert "分開記錄" in answer("如何切換帳號？")["message"]
    assert "接收紀錄" in answer("換手機要怎麼做")["message"]
    assert not answer("新增帳號 0000123456")["context"].get("gifts")
    assert "沒有逐碼" in answer("別說筆記是哪裡找的資料？")["message"]


def test_transfer_helpers_only_loaded_on_full_gift_page():
    from gift_ui import panel_source
    full = panel_source()
    brief = panel_source(brief=True)
    assert "function showGiftTransfer(" in full and "function showGiftTransfer(" not in brief
    assert "export { DadaQR }" in full and "export { DadaQR }" not in brief
    assert full.endswith(brief)


def test_home_recovers_when_cloud_keeps_old_shortcuts(monkeypatch):
    import gift_ui
    import screenshot_ui
    monkeypatch.delattr(gift_ui, "open_handoff")
    monkeypatch.setattr(screenshot_ui, "launch", lambda: None)
    app = AppTest.from_file(APP, default_timeout=15).run()
    assert not app.exception
    assert app.button(key="launch_scan").label == "截圖配裝"
    app.button(key="launch_handoff").click().run()
    assert not app.exception and app.query_params["guide"] == ["gift-codes"]


@pytest.mark.parametrize("entry", ["home", "phone"])
def test_mobile_shortcut_opens_once_and_retains_home_navigation(entry, monkeypatch):
    import gift_ui
    monkeypatch.setattr(gift_ui, "recent", lambda: {"checked": NOW, "sources": {}})
    starts = []
    original = gift_ui.handoff_start
    def observe():
        starts.append(original())
        return starts[-1]
    monkeypatch.setattr(gift_ui, "handoff_start", observe)
    app = AppTest.from_file(APP, default_timeout=15)
    if entry == "phone":
        app.query_params["guide"] = "gift-codes"
        app.query_params["handoff"] = "receive"
    app.run()
    if entry == "home":
        app.button(key="launch_handoff").click().run()
    assert not app.exception
    assert starts == ["receive" if entry == "phone" else "auto"]
    assert app.query_params["guide"] == ["gift-codes"]
    assert "handoff" not in app.query_params
    app.button(key="gift_back").click().run()
    assert not app.exception and app.radio[0].value == "攻略首頁"
    app.button(key="launch_gifts").click().run()
    assert not app.exception and starts[-1] == ""


@pytest.mark.parametrize("route", ["home", "search", "activity", "direct"])
def test_open_gifts_offline_and_return(route, monkeypatch):
    import gift_ui
    monkeypatch.setattr(gift_ui, "recent", lambda: {"checked": NOW, "sources": {"別說筆記": [*gifts.parse_notes(ROW)]}})
    app = AppTest.from_file(APP, default_timeout=15)
    if route == "direct":
        app.query_params["guide"] = "gift-codes"
    elif route == "search":
        app.session_state["home_guide_search"] = "兌換碼"
    elif route == "activity":
        app.session_state["主導覽"] = "活動"
    app.run()
    if route != "direct":
        app.button(key="launch_gifts").click().run()
    assert not app.exception
    assert app.query_params["guide"] == ["gift-codes"]
    assert any("暫時無法核對" in w.value for w in app.warning)
    assert not app.text_input and not app.session_state.filtered_state.get("player_profile")
    app.button(key="gift_back").click().run()
    assert not app.exception
    assert "guide" not in app.query_params
    assert app.radio[0].value == ("活動" if route == "activity" else "攻略首頁")
    if route == "search":
        assert app.text_input(key="home_guide_search").value == "兌換碼"

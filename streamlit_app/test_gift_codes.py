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

"""No public requests or player data in these tests."""
from datetime import datetime, timedelta
import json
from streamlit.testing.v1 import AppTest

import data_engine
import gift_codes
import live_events
from test_decision_ui import APP
import weekly_sources as weekly

NOW = datetime(2026, 12, 27, 9, tzinfo=gift_codes.TW)
END = NOW + timedelta(days=1)
CODE = gift_codes.Gift("SampleX26", "別說筆記", gift_codes.NOTES, NOW, END)
POST = dict(title="聖誕幸運加倍（Christmas）", category="寵物系統", link="https://notalknote.xyz/test/",
            date="2026/12/26", excerpt="這是測試用的私人註記，開箱與無人機")
CARD = dict(id="1234", title="測試", starts_at=NOW.isoformat(), ends_at=END.isoformat(), url=live_events.BASE)


def feeds(now=NOW):
    return dict(checked=now, sources={"別說筆記": [CODE]})


def test_weekly_index_no_date_churn_and_clock_expiry(tmp_path, monkeypatch):
    path = tmp_path / "index.json"
    monkeypatch.setattr(gift_codes, "discover", feeds)
    monkeypatch.setattr(live_events, "discover", lambda: dict(state="ok", cards=[CARD]))
    monkeypatch.setattr(weekly, "fetch_source_posts", lambda: [POST])
    weekly.refresh(path)
    old = weekly.load(path)
    assert weekly.gift_result(old)["sources"]["別說筆記"] == [CODE]
    assert weekly.gift_result(old)["sources"]["日版公告轉載"] is None
    assert weekly.articles(old)[0]["title"] == "聖誕幸運加倍"
    assert weekly.articles(old)[0]["category"] == "活動攻略"
    assert "私人註記" not in json.dumps(old, ensure_ascii=False)
    later = feeds(NOW + timedelta(days=7))
    assert weekly.merge(old, later, dict(state="ok", cards=[CARD]), [POST]) == old
    source = weekly.gift_result(old)["sources"]
    row = next(r for r in gift_codes.build_list(source, END) if r["code"] == CODE.code)
    assert row["expired"] and not row["url"] and row["group"] == "archive"


def test_failures_and_partial_results_do_not_remove_valid_items():
    original = weekly.merge({}, feeds(), dict(state="ok", cards=[CARD]), [POST])
    outage = dict(checked=NOW, sources={"別說筆記": None})
    assert weekly.merge(original, outage, dict(state="unavailable", cards=[]), []) == original
    changed = weekly.merge(original, outage, dict(state="ok", cards=[dict(CARD, id="4567")]),
                           [dict(POST, link="https://example.org/"), dict(POST, link=POST["link"] + "two/")])
    assert [c["id"] for c in changed["events"]["cards"]] == ["4567", "1234"]
    assert len(weekly.articles(changed)) == 2
    assert changed["gifts"] == original["gifts"]


def test_only_schedule_local_refresh_at_upcoming_boundaries():
    exchange = dict(CARD, exchange_ends_at=(END + timedelta(hours=2)).isoformat())
    assert live_events.next_transition([], [CARD], NOW) == 86401
    assert live_events.next_transition([exchange], [], END) == 7201
    assert live_events.next_transition([], [CARD], END) is None


def test_pages_read_published_data_only(monkeypatch):
    calls = []
    def block(*args, **kwargs):
        calls.append(1)
        raise AssertionError("頁面不應連線查詢公開來源")
    for module in (data_engine, live_events, gift_codes):
        monkeypatch.setattr(module, "urlopen", block)
    for name, section in (("攻略首頁", None), ("活動", None), ("資料庫", "完整攻略庫"), ("資料庫", "最新文章")):
        app = AppTest.from_file(APP, default_timeout=15)
        app.session_state["主導覽"] = name
        if section:
            app.session_state["資料分類"] = section
        app.run()
        assert not app.exception
        if name == "攻略首頁":
            app.button(key="launch_gifts").click().run()
            assert not app.exception
            assert not any(b.key == "gift_refresh" for b in app.button)
        if section == "最新文章":
            assert any("每週一" in c.value for c in app.caption)
    assert not calls

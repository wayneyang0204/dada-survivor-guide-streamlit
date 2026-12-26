"""One editorial download per week. Rendering reads only the published index."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from http.client import HTTPException
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

import gift_codes as gifts
from data_engine import _freshness, classify_article, fetch_source_posts

INDEX = Path(__file__).with_name("weekly_sources.json")
SCHEDULE = "每週一上午 9 點查核"


def load(path=INDEX):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def gift_result(index=None):
    entry = (load() if index is None else index).get("gifts", {})
    result = {}
    for name, _, _ in gifts.FEEDS:
        rows = entry.get("sources", {}).get(name)
        if rows is None:
            result[name] = None
            continue
        items = []
        for raw in rows:
            row = dict(raw)
            for key in ("posted", "end"):
                if row.get(key):
                    row[key] = datetime.fromisoformat(row[key])
            items.append(gifts.Gift(**row))
        result[name] = items
    return {"checked": datetime.fromisoformat(entry["date"]) if entry else None, "sources": result}


def articles(index=None):
    result = []
    for item in (load() if index is None else index).get("articles", []):
        result.append(dict(item, freshness=_freshness(item["date"].replace("/", "-"), item["category"])))
    return result


def _title(text):
    # Keep the Chinese name and shorten editorial headlines to the subject.
    text = re.sub(r"[（(][a-zA-Z][^）)]*[）)]", "", text)
    text = re.sub(r"(?i)boss", "首領", text).replace(" vs ", "與")
    text = re.sub(r"^v(?=\d)", "版本 ", text).replace("1200m", "1200 公尺")
    text = re.sub(r"SS\s*級?(?!神器)", "神器", text)
    text = re.sub(r"S\s*級", "", text)
    text = re.sub(r"[A-Za-z]+", "", text)
    subject = text.split("：")[0] if len(text) > 32 else text
    return re.sub(r"\s+", " ", subject).strip(" ·｜，！")


def _article_index(items):
    # Retain the citation and searchable topics, not an article's body or excerpt.
    keywords = ("神器核心", "覺醒", "諧振", "無人機", "神鑄", "收藏品", "典藏館", "寵物", "異寵",
                "戰令", "矩陣能量", "鑰匙", "寶石", "開箱", "里程碑", "通行證", "傷害", "暴擊",
                "科技配件", "雙生", "載具", "異獸", "手套", "試算", "商店", "區域行動", "特工", "裝備")
    rows, seen = [], set()
    for item in items:
        url = urlsplit(item["link"])
        if url.scheme != "https" or url.netloc != "notalknote.xyz" or item["link"] in seen:
            continue
        text = item["title"] + " " + item["excerpt"]
        topics = [word for word in keywords if word in text]
        title = _title(item["title"])
        if not title or "疑似" in title:
            continue
        seen.add(item["link"])
        category = "活動攻略" if "幸運加倍" in title else classify_article(title)
        if category == "綜合資料":
            category = item["category"]
        rows.append(dict(title=title, link=item["link"], date=item["date"], category=category,
                         excerpt="、".join(topics[:7])))
    return rows


def merge(previous, gift_feed, events, posts):
    """Ignore date-only changes. A failed or partial feed never empties the index."""
    updated = dict(previous)
    stamp = gift_feed["checked"].isoformat(timespec="minutes")
    before = previous.get("gifts", {}).get("sources", {})
    sources = dict(before)
    for name, items in gift_feed["sources"].items():
        if items is not None:
            sources[name] = [dict(asdict(gift), posted=gift.posted.isoformat() if gift.posted else None,
                                  end=gift.end.isoformat() if gift.end else None) for gift in items]
    if sources != before:
        updated["gifts"] = {"date": stamp, "sources": sources}
    prior_cards = previous.get("events", {}).get("cards", [])
    if events.get("state") == "ok" and events["cards"]:
        cards = list(events["cards"])
        ids = {row["id"] for row in cards}
        cards.extend(row for row in prior_cards if row["id"] not in ids
                     and datetime.fromisoformat(row["ends_at"]) > gift_feed["checked"])
        if cards != prior_cards:
            updated["events"] = dict(events, cards=cards, checked=stamp)
    rows = _article_index(posts)
    if rows:
        links = {r["link"] for r in rows}
        older = [r for r in previous.get("articles", []) if r["link"] not in links]
        updated["articles"] = (rows + older)[:200]
    return updated


def refresh(path=INDEX):
    from live_events import discover as discover_events
    previous = load(path)
    feed = gifts.discover()
    events = discover_events()
    try:
        posts = fetch_source_posts()
    except (OSError, HTTPException, ValueError, KeyError, AttributeError, TypeError):
        posts = []
    updated = merge(previous, feed, events, posts)
    for name, rows in feed["sources"].items():
        print(name, len(rows) if rows is not None else "本週讀取失敗")
    print("商店活動", len(events["cards"]), "來源索引", len(posts))
    for row in gifts.build_list(gift_result(updated)["sources"], feed["checked"]):
        if row["group"] != "archive":
            print(row["code"], row["decision"], row["note"])
    if updated != previous:
        path.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        print("已更新本機索引，發布前請檢查差異。")
    else:
        print("索引未變更。")


if __name__ == "__main__":
    refresh()

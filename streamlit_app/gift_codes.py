"""Public code discovery. No game credentials, account requests or redemption calls."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from html import unescape
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen

from field_content import (SOURCES, CHRISTMAS_CODE, CHRISTMAS_CODE_START,
                           CHRISTMAS_WEB_END, MAJOR_SNOW_CODE_END)

TW = timezone(timedelta(hours=8))
JP = timezone(timedelta(hours=9))
NOTES = SOURCES["major_snow_community"][1]
NOTES_API = "https://notalknote.xyz/wp-json/wp/v2/posts?slug=" + NOTES.split("/")[-2] + "&_fields=modified,content"
SOCIAL = "https://teapawt.net/Survivor_ioJP"
MAGAZINE = "https://www.pocketgamer.com/survivor-io/codes/"
STORE = "https://store.habby.com/game/3?page=giftcode&giftcode="
POST = "https://x.com/Survivor_ioJP/status/"
EMBED = "https://publish.x.com/oembed?url=https://twitter.com/Survivor_ioJP/status/"
TOKEN = r"[a-zA-Z0-9_-]{3,48}"
LOCAL = r"[一-鿿a-zA-Z0-9 ！!，、。_-]{2,48}"


@dataclass(frozen=True)
class Gift:
    code: str
    source: str
    link: str
    posted: datetime | None = None
    end: datetime | None = None  # exclusive, including the last advertised minute
    ingame: bool = False
    verified: bool = False
    reward: str = ""
    limits: str = ""


REVIEWED = (
    Gift(CHRISTMAS_CODE, "日本官方公告", SOURCES["christmas_code"][1],
         datetime.fromisoformat(CHRISTMAS_CODE_START), datetime.fromisoformat(CHRISTMAS_WEB_END),
         verified=True, reward="寶石 200 顆、特別行動券 10 張、S 級軍備鑰匙 5 把、能量精華 3,000 份",
         limits="限量 · 每人一次"),
    Gift("majorsnow26", "官方公告原圖", SOURCES["major_snow_official"][1],
         datetime(2026, 12, 7, tzinfo=TW), datetime.fromisoformat(MAJOR_SNOW_CODE_END), verified=True),
)


def parse_notes(body):
    if body.lstrip().startswith("["):
        body = json.loads(body)[0]["content"]["rendered"]
    # Only dated rows. The same list also contains private community perks.
    for stamp, mode, raw in re.findall(
            r'<span class="dada-gift-date">(\d{4}/\d{2}/\d{2})</span>\s*'
            r'<span class="code-text( no-link)?"[^>]*>([^<]{1,90})</span>', body):
        code = unescape(raw).strip()
        if not re.fullmatch(LOCAL if mode else TOKEN, code):
            continue
        try:
            day = datetime.strptime(stamp, "%Y/%m/%d").replace(tzinfo=TW)
        except ValueError:
            continue
        yield Gift(code, "別說筆記", NOTES, day, ingame=bool(mode))


def parse_magazine(body):
    section = re.search(r'All active Survivor\.io codes</h2>[^<]*(?:</p>)?\s*<ul[^>]*>(.*?)</ul>',
                        body, re.I | re.S)
    if section:
        for item in re.findall(r"<li\b[^>]*>(.*?)</li>", section[1], re.S | re.I):
            line = unescape(re.sub(r"<[^>]*>", "", item)).strip()
            match = re.match(rf"({TOKEN})\s+[-–—]", line)
            if match:
                yield Gift(match[1], "口袋玩家", MAGAZINE)


def announcement(plain, posted):
    codes = re.findall(rf"ギフトコード[：:]\s*({TOKEN})(?=\s|$)", plain)
    dates = re.findall(r"有効期間[：:]\s*[～〜~]\s*(\d{4})年(\d{1,2})月(\d{1,2})日\s*(\d{1,2}):(\d{2})まで", plain)
    if len(dates) == 1 and len(codes) == 1:
        try:
            end = datetime(*map(int, dates[0]), tzinfo=JP).astimezone(TW) + timedelta(minutes=1)
            if end > posted:
                return codes, end
        except ValueError:
            pass
    return codes, None


def parse_social(body):
    # A third-party mirror can supply leads, never override an editorial check.
    for post in body.split('class="tweet-date"')[1:]:
        ref = re.match(r'>\s*<a href="/Survivor_ioJP/status/(\d{16,20})(?:#m)?"', post)
        text = re.search(r'class="tweet-content media-body"[^>]*>(.*?)</div>', post, re.S)
        if not ref or not text:
            continue
        plain = unescape(re.sub(r"<[^>]*>", " ", text[1]))
        # Public post IDs encode the UTC publication instant in milliseconds.
        posted = datetime.fromtimestamp(((int(ref[1]) >> 22) + 1288834974657) / 1000, TW)
        codes, end = announcement(plain, posted)
        for code in codes:
            yield Gift(code, "日版公告轉載", POST + ref[1], posted, end)


def confirm_post(gift, reader):
    """Never trust a mirror's account name, URL, or date alone."""
    match = re.fullmatch(re.escape(POST) + r"(\d{16,20})", gift.link)
    if not match or not gift.posted or not gift.end:
        return gift
    try:
        payload = json.loads(reader(EMBED + match[1]))
        if not isinstance(payload, dict) or payload.get("url") != gift.link:
            return gift
        if payload.get("author_url") != "https://x.com/Survivor_ioJP":
            return gift
        # Only the post itself. Embeds often contain a truncated excerpt.
        body = re.search(r'<p\b[^>]*>(.*?)</p>', payload["html"], re.S)
        if not body:
            return gift
        text = unescape(re.sub(r"<[^>]*>", " ", body[1]))
        if re.search(r"訂正|無効|配布終了|取消|お詫び|中止|交換終了|例示|サンプル|個別", text):
            return gift
        if announcement(text, gift.posted) == ([gift.code], gift.end):
            return replace(gift, source="日本官方公告", verified=True)
    except (OSError, HTTPException, ValueError, LookupError, TypeError):
        pass
    return gift


FEEDS = (
    ("日版公告轉載", parse_social, (SOCIAL,)),
    ("別說筆記", parse_notes, (NOTES_API, NOTES)),
    ("口袋玩家", parse_magazine, (MAGAZINE,)),
)


def read_public(url):
    req = Request(url, headers={"User-Agent": "SurvivorGuide/1.0 public-gift-check"})
    with urlopen(req, timeout=3) as response:
        return response.read(1_000_000).decode("utf-8")


def discover(reader=read_public, now=None):
    def fetch(feed):
        name, parse, urls = feed
        for url in urls:
            try:
                body = reader(url)
                items = list(parse(body))[:120]
                if items or (url == SOCIAL and 'class="tweet-content media-body"' in body and
                             "/Survivor_ioJP/status/" in body and "ギフトコード：" not in body):
                    return name, items
            except (OSError, HTTPException, ValueError, LookupError, TypeError):
                continue
        return name, None

    with ThreadPoolExecutor(max_workers=len(FEEDS)) as pool:
        results = dict(pool.map(fetch, FEEDS))
        checked = now or datetime.now(TW)
        known = {g.code for g in REVIEWED}
        pending = [g for g in results["日版公告轉載"] or () if g.code not in known
                   and g.end and g.posted <= checked < g.end][:4]
        if pending:
            confirmed = dict(zip(pending, pool.map(lambda g: confirm_post(g, reader), pending)))
            results["日版公告轉載"] = [confirmed.get(g, g) for g in results["日版公告轉載"]]
    return {"checked": checked, "sources": results}


def build_list(results, now):
    if now.utcoffset() is None:
        raise ValueError("需要含時區的時間")
    chosen, records = {}, {}
    # Preserve exact case. Prefer a reviewed entry, then a dated public post
    # over a community list. A later duplicate must not revive an expired code.
    for gift in (*REVIEWED, *(g for name, *_ in FEEDS for g in results.get(name) or ())):
        if gift.posted and gift.posted > now:
            continue
        if not re.fullmatch(LOCAL if gift.ingame else TOKEN, gift.code):
            continue
        records.setdefault(gift.code, {})[gift.source] = gift.link
        prior = chosen.get(gift.code)
        if prior is None or (gift.verified and not prior.verified) or (not prior.verified and prior.source == gift.source
                             and gift.posted and prior.posted and gift.posted > prior.posted):
            chosen[gift.code] = gift
    rows = []
    for gift in chosen.values():
        expired = bool(gift.end and now >= gift.end)
        old = gift.posted and not gift.end and now - gift.posted > timedelta(days=30)
        trusted = gift.verified and bool(gift.end and gift.posted)
        group = "archive" if expired or old else "verified" if trusted else "check"
        evidence = records[gift.code]
        if expired:
            decision = "已過兌換期限"
        elif old:
            decision = "公布超過 30 天，未核實期限"
        elif trusted:
            decision = "官方公告與期限已核對"
        elif len(evidence) > 1:
            decision = "多處列出相同序號，仍待官方核對"
        else:
            decision = "僅有單一來源，仍待核對"
        if gift.end:
            last = (gift.end - timedelta(minutes=1)).astimezone(TW).strftime("%Y/%m/%d %H:%M")
            note = last + (" 已截止" if expired else " 截止")
        else:
            date = gift.posted.strftime("%Y/%m/%d 公布 · ") if gift.posted else ""
            note = date + "期限未確認"
        rows.append(dict(code=gift.code, source=gift.source, link=gift.link, group=group,
                         verified=trusted, reward=gift.reward, note=note, expired=expired,
                         evidence=list(evidence.items()), decision=decision, limits=gift.limits,
                         end=int(gift.end.timestamp()*1000) if gift.end else None,
                         posted=gift.posted.timestamp() if gift.posted else 0,
                         ingame=gift.ingame, url=None if expired or gift.ingame else STORE + gift.code))
    return sorted(rows, key=lambda r: ({"verified": 0, "check": 1, "archive": 2}[r["group"]],
                                      (r["end"] or float("inf")) if r["group"] != "archive" else 0,
                                      -r["posted"], r["code"]))


if __name__ == "__main__":
    # Daily local check. Public evidence only, with no account or redemption calls.
    result = discover()
    print("查詢時間", result["checked"].isoformat(timespec="minutes"))
    for source, items in result["sources"].items():
        print(source, "暫時讀取失敗" if items is None else f"取得 {len(items)} 筆")
    for row in build_list(result["sources"], result["checked"]):
        if row["group"] == "archive":
            continue
        print(row["code"], row["decision"], row["note"], "遊戲內輸入" if row["ingame"] else "")
        for name, link in row["evidence"]:
            print("  ", name, link)

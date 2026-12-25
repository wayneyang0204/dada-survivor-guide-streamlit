"""Public code discovery. No game credentials, account requests or redemption calls."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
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


REVIEWED = (
    Gift(CHRISTMAS_CODE, "日本官方公告", SOURCES["christmas_code"][1],
         datetime.fromisoformat(CHRISTMAS_CODE_START), datetime.fromisoformat(CHRISTMAS_WEB_END),
         verified=True, reward="寶石 200 顆、特別行動券 10 張、S 級軍備鑰匙 5 把、能量精華 3,000 份"),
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


def parse_social(body):
    # A third-party mirror can supply leads, never override an editorial check.
    for post in body.split('class="tweet-date"')[1:]:
        ref = re.match(r'>\s*<a href="/Survivor_ioJP/status/(\d{16,20})(?:#m)?"', post)
        text = re.search(r'class="tweet-content media-body"[^>]*>(.*?)</div>', post, re.S)
        if not ref or not text:
            continue
        plain = unescape(re.sub(r"<[^>]*>", " ", text[1]))
        codes = re.findall(rf"ギフトコード[：:]\s*({TOKEN})(?=\s|$)", plain)
        if not codes:
            continue
        # Public post IDs encode the UTC publication instant in milliseconds.
        posted = datetime.fromtimestamp(((int(ref[1]) >> 22) + 1288834974657) / 1000, TW)
        until = re.search(r"有効期間[：:]\s*[～〜~]\s*(\d{4})年(\d{1,2})月(\d{1,2})日\s*(\d{1,2}):(\d{2})まで", plain)
        end = None
        if until:
            try:
                end = datetime(*map(int, until.groups()), tzinfo=JP).astimezone(TW) + timedelta(minutes=1)
            except ValueError:
                pass
        if end and end <= posted:
            end = None
        for code in codes:
            yield Gift(code, "日版公告轉載", "https://x.com/Survivor_ioJP/status/" + ref[1], posted, end)


FEEDS = (
    ("日版公告轉載", parse_social, (SOCIAL,)),
    ("別說筆記", parse_notes, (NOTES_API, NOTES)),
    ("口袋玩家", parse_magazine, (MAGAZINE,)),
)


def read_public(url):
    req = Request(url, headers={"User-Agent": "SurvivorGuide/1.0 public-gift-check"})
    with urlopen(req, timeout=3) as response:
        return response.read(1_000_000).decode("utf-8")


def discover(reader=read_public):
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
    return {"checked": datetime.now(TW), "sources": results}


def build_list(results, now):
    if now.utcoffset() is None:
        raise ValueError("需要含時區的時間")
    chosen = {}
    # Preserve exact case. Prefer a reviewed entry, then a dated public post
    # over a community list. A later duplicate must not revive an expired code.
    for gift in (*REVIEWED, *(g for name, *_ in FEEDS for g in results.get(name) or ())):
        if gift.posted and gift.posted > now:
            continue
        if not re.fullmatch(LOCAL if gift.ingame else TOKEN, gift.code):
            continue
        prior = chosen.get(gift.code)
        if prior is None or (not prior.verified and prior.source == gift.source
                             and gift.posted and prior.posted and gift.posted > prior.posted):
            chosen[gift.code] = gift
    rows = []
    for gift in chosen.values():
        expired = bool(gift.end and now >= gift.end)
        old = gift.posted and not gift.end and now - gift.posted > timedelta(days=30)
        group = "archive" if expired or old else "verified" if gift.verified else "check"
        if gift.end:
            last = (gift.end - timedelta(minutes=1)).astimezone(TW).strftime("%Y/%m/%d %H:%M")
            note = last + (" 已截止" if expired else " 截止")
        else:
            date = gift.posted.strftime("%Y/%m/%d 公布 · ") if gift.posted else ""
            note = date + "期限未確認"
        rows.append(dict(code=gift.code, source=gift.source, link=gift.link, group=group,
                         verified=gift.verified, reward=gift.reward, note=note, expired=expired,
                         end=int(gift.end.timestamp()*1000) if gift.end else None,
                         posted=gift.posted.timestamp() if gift.posted else 0,
                         ingame=gift.ingame, url=None if expired or gift.ingame else STORE + gift.code))
    return sorted(rows, key=lambda r: (r["end"] or float("inf")) if r["group"] != "archive" else -r["posted"])

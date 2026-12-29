"""Bundled cartoon red-kite mascot and original decorative vector icons.

The generated mascot keeps red-kite colors and a forked tail with deliberately
cartoon proportions. It is embedded locally, without external image requests.
"""
from base64 import b64encode
from pathlib import Path

KITE_ASSET = Path(__file__).parent / "assets" / "red-kite-cute-v3.webp"
_KITE_DATA = "data:image/webp;base64," + b64encode(KITE_ASSET.read_bytes()).decode("ascii")
_KITE_ART = ('<g class="kite-flight"><g class="kite-direction">'
              f'<image class="kite-artwork" x="28" y="36" width="184" height="123" href="{_KITE_DATA}"/>'
              '</g></g>')


GUIDE_BUDDY = ('<svg viewBox="0 0 240 190" fill="none" xmlns="http://www.w3.org/2000/svg" '
               'data-mascot="red-kite" data-kite-style="cartoon" aria-hidden="true" focusable="false">'
               + _KITE_ART + '</svg>')


FIELD_BUDDY = ('''<svg viewBox="0 0 240 190" fill="none" xmlns="http://www.w3.org/2000/svg" data-mascot="red-kite" data-kite-style="cartoon" aria-hidden="true" focusable="false">
<g class="kite-cloud cloud-back"><path d="M13 49c-1-7 6-12 13-10 4-13 22-14 26-1 11-2 18 10 12 16H20q-7 0-7-5z" fill="#fff"/></g>
<g class="kite-cloud cloud-front"><path d="M175 151q-1-9 10-10c2-14 21-15 27-2 13-3 19 9 14 15h-44q-7 0-7-3z" fill="#fff"/></g>
<path class="kite-wind" d="M17 130h25m-19 8h12m162-94h23m-18 8h12" stroke="#b6d2df" stroke-width="2.4" stroke-linecap="round"/>
<path class="kite-sparkle" d="m202 18 2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#efc875"/>
''' + _KITE_ART + '''
</svg>''')


_SHAPES = {
    "home": ('<path d="M8 21L24 8l16 13v16q0 5-5 5H13q-5 0-5-5z" fill="#fff4c9"/>'
             '<path d="M4 22Q2 19 7 15L20 5q4-3 8 0l13 10q5 4 2 8t-8-1L24 13 12 23q-5 4-8-1Z" fill="#ff8863"/>'
             '<path d="M18 41V31a6 6 0 0 1 12 0v10" fill="#83d6c1"/><circle cx="26" cy="34" r="1.7" fill="#624131" stroke="none"/>'),
    "upgrade": ('<path d="M15 33v-9H8q-5-1-2-5L21 5q3-3 6 0l15 14q3 4-2 5h-7v9Z" fill="#78dab2"/>'
                '<path d="M20 17l4-4 4 4" stroke="#faffdf"/><rect x="15" y="37" width="18" height="6" rx="3" fill="#ffcf50"/>'),
    "profile": ('<path d="M5 24Q5 4 24 4t19 20v10Q42 43 24 43T5 34Z" fill="#ffc651"/>'
                '<rect x="9" y="20" width="30" height="20" rx="10" fill="#fff5d8"/><path d="M17 28v3m14-3v3M21 34q3 4 6 0"/>'
                '<path d="M10 15Q24 7 38 15v5Q24 14 10 20Z" fill="#74dbd1"/>'),
    "event": ('<rect x="5" y="9" width="38" height="34" rx="8" fill="#fffaf0"/>'
              '<path d="M5 21v-4q0-8 8-8h22q8 0 8 8v4Z" fill="#ff9d94"/><path d="M15 5v9M33 5v9"/>'
              '<path d="m24 25 2 4 6 1-4 4 1 5-5-3-5 3 1-5-4-4 6-1z" fill="#ffce45" stroke-width="2"/>'),
    "book": ('<path d="M4 12q9-4 20 1 10-5 20-1v30q-11-4-20 1-10-5-20-1z" fill="#69c9ce"/>'
             '<path d="M7 7q9-3 17 3 8-6 17-3v29q-10-2-17 3-8-5-17-3z" fill="#fff7dc"/>'
             '<path d="M24 11v27M12 17h6M12 24h6M30 21h5" stroke-width="2.2"/><path d="M29 8v8l4-2 3 2V7" fill="#ff755e" stroke-width="2"/>'),
    "collection": ('<rect x="4" y="10" width="40" height="32" rx="8" fill="#ed914a"/>'
                   '<path d="M4 24v-4q0-10 9-10h22q9 0 9 10v4Z" fill="#ffcc4d"/><path d="M12 11v13m24-13v13"/>'
                   '<rect x="18" y="21" width="12" height="12" rx="3" fill="#ffef95"/><path d="M24 26v2"/>'),
    "gear": ('<path d="m15 7 9 5 9-5 11 12-8 7-3-5v21H15V21l-3 5-8-7z" fill="#93cffa"/>'
             '<path d="M16 8q8 20 16 0M17 33h14" fill="#fff5cb"/><path d="M24 22l4 3-4 5-4-5z" fill="#ffcd59" stroke-width="2"/>'),
    "tech": ('<path d="M16 4v40M32 4v40M4 16h40M4 32h40"/><rect x="9" y="9" width="30" height="30" rx="7" fill="#c7b2f0"/>'
             '<path d="m26 13-11 14h8l-2 8 12-15h-9z" fill="#fff398" stroke-width="2.2"/>'),
    "pet": ('<path d="M6 21 7 6l13 8q5-1 8 0L41 6l1 15q8 22-18 22T6 21z" fill="#ffbd76"/>'
            '<path d="M9 32q12-17 15-17t15 17q-12 18-30 0" fill="#fff7d6" stroke="none"/><path d="M16 24v3m16-3v3m-14 5q3 4 6 0 3 4 6 0"/>'),
    "camera": ('<path d="M5 18q0-6 6-6h4l3-5h12l3 5h4q6 0 6 6v16q0 6-6 6H11q-6 0-6-6Z" fill="#fffbde"/>'
               '<path d="M6 21h36v11H6z" fill="#ff9873" stroke-width="2"/>'
               '<circle cx="24" cy="26" r="10" fill="#82d5e2"/><path d="M20 25l4-4" stroke="white"/><path d="M35 17h2"/>'),
    "gift": ('<path d="M24 16Q6 18 9 9t15 5q12-14 15-5t-15 7Z" fill="#f97072"/>'
             '<rect x="7" y="17" width="34" height="26" rx="4" fill="#fff4c4"/><rect x="4" y="15" width="40" height="10" rx="3" fill="#fffbea"/>'
             '<path d="M20 15h8v28h-8z" fill="#ff8376" stroke-width="2.4"/>'),
    "phone": ('<rect x="10" y="3" width="27" height="42" rx="6" fill="#fffdf1"/><rect x="14" y="9" width="19" height="27" rx="2" fill="#91dcee" stroke-width="2"/>'
              '<path d="M22 40h4"/><path d="m19 23 4 4 7-9" stroke="#315c61"/>'
              '<path d="m37 5 2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#ffcf54" stroke-width="2"/>'),
    "chat": ('<path d="M24 5Q3 5 3 22q0 10 9 15l-2 7 12-5q23 1 23-17T24 5Z" fill="#fffdf0"/>'
             '<path d="M14 20v3m20-3v3M20 25q4 6 8 0"/><path d="M11 27h3m20 0h3" stroke="#ff937e"/>'),
    "shield": ('<path d="M24 4Q33 10 42 10Q43 37 24 44Q5 37 6 10Q15 10 24 4Z" fill="#79d9ba"/>'
               '<path d="M24 11Q31 15 36 15Q35 33 24 37Q13 33 12 15Z" fill="#fff6cf" stroke-width="2"/>'
               '<path d="m24 15 3 6 6 1-5 5 1 6-5-3-5 3 1-6-5-5 6-1z" fill="#ffbd40" stroke-width="1.8"/>'),
    "bag": ('<path d="M17 10V7q0-4 7-4t7 4v4"/><rect x="6" y="10" width="36" height="33" rx="9" fill="#f0a054"/>'
            '<rect x="6" y="9" width="36" height="16" rx="7" fill="#ffce61"/><rect x="18" y="20" width="12" height="8" rx="2" fill="#fff7d3"/>'
            '<path d="M13 35h22"/>'),
}


def guide_icon(name: str) -> str:
    """An allowlisted decorative icon; never interpolate user-authored SVG."""
    shape = _SHAPES.get(name, _SHAPES["book"])
    return ('<svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg" '
            'aria-hidden="true" focusable="false"><g stroke="#51372d" stroke-width="3" '
            'stroke-linecap="round" stroke-linejoin="round">' + shape + '</g></svg>')


TOPIC_ART = {
    "特工養成": ("profile", "覺醒、轉主位與協同搭配"),
    "裝備神鑄": ("gear", "裝備選擇、神鑄斷點與材料"),
    "收藏典藏": ("collection", "黃收藏、紅自選與典藏館"),
    "科技配件": ("tech", "雙生配件、諧振與效果門檻"),
    "活動玩法": ("event", "免費進度、玩法與投入停損"),
    "寵物與關卡": ("pet", "寵物搭配與關卡判斷"),
    "載具與模組": ("gear", "主戰、後備同步與模組擺放"),
}

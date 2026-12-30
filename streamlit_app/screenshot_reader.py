"""Read an in-memory raster only. Model weights ship in the RapidOCR wheel."""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
from io import BytesIO
from threading import Lock
from typing import NamedTuple

MAX_COUNT = 8
MAX_MB = 10
TOTAL_MB = 32
_gate = Lock()


@lru_cache(maxsize=1)
def _reader():
    import cv2
    import rapidocr
    from pathlib import Path
    cv2.setNumThreads(1)
    models = Path(rapidocr.__file__).parent / "models"
    params = {"Global.log_level": "error", "Global.use_cls": False,
              "EngineConfig.onnxruntime.intra_op_num_threads": 2,
              "EngineConfig.onnxruntime.inter_op_num_threads": 1,
              "Det.limit_side_len": 1184, "Det.limit_type": "max", "Det.max_candidates": 180}
    for key in ("Det", "Rec"):
        model = models / f"PP-OCRv6_{key.lower()}_small.onnx"
        if not model.is_file():
            raise RuntimeError("找不到內建辨識模型。")
        params[key + ".model_path"] = str(model)
    return rapidocr.RapidOCR(params=params)


class BadImage(ValueError):
    pass


def decode(data):
    from PIL import Image, ImageOps
    if not 0 < len(data) <= MAX_MB * 1024**2:
        raise BadImage("檔案空白或過大，請裁切後再傳。")
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as src:
            if (getattr(src, "is_animated", False) or src.width * src.height > 14_000_000
                    or max(src.size) > 6200 or min(src.size) < 70 or max(src.size) > 6 * min(src.size)):
                raise BadImage("請選單張靜態截圖，長圖請分段裁切。")
            src.thumbnail((1920, 1920))
            frame = ImageOps.exif_transpose(src).convert("RGB")
            frame.info.clear()
            return frame
    except BadImage:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise BadImage("圖片無法讀取，請重新截圖或另存成一般相片。") from exc


def star_hint(rgb, bounds):
    """Propose a colour only on a recognised row of stars. Never auto-apply it."""
    import numpy as np
    left, top, right, bottom = bounds
    roi = rgb[max(0,top):bottom, max(0,left):right].astype("int16")
    if not roi.size:
        return ""
    r, g, b = roi.transpose(2,0,1)
    gold = (r > 172) & (g > 125) & (g - b > 65) & (r >= g)
    red = (r > 168) & (r - g > 85) & (r - b > 55)
    for mask, colour in ((red, "紅"), (gold, "黃")):
        active = mask.mean(axis=0) > .14
        boundaries = np.flatnonzero(np.diff(np.r_[False, active, False]))
        widths = np.diff(boundaries)[::2]
        widths = widths[widths > .24 * roi.shape[0]]
        if 1 <= len(widths) <= 5 and widths.max() <= widths.min()*1.6:
            return colour + str(len(widths)) + "星"
    return ""


class _Span(NamedTuple):
    mid_y: float
    left: int
    right: int
    height: int
    text: str
    score: float


def _segments(line):
    """Keep adjacent fragments together, measuring gaps in units of text height."""
    groups = []
    right = 0
    for part in sorted(line, key=lambda p: p.left):
        if not groups or part.left - right > 1.25 * min(part.height, groups[-1][-1].height):
            groups.append([part])
            right = part.right
        else:
            groups[-1].append(part)
            right = max(right, part.right)
    if len(groups) > 1:
        # A separated preview / reward label must still exclude the whole row.
        from screenshot_facts import normalize, SKIP
        if SKIP.search(normalize(" ".join(p.text for group in groups for p in group))):
            return []
    return [_Span(g[0].mid_y, g[0].left, max(p.right for p in g), max(p.height for p in g),
                  " ".join(p.text for p in g), min(p.score for p in g)) for g in groups]


def _same_column(a, b):
    overlap = min(a.right, b.right) - max(a.left, b.left)
    return overlap >= .55 * min(a.right - a.left, b.right - b.left)


class _Rows(list):
    """Flat (text, score) rows for inspection, with isolated runs for parse_rows."""
    def __init__(self, lines):
        super().__init__()
        self.blocks = []
        anchors = []
        previous = []
        for line in lines:
            spans = _segments(line)
            # Never join two columns through one wide heading or a stray number.
            links = [[idx for above, idx in previous
                      if span.mid_y - above.mid_y <= 2.25 * max(span.height, above.height)
                      and _same_column(above, span) and _same_column(anchors[idx], span)]
                     for span in spans]
            counts = Counter(idx for candidates in links for idx in candidates)
            previous = []
            for span, candidates in zip(spans, links):
                if len(candidates) == 1 and counts[candidates[0]] == 1:
                    idx = candidates[0]
                else:
                    idx = len(self.blocks)
                    self.blocks.append([])
                    anchors.append(span)
                previous.append((span, idx))
                row = (span.text, span.score)
                self.append(row)
                self.blocks[idx].append(row)


def read_rows(image, result):
    """Keep spatial boundaries so the parser's next-line rules stay inside a card."""
    import numpy as np
    import re
    if not result.txts:
        return []
    rgb = np.asarray(image)
    parts = []
    for box, word, score in zip(result.boxes, result.txts, result.scores):
        if score < .55 or len(word) > 100:
            continue
        x, y = box.min(axis=0).astype(int)
        x2, y2 = box.max(axis=0).astype(int)
        if re.fullmatch(r"[★☆⭐✩✰✭✮✯* ]{1,6}", word):
            word = star_hint(rgb, (x, y, x2, y2))
            score = .65
        if word and x2 > x and y2 > y:
            parts.append(_Span(float((y+y2)/2), int(x), int(x2), int(y2-y), word, float(score)))
    lines = []
    for part in sorted(parts):
        if lines and part.mid_y - lines[-1][0].mid_y < .49 * max(part.height, lines[-1][0].height):
            lines[-1].append(part)
        else:
            lines.append([part])
    return _Rows(lines)


def recognize(data):
    """One inference at a time across sessions. No caching of uploaded images or OCR text."""
    from screenshot_facts import parse_rows
    with _gate:
        image = decode(data)
        return parse_rows(read_rows(image, _reader()(image)))

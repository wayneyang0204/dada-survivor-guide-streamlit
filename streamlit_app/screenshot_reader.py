"""Read an in-memory raster only. Model weights ship in the RapidOCR wheel."""
from __future__ import annotations

from functools import lru_cache
from io import BytesIO
from threading import Lock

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


def read_rows(image, result):
    """Group same-baseline labels and split digits without joining unrelated columns."""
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
        if word:
            parts.append((float((y+y2)/2), int(x), int(x2), int(y2-y), word, float(score)))
    lines = []
    for part in sorted(parts):
        if lines and abs(part[0] - lines[-1][0][0]) < .49*max(part[3],lines[-1][0][3]):
            lines[-1].append(part)
        else:
            lines.append([part])
    rows = []
    for line in lines:
        line.sort(key=lambda p:p[1])
        rows.append((" ".join(p[4] for p in line), min(p[5] for p in line)))
    return rows


def recognize(data):
    """One inference at a time across sessions. No caching of uploaded images or OCR text."""
    from screenshot_facts import parse_rows
    with _gate:
        image = decode(data)
        return parse_rows(read_rows(image, _reader()(image)))

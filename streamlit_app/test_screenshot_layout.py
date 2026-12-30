"""Synthetic OCR output. No network, game credentials, screenshots or model files."""
from io import BytesIO
from types import SimpleNamespace

import numpy as np
from PIL import Image
import pytest

import screenshot_reader as reader
from screenshot_facts import parse_rows, reconcile


def result(*parts, scale=1):
    boxes, texts, scores = [], [], []
    for x, y, width, text, *confidence in parts:
        boxes.append([[x, y], [x + width, y], [x + width, y + 26], [x, y + 26]])
        texts.append(text)
        scores.append(confidence[0] if confidence else .99)
    return SimpleNamespace(boxes=np.asarray(boxes) * scale, txts=texts, scores=scores)


def facts(*parts, scale=1):
    image = Image.new("RGB", (int(1000 * scale), int(320 * scale)))
    return parse_rows(reader.read_rows(image, result(*parts, scale=scale)))


@pytest.mark.parametrize("scale", [0.5, 1, 2])
@pytest.mark.parametrize("label, number, key, value", [
    ("覺醒核心", "80", "awakening_cores", 80),
    ("雙生雷電", "諧振能量1650", "lightning_energy", 1650),
    ("暗物質傀儡", "紅2星", "item:暗物質傀儡", 7),
    ("楊大師", "覺醒6級", "hero:楊大師", 6),
    ("雙絕槍", "永恆神鑄2階", "weapon_e", 2),
])
def test_near_and_far_boxes_do_not_share_evidence(label, number, key, value, scale):
    left = (20, 20, 100, label)
    near = facts((125, 21, 140, number, .98), left, scale=scale)
    assert (key, value, .98) in near
    assert not any(k == key and v == value for k, v, _ in
                   facts(left, (850, 21, 140, number, .98), scale=scale))


def test_wrapped_values_stay_in_each_column():
    data = facts((20, 20, 120, "雙生無人機"), (520, 21, 100, "雙生雷電"),
                 (505, 60, 140, "諧振能量1650"), (15, 62, 135, "諧振能量3000"))
    assert {k: v for k, v, _ in data if k.endswith("_energy")} == {
        "drone_energy": 3000, "lightning_energy": 1650,
    }
    assert facts((20, 20, 100, "覺醒核心"), (50, 60, 40, "80")) == [
        ("awakening_cores", 80, .78)
    ]


def test_unrelated_rows_are_not_lookahead_or_weapon_context():
    assert not facts((20, 20, 110, "覺醒核心"), (720, 58, 40, "80"))
    assert not facts((20, 20, 110, "覺醒核心"), (45, 268, 40, "80"))
    data = facts((20, 20, 100, "雙絕槍"), (20, 60, 155, "永恆神鑄2階"),
                 (600, 62, 155, "虛空神鑄4階"))
    assert ("weapon_e", 2, .99) in data
    assert not any(k == "weapon_v" for k, _, _ in data)
    assert not facts((20, 20, 110, "創星破滅"), (700, 60, 110, "破滅新生"))


def test_identical_labels_keep_conflicting_values_and_split_digits():
    data = facts((20, 20, 100, "覺醒核心"), (128, 21, 17, "8"), (149, 21, 17, "0"),
                 (490, 21, 100, "覺醒核心"), (600, 22, 30, "60"))
    assert set(reconcile([data])["awakening_cores"]) == {80, 60}
    assert not facts((20, 20, 80, "獎勵"), (490, 20, 100, "覺醒核心"), (600, 21, 35, "80"))


def test_ambiguous_wrap_does_not_pick_the_first_of_two_numbers():
    assert not facts((20, 20, 160, "覺醒核心"), (20, 60, 30, "10"), (143, 60, 35, "80"))
    assert not facts((20, 20, 100, "覺醒核心"), (190, 20, 100, "神器核心"),
                     (20, 60, 270, "80"))


def test_confirm_only_star_hint_cannot_affect_another_column():
    image = np.zeros((160, 1000, 3), dtype=np.uint8)
    for left in (21, 46, 71):
        image[60:86, left:left + 17] = (250, 20, 20)
    rows = reader.read_rows(image, result(
        (20, 20, 100, "暗物質傀儡"), (530, 20, 100, "記憶編輯器"),
        (20, 60, 80, "★★★"), (530, 60, 80, "黃2星"),
    ))
    assert set(parse_rows(rows)) == {
        ("item:暗物質傀儡", 8, .65), ("item:記憶編輯器", 2, .99),
    }


def test_recognize_preserves_layout_to_the_parser(monkeypatch):
    out = result((20, 20, 100, "覺醒核心"), (850, 21, 40, "80"),
                 (20, 90, 100, "神器核心"), (130, 92, 40, "15"))
    monkeypatch.setattr(reader, "_reader", lambda: lambda image: out)
    buf = BytesIO()
    Image.new("RGB", (1000, 320)).save(buf, format="PNG")
    assert reader.recognize(buf.getvalue()) == [("relic_cores", 15, .99)]

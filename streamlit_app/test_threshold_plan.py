"""Synthetic dual-Twinborn profiles and in-game previews, without player data."""
from copy import deepcopy

import pytest
from streamlit.testing.v1 import AppTest

from battle_plan import TECH_ROUTES, threshold_advice, transfer_report
from test_decision_ui import APP


DRONE, BOLT = TECH_ROUTES


def twins(drone=3000, bolt=1600):
    return {"drone_form": "雙生", "drone_energy": drone,
            "lightning_form": "雙生", "lightning_energy": bolt}


@pytest.mark.parametrize("invalid", [
    {"drone_form": "普通"}, {"lightning_form": None}, {"lightning_energy": None},
    {"drone_energy": False}, {"drone_energy": -1}, {"lightning_energy": 1_000_001},
])
def test_no_pair_for_unknown_or_non_twin_readings(invalid):
    assert threshold_advice({**twins(), **invalid}) == []


def test_closest_gap_keeps_both_existing_effects_and_checks_each_preview():
    p = twins()
    (title, body), = threshold_advice(p)
    assert "雷電" in title and "50 能量" in title
    assert "無人機 3,000" in body and "4,500 還差 1,500" in body
    assert "雷電 1,600" in body and "保住 900" in body
    assert "1,650 還差 50" in body and "技能傷害＋30%" in body
    assert p == twins()

    crossed = transfer_report({DRONE: (3000, 2950), BOLT: (1600, 1650)})
    assert len(crossed["losses"]) == len(crossed["gains"]) == 1
    assert "3,000 檔，還差 50" in crossed["pending"][0]
    assert not transfer_report({DRONE: (3020, 3000), BOLT: (1600, 1650)})["losses"]


def test_multi_tier_loss_needs_only_one_refill_to_the_prior_floor():
    result = transfer_report({DRONE: (3200, 1500)})
    assert len(result["losses"]) == 3
    assert len(result["pending"]) == 1
    assert "3,000 檔，還差 1,500" in result["pending"][0]


def test_equal_gaps_zero_and_highest_tiers_do_not_invent_targets():
    (title, body), = threshold_advice(twins(0, 0))
    assert "都差 200" in title and body.count("第一檔") == 2
    (title, body), = threshold_advice(twins(2099, 4500))
    assert "無人機" in title and "還差 1 能量" in title and "最高檔" in body
    (title, body), = threshold_advice(twins(4500, 1_000_000))
    assert "最高檔" in title and "還差" not in body


def test_article_suggests_before_manual_preview_and_never_updates_profile():
    app = AppTest.from_file(APP)
    profile = twins()
    app.session_state["player_profile"] = deepcopy(profile)
    app.query_params["guide"] = "twin-tech-milestones"
    app.run(timeout=15)
    assert not app.exception
    control = app.toggle(key="transfer_enabled")
    if control.value:
        control.set_value(False).run()
    assert any("先預覽雷電" in m.value and "3,000" in m.value for m in app.markdown)
    app.toggle(key="transfer_enabled").set_value(True).run()
    assert app.number_input(key="transfer_old_0_3000").value == 3000
    assert app.number_input(key="transfer_old_1_1600").value == 1600
    app.number_input(key="transfer_new_0_3000").set_value(2950)
    app.number_input(key="transfer_new_1_1600").set_value(1650)
    app.run()
    assert any("無人機" in m.value and "3,000 檔，還差 50" in m.value for m in app.markdown)
    assert any("雷電" in m.value and "1,650" in m.value for m in app.success)
    assert not any("先預覽雷電" in m.value for m in app.markdown)
    assert not app.exception and app.session_state["player_profile"] == profile

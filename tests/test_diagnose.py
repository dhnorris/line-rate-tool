"""Tests for line_sim/diagnose.py — the code Drew writes (tests written by Claude)."""

import pytest

from line_sim.config import load_scenarios
from line_sim.diagnose import lost_output_split, main_cause

CONFIG = "config/scenarios.yaml"


def test_main_cause_by_hand():
    assert main_cause({"bottleneck": 5.7, "material": 1.9}) == "bottleneck"
    assert main_cause({"bottleneck": 0.5, "material": 4.5}) == "material"


@pytest.mark.parametrize("name,expected", [
    ("bottleneck_driven", "bottleneck"),
    ("supplier_driven", "material"),
])
def test_main_cause_matches_scenario(name, expected):
    # The anti-rigging test: on lines where we KNOW the root cause,
    # the diagnosis must name it.
    s = load_scenarios(CONFIG)[name]
    assert main_cause(lost_output_split(s, 200, seed=1)) == expected


def test_split_has_the_right_parts():
    s = load_scenarios(CONFIG)["baseline"]
    split = lost_output_split(s, 100, seed=1)
    assert set(split) == {"actual", "gap_units", "bottleneck", "material"}
    assert split["gap_units"] == pytest.approx(s.daily_demand - split["actual"])
    assert split["bottleneck"] >= 0 and split["material"] >= 0


def test_reliable_supplier_means_no_material_loss():
    s = load_scenarios(CONFIG)["bottleneck_driven"]   # foundry 100% on time
    assert lost_output_split(s, 100, seed=1)["material"] == pytest.approx(0, abs=0.05)

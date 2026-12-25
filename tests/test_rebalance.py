"""Tests for line_sim/rebalance.py — the code Drew writes (tests written by Claude)."""

import pytest

from line_sim.config import load_scenarios
from line_sim.rebalance import rebalance
from tests.conftest import make_scenario


def _times(s):
    return {st.name: st.mean_min for st in s.stations}


def test_rebalance_keeps_total_work():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    r = rebalance(s)
    assert sum(_times(r).values()) == pytest.approx(sum(_times(s).values()))


def test_rebalance_moves_drilling_work_to_coating():
    # Drilling 13 -> 10.8 (90% of 12-min takt); its less-busy neighbor is
    # Coating (9 vs Root grinding's 10), which takes the extra 2.2 -> 11.2.
    r = rebalance(load_scenarios("config/scenarios.yaml")["baseline"])
    t = _times(r)
    assert t["Cooling-hole drilling"] == pytest.approx(10.8)
    assert t["Coating"] == pytest.approx(11.2)
    assert t["Root grinding"] == 10


def test_no_station_over_takt_after_rebalance():
    r = rebalance(load_scenarios("config/scenarios.yaml")["baseline"])
    assert max(_times(r).values()) <= 12


def test_rebalance_leaves_original_alone():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    rebalance(s)
    assert _times(s)["Cooling-hole drilling"] == 13


def test_balanced_line_unchanged():
    s = make_scenario([5, 5, 5], demand=40)   # takt 12, nothing near it
    assert _times(rebalance(s)) == _times(s)


def test_bottleneck_at_first_station_uses_next_station():
    r = rebalance(make_scenario([13, 5, 5], demand=40))
    assert _times(r) == pytest.approx({"S1": 10.8, "S2": 7.2, "S3": 5})

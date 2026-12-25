"""Tests for line_sim/counterfactual.py (written by Claude)."""

from line_sim.config import load_scenarios
from line_sim.counterfactual import perfect_supply, remove_bottleneck

CONFIG = "config/scenarios.yaml"


def test_remove_bottleneck_caps_every_station():
    s = load_scenarios(CONFIG)["baseline"]
    fixed = remove_bottleneck(s)
    assert max(st.mean_min for st in fixed.stations) <= 0.9 * 12 + 1e-9
    # stations already under the cap are untouched
    assert [st.mean_min for st in fixed.stations][0] == 6


def test_remove_bottleneck_leaves_original_alone():
    s = load_scenarios(CONFIG)["baseline"]
    remove_bottleneck(s)
    drilling = next(st for st in s.stations if st.name == "Cooling-hole drilling")
    assert drilling.mean_min == 13


def test_perfect_supply():
    s = load_scenarios(CONFIG)["baseline"]
    p = perfect_supply(s)
    assert all(sp.on_time_rate == 1.0 for sp in p.suppliers)
    assert all(qty >= s.daily_demand for qty in p.start_parts.values())

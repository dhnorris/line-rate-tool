"""Tests for line_sim/whatif.py (written by Claude)."""

from line_sim.config import load_scenarios
from line_sim.whatif import add_parts_buffer, compare_fixes

CONFIG = "config/scenarios.yaml"


def test_add_parts_buffer():
    s = load_scenarios(CONFIG)["baseline"]
    b = add_parts_buffer(s, "casting", 15)
    assert b.start_parts["casting"] == 27
    assert s.start_parts["casting"] == 12   # original untouched


def test_compare_fixes_shape():
    df = compare_fixes(load_scenarios(CONFIG)["baseline"], 20, seed=1)
    assert list(df.index) == ["none", "rebalance", "parts buffer", "both"]
    assert list(df.columns) == ["mean_units", "pct_days_on_target"]


def test_both_fixes_beat_none_on_baseline():
    df = compare_fixes(load_scenarios(CONFIG)["baseline"], 200, seed=1)
    assert df.loc["both", "mean_units"] > df.loc["none", "mean_units"]


def test_right_fix_for_the_right_problem():
    # Bottleneck line: rebalancing helps more than extra parts.
    b = compare_fixes(load_scenarios(CONFIG)["bottleneck_driven"], 200, seed=1)
    assert b.loc["rebalance", "mean_units"] > b.loc["parts buffer", "mean_units"]
    # Supplier line: extra parts help more than rebalancing.
    s = compare_fixes(load_scenarios(CONFIG)["supplier_driven"], 200, seed=1)
    assert s.loc["parts buffer", "mean_units"] > s.loc["rebalance", "mean_units"]

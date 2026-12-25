"""Tests for line_sim/breakdown.py (written by Claude)."""

import pytest

from line_sim.breakdown import state_breakdown
from line_sim.config import load_scenarios
from line_sim.simulate import run_days


def test_each_row_adds_to_100():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    df = state_breakdown(run_days(s, 10, seed=1), s)
    assert list(df.columns) == ["station", "working", "starved_upstream", "starved_parts", "blocked"]
    for total in df[["working", "starved_upstream", "starved_parts", "blocked"]].sum(axis=1):
        assert total == pytest.approx(100)


def test_bottleneck_is_busiest():
    s = load_scenarios("config/scenarios.yaml")["bottleneck_driven"]
    df = state_breakdown(run_days(s, 20, seed=1), s)
    assert df.loc[df.working.idxmax(), "station"] == "Cooling-hole drilling"

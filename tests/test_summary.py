"""Tests for line_sim/summary.py — the code Drew writes (tests written by Claude)."""

from line_sim.config import load_scenarios
from line_sim.simulate import DayResult, run_days
from line_sim.summary import summarize
from tests.conftest import make_scenario


def _days(*outputs):
    return [DayResult(units_done=u, state_minutes={}) for u in outputs]


def test_summarize_by_hand():
    # 4 days: 38, 40, 42, 36 -> average 39; days at or above 40: two of four = 50%
    out = summarize(_days(38, 40, 42, 36), make_scenario([5], demand=40))
    assert out["mean_units"] == 39
    assert out["pct_days_on_target"] == 50


def test_exactly_on_target_counts_as_hit():
    out = summarize(_days(40, 40), make_scenario([5], demand=40))
    assert out["pct_days_on_target"] == 100


def test_baseline_misses_target():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    out = summarize(run_days(s, 200, seed=1), s)
    assert out["mean_units"] < s.daily_demand
    assert out["pct_days_on_target"] < 50
    # Drilling caps the line near 480 / 13 = 37 a day; late castings pull it lower.
    assert 30 <= out["mean_units"] <= 480 / 13

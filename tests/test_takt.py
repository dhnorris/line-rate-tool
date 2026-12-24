"""Tests for line_sim/takt.py — the code Drew writes (tests written by Claude)."""

import pytest

from line_sim.config import load_scenarios
from line_sim.takt import station_loads, takt_time


def test_takt_basic():
    assert takt_time(480, 40) == 12.0


def test_takt_other_demand():
    assert takt_time(480, 30) == 16.0


def test_station_loads_flags_over_takt():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    df = station_loads(s)
    assert list(df.columns) == ["station", "mean_min", "pct_of_takt", "over_takt"]
    assert df.loc[df.station == "Cooling-hole drilling", "over_takt"].item() == True  # noqa: E712
    assert df.over_takt.sum() == 1


def test_station_loads_percentages():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    df = station_loads(s)
    drilling = df.loc[df.station == "Cooling-hole drilling", "pct_of_takt"].item()
    assert drilling == pytest.approx(108.3, abs=0.1)

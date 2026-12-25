"""Tests for line_sim/dashboard_data.py (written by Claude)."""

import time

from line_sim.dashboard_data import MAX_DAYS, cached_compare, cached_diagnosis, scenario_names


def test_run_capped_and_fast():
    assert MAX_DAYS == 500
    start = time.time()
    cached_compare("baseline", MAX_DAYS, 1)
    assert time.time() - start < 20


def test_days_above_cap_are_capped():
    # asking for more than MAX_DAYS quietly runs MAX_DAYS instead of hanging
    start = time.time()
    cached_diagnosis("supplier_driven", 100_000, 1)
    assert time.time() - start < 20


def test_scenario_names():
    assert scenario_names() == ["baseline", "bottleneck_driven", "supplier_driven"]

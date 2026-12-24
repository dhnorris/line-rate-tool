"""Tests for line_sim/config.py (written by Claude).

Each test is a small check: run some code, then `assert` that the answer is
what we expect. If an assert is false, pytest reports that test as FAILED.
"""

import pytest

from line_sim.config import ConfigError, load_scenarios

CONFIG = "config/scenarios.yaml"


def test_loads_all_three_scenarios():
    scenarios = load_scenarios(CONFIG)
    assert set(scenarios) == {"baseline", "bottleneck_driven", "supplier_driven"}


def test_baseline_values_match_the_line_we_designed():
    s = load_scenarios(CONFIG)["baseline"]
    assert s.shift_minutes == 480
    assert s.daily_demand == 40
    assert len(s.stations) == 6
    drilling = next(st for st in s.stations if st.name == "Cooling-hole drilling")
    assert drilling.mean_min == 13
    foundry = next(sp for sp in s.suppliers if sp.part == "casting")
    assert foundry.on_time_rate == 0.70


# A tiny valid line used to build broken versions below.
GOOD = """
test_line:
  shift_minutes: 480
  daily_demand: {demand}
  buffer_capacity: 2
  start_wip: 1
  stations:
    - name: Drill
      mean_min: {mean}
      cv: 0.15
      part: casting
  suppliers:
    - part: casting
      name: Foundry
      delivery_qty: 30
      delivery_minute: 120
      on_time_rate: {on_time}
      late_delay_mean_min: 180
  start_parts:
    casting: 12
"""

BAD_CASES = [
    (dict(demand=0, mean=13, on_time=0.7), "daily_demand"),
    (dict(demand=40, mean=-1, on_time=0.7), "mean_min"),
    (dict(demand=40, mean=13, on_time=1.2), "on_time_rate"),
]


@pytest.mark.parametrize("values,field", BAD_CASES)
def test_bad_config_raises(tmp_path, values, field):
    p = tmp_path / "bad.yaml"
    p.write_text(GOOD.format(**values))
    with pytest.raises(ConfigError, match=field):
        load_scenarios(str(p))


def test_good_tiny_line_loads(tmp_path):
    p = tmp_path / "good.yaml"
    p.write_text(GOOD.format(demand=40, mean=13, on_time=0.7))
    assert load_scenarios(str(p))["test_line"].daily_demand == 40


def test_misspelled_part_is_caught(tmp_path):
    p = tmp_path / "typo.yaml"
    p.write_text(GOOD.format(demand=40, mean=13, on_time=0.7).replace("part: casting\n  suppliers", "part: castng\n  suppliers"))
    with pytest.raises(ConfigError, match="castng"):
        load_scenarios(str(p))

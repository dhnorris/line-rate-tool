"""Tests for line_sim/simulate.py (written by Claude)."""

from line_sim.config import load_scenarios
from line_sim.simulate import run_day
from tests.conftest import make_scenario, scenario_with


def test_deterministic_line_output():
    # 3 stations at 5, 10, 5 minutes, no randomness, 105-minute shift, starting
    # empty (warmup=0). First blade done at minute 20 (5 + 10 + 5), then one every
    # 10 minutes (the 10-minute middle station is the bottleneck): 20, 30, ... 100 = 9.
    r = run_day(make_scenario([5, 10, 5], shift=105), seed=1, warmup=0)
    assert r.units_done == 9


def test_states_add_up_to_shift():
    r = run_day(load_scenarios("config/scenarios.yaml")["baseline"], seed=1)
    for station, minutes in r.state_minutes.items():
        assert abs(sum(minutes.values()) - 480) < 1e-6, station


def test_warmed_up_line_runs_at_bottleneck_pace():
    # After warm-up the line is already full, so a 100-minute shift finishes
    # one blade every 10 minutes: about 10 blades (no fill-up time lost).
    r = run_day(make_scenario([5, 10, 5], shift=100), seed=1)
    assert r.units_done in (10, 11)


def test_station_after_bottleneck_is_starved():
    r = run_day(make_scenario([5, 10, 5], shift=105), seed=1)
    s3 = r.state_minutes["S3"]
    assert s3["starved_upstream"] > s3["working"]


def test_station_before_bottleneck_gets_blocked():
    r = run_day(make_scenario([5, 10, 5], shift=105), seed=1)
    assert r.state_minutes["S1"]["blocked"] > 0


def test_same_seed_same_day():
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    assert run_day(s, seed=3) == run_day(s, seed=3)


def test_baseline_capped_by_drilling():
    # Drilling averages 13 min, so a 480-min shift can't finish many more than 480/13 = 37.
    r = run_day(load_scenarios("config/scenarios.yaml")["baseline"], seed=1)
    assert 30 <= r.units_done <= 40


def test_run_days_gives_one_result_per_day():
    from line_sim.simulate import run_days
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    assert len(run_days(s, 5, seed=1)) == 5


def test_same_seed_same_results():
    from line_sim.simulate import run_days
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    assert run_days(s, 20, seed=7) == run_days(s, 20, seed=7)


def test_days_are_not_all_identical():
    # Variability means different days should give different outputs.
    from line_sim.simulate import run_days
    s = load_scenarios("config/scenarios.yaml")["baseline"]
    outputs = {d.units_done for d in run_days(s, 30, seed=1)}
    assert len(outputs) > 1


RECEIVE = "Receive & inspect casting"


def test_reliable_supplier_no_parts_starvation():
    s = scenario_with(casting_on_time=1.0, start_casting=100)
    r = run_day(s, seed=1)
    assert r.state_minutes[RECEIVE]["starved_parts"] == 0


def test_late_supplier_causes_parts_starvation():
    s = scenario_with(casting_on_time=0.0, start_casting=2, late_delay_mean_min=300)
    r = run_day(s, seed=1)
    assert r.state_minutes[RECEIVE]["starved_parts"] > 60


def test_stations_without_parts_never_parts_starved():
    s = scenario_with(casting_on_time=0.0, start_casting=2, late_delay_mean_min=300)
    r = run_day(s, seed=1)
    for name in ("Root grinding", "Cooling-hole drilling", "Final inspection", "Pack"):
        assert r.state_minutes[name]["starved_parts"] == 0, name


def test_states_still_add_up_with_parts():
    r = run_day(scenario_with(casting_on_time=0.0, start_casting=2), seed=4)
    for name, minutes in r.state_minutes.items():
        assert abs(sum(minutes.values()) - 480) < 1e-6, name


def test_supplier_driven_now_misses_target():
    from line_sim.simulate import run_days
    from line_sim.summary import summarize
    s = load_scenarios("config/scenarios.yaml")["supplier_driven"]
    assert summarize(run_days(s, 200, seed=1), s)["mean_units"] < s.daily_demand

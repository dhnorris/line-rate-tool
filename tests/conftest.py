"""Shared helpers for the tests (written by Claude).

make_scenario builds a small made-up line from a list of station times,
so a test can check the simulation against an answer we can work out by hand.
"""

from line_sim.config import Scenario, StationSpec


def make_scenario(times, shift=480, buffer=1, cv=0.0, demand=40):
    stations = [StationSpec(name=f"S{i + 1}", mean_min=t, cv=cv) for i, t in enumerate(times)]
    return Scenario(
        name="test", shift_minutes=shift, daily_demand=demand, buffer_capacity=buffer,
        stations=stations, suppliers=[], start_parts={},
    )


def scenario_with(casting_on_time=None, start_casting=None, late_delay_mean_min=None):
    """The baseline line with the foundry (casting supplier) settings changed."""
    from dataclasses import replace
    from line_sim.config import load_scenarios

    s = load_scenarios("config/scenarios.yaml")["baseline"]
    suppliers = []
    for sp in s.suppliers:
        if sp.part == "casting":
            if casting_on_time is not None:
                sp = replace(sp, on_time_rate=casting_on_time)
            if late_delay_mean_min is not None:
                sp = replace(sp, late_delay_mean_min=late_delay_mean_min)
        suppliers.append(sp)
    start_parts = dict(s.start_parts)
    if start_casting is not None:
        start_parts["casting"] = start_casting
    return replace(s, suppliers=suppliers, start_parts=start_parts)

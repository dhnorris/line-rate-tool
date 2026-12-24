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

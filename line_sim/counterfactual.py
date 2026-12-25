"""'What if this problem were gone?' versions of a line. Written by Claude.

These build changed copies of a scenario (the original is never modified):
- remove_bottleneck: every station sped up to at most 90% of takt, so no
  station can hold the line back.
- perfect_supply: every supplier always on time, and at least a full day of
  each part on the shelf, so the line can never run out of parts.
- average_output: run a scenario for n_days and return average blades/day.

Running the same seeds on the original and on these versions is a fair
comparison: the only thing that changed is the problem we removed.
"""

from dataclasses import replace

from line_sim.config import Scenario
from line_sim.simulate import run_days
from line_sim.summary import summarize
from line_sim.takt import takt_time


def average_output(s: Scenario, n_days: int, seed: int) -> float:
    """Average blades per day for scenario `s` over `n_days` simulated days."""
    return summarize(run_days(s, n_days, seed), s)["mean_units"]


def remove_bottleneck(s: Scenario, target: float = 0.9) -> Scenario:
    """Copy of `s` where no station's average time is above target x takt."""
    cap = target * takt_time(s.shift_minutes, s.daily_demand)
    return replace(s, stations=[replace(st, mean_min=min(st.mean_min, cap)) for st in s.stations])


def perfect_supply(s: Scenario) -> Scenario:
    """Copy of `s` where suppliers are always on time and the shelf starts full."""
    return replace(
        s,
        suppliers=[replace(sp, on_time_rate=1.0) for sp in s.suppliers],
        start_parts={part: max(qty, s.daily_demand) for part, qty in s.start_parts.items()},
    )

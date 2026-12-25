"""Test fixes and compare them side by side. Written by Claude.

- add_parts_buffer: copy of a line with extra parts on the shelf at shift
  start (safety stock), so a late delivery has to be later before the line
  runs dry.
- compare_fixes: runs the same days for four versions of a line, so the only
  difference is the fix:
      none          the line as it is
      rebalance     Drew's line balancing (work moved off the bottleneck)
      parts buffer  extra castings on hand
      both          rebalance + parts buffer
  and returns average blades/day and % of days on target for each.
"""

from dataclasses import replace

import pandas as pd

from line_sim.config import Scenario
from line_sim.rebalance import rebalance
from line_sim.simulate import run_days
from line_sim.summary import summarize

DEFAULT_BUFFER_PART = "casting"
DEFAULT_BUFFER_EXTRA = 15  # extra castings on hand: 12 -> 27, about 5.5 hours of work


def add_parts_buffer(s: Scenario, part: str, extra: int) -> Scenario:
    """Copy of `s` with `extra` more of `part` on the shelf at shift start."""
    start_parts = dict(s.start_parts)
    start_parts[part] = start_parts[part] + extra
    return replace(s, start_parts=start_parts)


def compare_fixes(s: Scenario, n_days: int, seed: int,
                  part: str = DEFAULT_BUFFER_PART, extra: int = DEFAULT_BUFFER_EXTRA) -> pd.DataFrame:
    """Average blades/day and % of days on target for no fix, each fix, and both."""
    versions = {
        "none": s,
        "rebalance": rebalance(s),
        "parts buffer": add_parts_buffer(s, part, extra),
        "both": add_parts_buffer(rebalance(s), part, extra),
    }
    rows = {name: summarize(run_days(v, n_days, seed), v) for name, v in versions.items()}
    return pd.DataFrame(rows).T[["mean_units", "pct_days_on_target"]]

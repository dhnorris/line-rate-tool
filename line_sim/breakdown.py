"""How each station spent its shift, averaged over many days. Written by Claude."""

import pandas as pd

from line_sim.config import Scenario
from line_sim.simulate import STATES, DayResult


def state_breakdown(results: list[DayResult], s: Scenario) -> pd.DataFrame:
    """One row per station: % of the shift spent working, starved (waiting on the
    station before), starved for parts, and blocked. Each row adds up to 100."""
    rows = []
    for st in s.stations:
        row = {"station": st.name}
        for state in STATES:
            avg_minutes = sum(d.state_minutes[st.name][state] for d in results) / len(results)
            row[state] = avg_minutes / s.shift_minutes * 100
        rows.append(row)
    return pd.DataFrame(rows)

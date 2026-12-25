"""Everything the dashboard shows, worked out once and cached. Written by Claude.

Each function takes simple inputs (scenario name, number of days, seed), so
Streamlit can remember the answer: change a setting back and the result
appears instantly instead of re-running the simulation.
"""

import streamlit as st

from line_sim.breakdown import state_breakdown
from line_sim.config import load_scenarios
from line_sim.diagnose import lost_output_split, main_cause
from line_sim.simulate import run_days
from line_sim.summary import summarize
from line_sim.takt import station_loads, takt_time
from line_sim.whatif import DEFAULT_BUFFER_EXTRA, compare_fixes

CONFIG = "config/scenarios.yaml"
MAX_DAYS = 500        # cap so no run takes more than a few seconds
DEFAULT_DAYS = 250    # one working year: 52 weeks x 5 days, minus ~10 holidays


def scenario_names() -> list[str]:
    return list(load_scenarios(CONFIG))


def _scenario(name: str):
    return load_scenarios(CONFIG)[name]


def _days(n_days: int) -> int:
    return max(1, min(int(n_days), MAX_DAYS))


@st.cache_data(show_spinner=False)
def cached_line(name: str):
    s = _scenario(name)
    return {"takt": takt_time(s.shift_minutes, s.daily_demand), "demand": s.daily_demand,
            "loads": station_loads(s)}


@st.cache_data(show_spinner=False)
def cached_results(name: str, n_days: int, seed: int):
    s = _scenario(name)
    results = run_days(s, _days(n_days), seed)
    return {"summary": summarize(results, s), "breakdown": state_breakdown(results, s)}


@st.cache_data(show_spinner=False)
def cached_diagnosis(name: str, n_days: int, seed: int):
    split = lost_output_split(_scenario(name), _days(n_days), seed)
    return {"split": split, "cause": main_cause(split)}


@st.cache_data(show_spinner=False)
def cached_compare(name: str, n_days: int, seed: int, extra: int = DEFAULT_BUFFER_EXTRA):
    return compare_fixes(_scenario(name), _days(n_days), seed, extra=extra)

"""Takt time and station load math. Written by Drew."""

import pandas as pd


def takt_time(shift_minutes, daily_demand):
    """How often one blade must finish to meet demand, in minutes."""
    return shift_minutes / daily_demand


def station_loads(scenario):
    """Each station's average time as a % of takt, and whether it's over takt."""
    takt = takt_time(scenario.shift_minutes, scenario.daily_demand)
    rows = []
    for station in scenario.stations:
        pct = station.mean_min / takt * 100
        rows.append({
            "station": station.name,
            "mean_min": station.mean_min,
            "pct_of_takt": pct,
            "over_takt": pct > 100,
        })
    return pd.DataFrame(rows)
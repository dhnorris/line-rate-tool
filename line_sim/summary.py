"""Summarize many simulated days. Written by Drew."""


def summarize(results, scenario):
    """Average blades per day, and % of days that hit the daily demand."""
    total = 0
    days_on_target = 0
    for day in results:
        total = total + day.units_done
        if day.units_done >= scenario.daily_demand:
            days_on_target = days_on_target + 1
    n_days = len(results)
    return {
        "mean_units": total / n_days,
        "pct_days_on_target": days_on_target / n_days * 100,
    }
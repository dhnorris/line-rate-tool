"""Diagnose why the line misses its target. Written by Drew."""

from line_sim.counterfactual import average_output, perfect_supply, remove_bottleneck


def lost_output_split(scenario, n_days, seed):
    """Blades per day recovered if we fixed only the bottleneck, or only supply."""
    actual = average_output(scenario, n_days, seed)
    no_bottleneck = average_output(remove_bottleneck(scenario), n_days, seed)
    no_supply_problems = average_output(perfect_supply(scenario), n_days, seed)
    return {
        "actual": actual,
        "gap_units": scenario.daily_demand - actual,
        "bottleneck": max(0, no_bottleneck - actual),
        "material": max(0, no_supply_problems - actual),
    }


def main_cause(split):
    """Name the problem that costs the most blades."""
    if split["bottleneck"] >= split["material"]:
        return "bottleneck"
    return "material"
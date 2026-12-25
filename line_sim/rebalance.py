"""Line balancing: move work off the bottleneck. Written by Drew."""

from dataclasses import replace

from line_sim.takt import takt_time


def rebalance(scenario, target=0.9):
    """Move work off the slowest station onto its less-busy neighbor,
    until the slowest station is down to 90% of takt."""
    cap = target * takt_time(scenario.shift_minutes, scenario.daily_demand)
    stations = list(scenario.stations)

    # find the slowest station (the bottleneck); i is its position in the line
    i = max(range(len(stations)), key=lambda k: stations[k].mean_min)
    extra = stations[i].mean_min - cap
    if extra <= 0:
        return scenario

    # look at the stations right before and after it; j is the less busy one
    neighbors = [k for k in (i - 1, i + 1) if 0 <= k < len(stations)]
    j = min(neighbors, key=lambda k: stations[k].mean_min)

    # move the extra minutes: bottleneck drops to the cap, neighbor takes the rest
    stations[i] = replace(stations[i], mean_min=cap)
    stations[j] = replace(stations[j], mean_min=stations[j].mean_min + extra)
    return replace(scenario, stations=stations)
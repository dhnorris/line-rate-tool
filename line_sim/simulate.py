"""Simulate one shift of the turbine blade line. Written by Claude.

How it works, in plain words:
- Each station runs the same loop all shift:
    1. wait for a blade from the rack in front of it  -> "starved_upstream"
    2. work on it for a random time around its average -> "working"
    3. put it on the rack in front of the next station;
       if that rack is full, wait for space            -> "blocked"
- Stations that use a purchased part (castings at receiving, coating material
  at coating) must take one from the shelf before working. If the shelf is
  empty, they wait for the next delivery                  -> "starved_parts"
- Each supplier delivers once per shift at its scheduled minute; with
  probability (1 - on_time_rate) the delivery is late by a random amount
  that averages late_delay_mean_min.
- The last station (Pack) counts finished blades.
- SimPy keeps the clock and jumps from event to event.

Warm-up period: a real line doesn't start each day empty; yesterday's blades
are still sitting between stations. So we run the line for WARMUP_MINUTES
first, without counting anything, until it looks like a normal day. Then we
reset the stopwatches and count only the real 480-minute shift. This is a
standard simulation technique called a "warm-up period". Parts are only
used during the counted shift: the shelf starts the shift at start_parts and
deliveries are timed from the start of the shift.

Random numbers: each station and each supplier gets its own random stream
from the seed. That way, changing a supplier doesn't change the machine
times, so "with vs. without the late supplier" comparisons are fair.
"""

from dataclasses import dataclass

import numpy as np
import simpy

from line_sim.config import Scenario

STATES = ("working", "starved_upstream", "starved_parts", "blocked")
WARMUP_MINUTES = 240  # long enough for the line to fill up and settle


@dataclass
class DayResult:
    units_done: int
    state_minutes: dict[str, dict[str, float]]  # station name -> {state: minutes}


class _StateClock:
    """Stopwatch that tracks how long one station spends in each state."""

    def __init__(self, env: simpy.Environment):
        self.env = env
        self.minutes = {s: 0.0 for s in STATES}
        self.state = "starved_upstream"
        self.since = 0.0

    def switch(self, new_state: str) -> None:
        self.minutes[self.state] += self.env.now - self.since
        self.state = new_state
        self.since = self.env.now

    def reset(self) -> None:
        """Zero the totals but keep the current state (used when warm-up ends)."""
        self.minutes = {s: 0.0 for s in STATES}
        self.since = self.env.now

    def close(self) -> None:
        self.minutes[self.state] += self.env.now - self.since
        self.since = self.env.now


def _cycle_time(rng: np.random.Generator, mean: float, cv: float) -> float:
    """Random work time around `mean`. cv = 0 means exactly `mean` every time."""
    if cv == 0:
        return mean
    shape = 1.0 / cv**2                           # gamma distribution: always positive,
    return float(rng.gamma(shape, mean * cv**2))  # average = mean, spread set by cv


def run_day(s: Scenario, seed: int, warmup: float = WARMUP_MINUTES) -> DayResult:
    """Play out one shift of scenario `s`. Same seed -> same result every time."""
    env = simpy.Environment()
    n = len(s.stations)

    # racks[i] sits between station i and station i+1
    racks = [simpy.Store(env, capacity=s.buffer_capacity) for _ in range(n - 1)]
    # one parts shelf per purchased part, stocked at shift start
    shelves = {part: simpy.Container(env, init=qty) for part, qty in s.start_parts.items()}
    clocks = [_StateClock(env) for _ in range(n)]
    done = {"units": 0}
    shift_started = {"yes": warmup <= 0}

    def station(i: int):
        spec = s.stations[i]
        clock = clocks[i]
        rng = np.random.default_rng([seed, i])
        while True:
            # 1. get a blade
            if i > 0:
                clock.switch("starved_upstream")
                yield racks[i - 1].get()
            # 2. take the purchased part this station needs (only during the shift)
            if spec.part is not None and shift_started["yes"]:
                clock.switch("starved_parts")
                yield shelves[spec.part].get(1)
            # 3. work on it
            clock.switch("working")
            yield env.timeout(_cycle_time(rng, spec.mean_min, spec.cv))
            # 4. pass it on, or count it if this is the last station
            if i < n - 1:
                clock.switch("blocked")
                yield racks[i].put("blade")
            else:
                done["units"] += 1

    def delivery(j: int):
        sup = s.suppliers[j]
        rng = np.random.default_rng([seed, 1000 + j])
        arrive = sup.delivery_minute
        if rng.random() >= sup.on_time_rate:              # late this time
            arrive += float(rng.exponential(sup.late_delay_mean_min))
        if arrive < s.shift_minutes and sup.delivery_qty > 0:
            yield env.timeout(warmup + arrive)
            yield shelves[sup.part].put(sup.delivery_qty)

    for i in range(n):
        env.process(station(i))
    for j in range(len(s.suppliers)):
        env.process(delivery(j))

    # Warm-up: let the line fill, then start counting the real shift.
    if warmup > 0:
        env.run(until=warmup)
    done["units"] = 0
    shift_started["yes"] = True
    for clock in clocks:
        clock.reset()

    env.run(until=warmup + s.shift_minutes)
    for clock in clocks:
        clock.close()

    return DayResult(
        units_done=done["units"],
        state_minutes={spec.name: dict(clock.minutes) for spec, clock in zip(s.stations, clocks)},
    )


def run_days(s: Scenario, n_days: int, seed: int) -> list[DayResult]:
    """Simulate `n_days` separate shifts. Day i uses seed + i, so the whole
    set is repeatable: same scenario + same seed -> identical results."""
    return [run_day(s, seed + i) for i in range(n_days)]

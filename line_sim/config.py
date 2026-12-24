"""Load the line scenarios from config/scenarios.yaml and check them for bad values.

Written by Claude. What it does, in plain words:
- Reads the YAML file and turns each scenario (baseline, bottleneck_driven, ...)
  into a Scenario object the rest of the code can use.
- Checks every number. If something is impossible (demand of 0, a negative
  time, an on-time rate above 100%), it stops with a ConfigError that names
  the exact field, instead of letting the simulation run on bad data.
"""

from dataclasses import dataclass

import yaml


class ConfigError(ValueError):
    """Raised when scenarios.yaml has a missing or impossible value."""


@dataclass(frozen=True)
class StationSpec:
    name: str
    mean_min: float          # average minutes per blade
    cv: float                # variability: 0.15 = times swing about 15% around the average
    part: str | None = None  # purchased part this station uses, if any


@dataclass(frozen=True)
class SupplierSpec:
    part: str
    name: str
    delivery_qty: int
    delivery_minute: float
    on_time_rate: float
    late_delay_mean_min: float


@dataclass(frozen=True)
class Scenario:
    name: str
    shift_minutes: float
    daily_demand: int
    buffer_capacity: int
    start_wip: int
    stations: list[StationSpec]
    suppliers: list[SupplierSpec]
    start_parts: dict[str, int]


def _require(data: dict, key: str, where: str):
    if key not in data:
        raise ConfigError(f"{where}: missing '{key}'")
    return data[key]


def _number(data: dict, key: str, where: str, *, minimum: float, strict: bool = False,
            maximum: float | None = None, whole: bool = False) -> float:
    value = _require(data, key, where)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{where}: '{key}' must be a number, got {value!r}")
    if whole and value != int(value):
        raise ConfigError(f"{where}: '{key}' must be a whole number, got {value}")
    too_low = value <= minimum if strict else value < minimum
    if too_low:
        rule = "greater than" if strict else "at least"
        raise ConfigError(f"{where}: '{key}' must be {rule} {minimum}, got {value}")
    if maximum is not None and value > maximum:
        raise ConfigError(f"{where}: '{key}' must be at most {maximum}, got {value}")
    return int(value) if whole else float(value)


def _parse_scenario(name: str, data: dict) -> Scenario:
    if not isinstance(data, dict):
        raise ConfigError(f"{name}: scenario must be a set of label: value lines")

    stations = []
    for i, st in enumerate(_require(data, "stations", name)):
        where = f"{name} > stations[{i + 1}]"
        stations.append(StationSpec(
            name=str(_require(st, "name", where)),
            mean_min=_number(st, "mean_min", where, minimum=0, strict=True),
            cv=_number(st, "cv", where, minimum=0),
            part=st.get("part"),
        ))
    if not stations:
        raise ConfigError(f"{name}: 'stations' must list at least one station")

    suppliers = []
    for i, sp in enumerate(data.get("suppliers") or []):
        where = f"{name} > suppliers[{i + 1}]"
        suppliers.append(SupplierSpec(
            part=str(_require(sp, "part", where)),
            name=str(_require(sp, "name", where)),
            delivery_qty=_number(sp, "delivery_qty", where, minimum=0, whole=True),
            delivery_minute=_number(sp, "delivery_minute", where, minimum=0),
            on_time_rate=_number(sp, "on_time_rate", where, minimum=0, maximum=1),
            late_delay_mean_min=_number(sp, "late_delay_mean_min", where, minimum=0),
        ))

    start_parts_raw = data.get("start_parts") or {}
    start_parts = {part: _number(start_parts_raw, part, f"{name} > start_parts", minimum=0, whole=True)
                   for part in start_parts_raw}

    # Every part a station uses must have a supplier and a starting count,
    # so a typo like "castng" is caught here instead of silently starving the line.
    supplied = {s.part for s in suppliers}
    for st in stations:
        if st.part is not None:
            if st.part not in supplied:
                raise ConfigError(f"{name}: station '{st.name}' uses part '{st.part}' but no supplier delivers it")
            if st.part not in start_parts:
                raise ConfigError(f"{name}: part '{st.part}' is missing from start_parts")

    return Scenario(
        name=name,
        shift_minutes=_number(data, "shift_minutes", name, minimum=0, strict=True),
        daily_demand=_number(data, "daily_demand", name, minimum=0, strict=True, whole=True),
        buffer_capacity=_number(data, "buffer_capacity", name, minimum=1, whole=True),
        start_wip=_number(data, "start_wip", name, minimum=0, whole=True),
        stations=stations,
        suppliers=suppliers,
        start_parts=start_parts,
    )


def load_scenarios(path: str) -> dict[str, Scenario]:
    """Read the YAML file at `path` and return {scenario name: Scenario}."""
    with open(path) as f:
        try:
            raw = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ConfigError(f"{path} is not valid YAML (check indenting): {e}") from e
    if not isinstance(raw, dict) or not raw:
        raise ConfigError(f"{path} has no scenarios in it")
    return {name: _parse_scenario(name, data) for name, data in raw.items()}

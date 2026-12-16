"""Read the dashboard's selected Home Assistant states through connect.Home."""

import math
import re
import time
from datetime import datetime



# Target units, followed by generous bounds for a household and its devices.
_NUMBERS = {
    "grid_w": ("w", -100_000, 100_000),
    "export_w": ("w", 0, 100_000),
    "today_kwh": ("kwh", 0, 2_400),
    "price": ("nok/kwh", -100, 100),
    "living_c": ("c", -50, 70),
    "bed_c": ("c", -50, 70),
    "living_humidity": ("%", 0, 100),
    "bed_humidity": ("%", 0, 100),
    "charge": ("%", 0, 100),
    "range_km": ("km", 0, 2_000),
    "charge_kw": ("kw", 0, 500),
}
_BINARY = {"cable"}
_STATUS = {"ev_state"}
for _printer in ("p3c", "a1"):
    _BINARY.update((f"{_printer}_online", f"{_printer}_error"))
    _STATUS.add(f"{_printer}_status")
    _NUMBERS.update({
        f"{_printer}_progress": ("%", 0, 100),
        f"{_printer}_hours": ("h", 0, 1_000),
        f"{_printer}_layer": ("layer", 0, 20_000),
        f"{_printer}_layers": ("layer", 0, 20_000),
        f"{_printer}_bed": ("c", -40, 180),
    })

_KEYS = _NUMBERS.keys() | _BINARY | _STATUS
_UNITS = {
    "w": {"w": 1, "kw": 1000},
    "kw": {"w": 0.001, "kw": 1},
    "kwh": {"wh": 0.001, "kwh": 1, "mwh": 1000},
    "nok/kwh": {"nok/kwh": 1, "kr/kwh": 1, "nok": 1, "kr": 1,
                "øre/kwh": 0.01, "øre": 0.01, "nok/mwh": 0.001},
    "c": {"°c": 1, "c": 1},
    "%": {"%": 1},
    "km": {"km": 1, "m": 0.001, "mi": 1.609344},
    "h": {"h": 1, "hr": 1, "hour": 1, "hours": 1, "min": 1 / 60,
          "minute": 1 / 60, "minutes": 1 / 60, "s": 1 / 3600},
    "layer": {"layer": 1, "layers": 1},
}


def _value(key, data):
    raw = data.get("state")
    if type(raw) not in (str, int, float):
        return None
    state = str(raw).strip().lower()
    if state in ("", "unknown", "unavailable", "none", "null", "nan", "inf", "infinity"):
        return None
    if key in _BINARY:
        return state if state in ("on", "off") else None
    if key in _STATUS:
        return state if re.fullmatch(r"[a-z][a-z0-9 _-]{0,47}", state) else None

    target, low, high = _NUMBERS[key]
    attrs = data.get("attributes") or {}
    if not isinstance(attrs, dict):
        return None
    # Unitless sensors use the unit explicitly encoded by the mapping key.
    unit = "".join(str(attrs.get("unit_of_measurement") or target).lower().split())
    try:
        number = float(state)
        if target == "c" and unit in ("°f", "f"):
            number = (number - 32) / 1.8
        else:
            number *= _UNITS[target][unit]
    except (ValueError, KeyError):
        return None
    if not math.isfinite(number) or not low <= number <= high:
        return None
    if target == "layer" and not number.is_integer():
        return None
    return number


def _fresh_power(data, now):
    # A constant value may be reported frequently without changing.
    for field in ("last_reported", "last_updated"):
        try:
            stamp = datetime.fromisoformat(str(data.get(field)).replace("Z", "+00:00"))
            if stamp.tzinfo and -60 <= now - stamp.timestamp() <= 600:
                return True
        except (ValueError, OverflowError, OSError):
            continue
    return False


def fetch(home, entities):
    """Return a flat snapshot. A transport failure invalidates the whole poll.

    Missing sensors and invalid values are None. Only instantaneous grid
    readings expire after ten minutes. A stale import suppresses grid_w and
    sets grid_stale. Independently stale export readings become None.
    """
    if not isinstance(entities, dict) or not entities or any(
        key not in _KEYS or not isinstance(entity, str)
        or not re.fullmatch(r"[a-z][a-z0-9_]*[.][a-z0-9_]+", entity)
        for key, entity in entities.items()
    ):
        raise ValueError("Invalid dashboard entity mapping")

    states = {}
    for entity in dict.fromkeys(entities.values()):
        try:
            data = home.get("/api/states/" + entity)
        except Exception:
            # Network exceptions can contain the requested entity path.
            raise RuntimeError("Home Assistant poll failed") from None
        states[entity] = data if isinstance(data, dict) else {}

    now = int(time.time())
    result = dict.fromkeys(_KEYS)
    result.update(ts=now, grid_stale=True)
    for key, entity in entities.items():
        data = states[entity]
        if key in ("grid_w", "export_w") and not _fresh_power(data, now):
            continue
        result[key] = _value(key, data)
    result["grid_stale"] = result["grid_w"] is None
    return result

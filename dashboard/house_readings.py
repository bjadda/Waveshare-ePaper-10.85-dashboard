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
    "price": ("price", -1_000_000, 1_000_000),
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
    "c": {"°c": 1, "c": 1},
    "%": {"%": 1},
    "km": {"km": 1, "m": 0.001, "mi": 1.609344},
    "h": {"h": 1, "hr": 1, "hour": 1, "hours": 1, "min": 1 / 60,
          "minute": 1 / 60, "minutes": 1 / 60, "s": 1 / 3600},
    "layer": {"layer": 1, "layers": 1},
}


def _price_info(raw_unit):
    """Preserve the currency. Scale energy units and minor denominations only."""
    unit = "".join(str(raw_unit or "").split())
    if not unit:
        # Older House mappings encode prices with an implicit kr/kWh unit.
        return "kr/kWh", 1
    money, sep, energy = unit.partition("/")
    scale = 1
    if sep:
        ratio = power_scale(energy, "kwh") if energy else None
        if not ratio:
            raise ValueError("Unsupported price denominator")
        scale = 1 / ratio
    if money.lower() in ("øre", "öre"):
        money, scale = "kr", scale * .01
    elif money.lower() in ("kr", "nok"):
        money = "kr"
    elif money in ("€", "$", "£", "¥", "₹", "¢"):
        pass
    elif money.lower() in ("pence", "p"):
        money, scale = "GBP", scale * .01
    elif re.fullmatch(r"[a-zA-Z]{3}", money) and money.lower() not in (
            "kwh", "mwh", "nan", "ppm", "min", "day", "inf"):
        money = money.upper()
    else:
        raise ValueError("Unsupported currency")
    return money + "/kWh", scale


def price_unit(raw_unit):
    """Return the display unit paired with a normalized price."""
    try:
        return _price_info(raw_unit)[0]
    except ValueError:
        return ""


def power_scale(unit, target):
    """Return a W or Wh multiplier. Prefix case matters even for old mappings."""
    target = target.lower()
    source = "".join(unit.split()) or target
    match = re.fullmatch(r"([mkKM]?)[wW]([hH]?)", source)
    if not match or bool(match[2]) != target.endswith("h"):
        return None
    factor = {"m": .001, "": 1, "k": 1000, "K": 1000, "M": 1_000_000}[match[1]]
    return factor / 1000 if target.startswith("k") else factor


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
        if target in ("w", "kw", "kwh"):
            scale = power_scale(str(attrs.get("unit_of_measurement") or target), target)
            if scale is None:
                return None
            number *= scale
            return number if math.isfinite(number) and low <= number <= high else None
        if target == "price":
            number *= _price_info(attrs.get("unit_of_measurement"))[1]
        elif target == "c" and unit in ("°f", "f"):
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


def reported_at(data):
    # A constant value may be reported frequently without changing.
    for field in ("last_reported", "last_updated"):
        try:
            raw = data.get(field)
            if type(raw) in (float, int) and 0 < raw < 2**34:
                return int(raw)
            stamp = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
            if stamp.tzinfo:
                return int(stamp.timestamp())
        except (ValueError, OverflowError, OSError):
            continue
    return 0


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
    result.update(ts=now, grid_stale=True, reported={})
    for key, entity in entities.items():
        data = states[entity]
        reported = result["reported"][key] = reported_at(data)
        if key in ("grid_w", "export_w") and not -60 <= now - reported <= 600:
            continue
        result[key] = _value(key, data)
        if key == "price" and result[key] is not None:
            result["price_unit"] = price_unit((data.get("attributes") or {}).get("unit_of_measurement"))
    result["grid_stale"] = result["grid_w"] is None
    return result

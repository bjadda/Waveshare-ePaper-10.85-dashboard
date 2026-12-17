"""Open-Meteo weather for the dashboard. See https://open-meteo.com/en/docs."""

import time

import requests


_WEATHER = ("temperature_2m", "weather_code", "is_day")
_HOURLY = (*_WEATHER, "precipitation_probability")


def _number(value, low, high):
    # Reject missing values, booleans, infinities and NaNs.
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError("Invalid weather value")
    return float(value)


def _conditions(temp, code, day):
    code = _number(code, 0, 99)
    if not code.is_integer() or day not in (0, 1):
        raise ValueError("Invalid weather code or daylight flag")
    return {"temp": _number(temp, -100, 70), "code": int(code), "day": bool(day)}


def _parse(data, now):
    try:
        current = data["current"]
        result = _conditions(*(current[key] for key in _WEATHER))
        result.update(ts=now, wind=_number(current["wind_speed_10m"], 0, 150),
                      humidity=round(_number(current["relative_humidity_2m"], 0, 100)))
        columns = [data["hourly"][key] for key in ("time", *_HOURLY)]
        if not all(isinstance(column, list) for column in columns):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("Invalid Open-Meteo response") from None

    hours = {}
    for ts, temp, code, day, rain in zip(*columns):
        if type(ts) is not int or not now < ts <= now + 49 * 3600:
            continue
        try:
            hours[ts] = dict(_conditions(temp, code, day), ts=ts,
                             rain=round(_number(rain, 0, 100)))
        except ValueError:
            continue
    if len(hours) < 36:
        raise ValueError("Fewer than 36 valid forecast hours")
    result["hourly"] = [hours[ts] for ts in sorted(hours)]
    if current.get("apparent_temperature") is not None:
        result["feels"] = _number(current["apparent_temperature"], -150, 100)
    daily = data.get("daily") or {}
    for key in ("sunrise", "sunset"):
        values = daily.get(key)
        if isinstance(values, list) and values and type(values[0]) is int:
            result[key] = values[0]
    return result


def fetch(lat, lon):
    """Return current weather and future hours. Use the Pi's timezone for display.

    Wind is in m/s. The rain field is the chance of precipitation, including
    snow, in the hour ending at the timestamp. Missing hours are skipped.
    """
    params = {
        "latitude": _number(lat, -90, 90), "longitude": _number(lon, -180, 180),
        "current": ",".join((*_WEATHER, "wind_speed_10m", "relative_humidity_2m", "apparent_temperature")),
        "daily": "sunrise,sunset",
        "hourly": ",".join(_HOURLY), "forecast_hours": 49,
        "temperature_unit": "celsius", "wind_speed_unit": "ms",
        "timeformat": "unixtime", "timezone": "auto",
    }
    try:
        response = requests.get("https://api.open-meteo.com/v1/forecast",
                                params=params, timeout=(4, 12))
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        # requests errors can include the query string with private coordinates.
        raise RuntimeError(f"Open-Meteo request failed ({type(exc).__name__})") from None
    return _parse(data, int(time.time()))

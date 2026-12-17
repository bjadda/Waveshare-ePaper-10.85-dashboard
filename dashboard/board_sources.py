"""Read the additional, explicitly configured sources used by modular profiles.

Called once per minute on the dashboard's polling thread. Never send provider
payloads to the preview cache. Only display fields leave this module.
"""
import math
import re
import time
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests

from dashboard import house_readings

_ENTITY = re.compile(r"(?:sensor|binary_sensor|calendar)\.[a-z0-9_]{1,220}")
_REPO = re.compile(r"[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}")
_CACHE = OrderedDict()


def _cached(key, now, ttl, get):
    """Keep only small, sanitized results in RAM. Throttle failed requests too."""
    until, data = _CACHE.get(key, (0, None))
    if not (until - ttl <= now < until):
        data = get()
        _CACHE[key] = now + ttl, data
        if len(_CACHE) > 16:
            _CACHE.popitem(last=False)
    _CACHE.move_to_end(key)
    return data


def _text(value, size=80):
    if type(value) not in (str, int, float):
        return ""
    return " ".join(str(value).split())[:size]


def _stamp(value):
    if isinstance(value, dict):
        value = value.get("dateTime") or value.get("date")
    try:
        if type(value) in (int, float):
            return int(value) if 0 < value < 2**34 else None
        return int(datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp())
    except (ValueError, OverflowError, OSError):
        return None


def _iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


def _fresh(data, now, field="last_success"):
    if not isinstance(data, dict):
        return False
    ts = _stamp(data.get(field))
    return (not data.get("error") and not data.get("stale")
            and ts is not None and -60 <= now - ts < 1800)


def _read(client, path):
    try:
        return client.get(path)
    except Exception:
        # Both OAuth and bearer clients can raise errors containing private URLs.
        return None


def _sensor(data, entity, custom):
    if not isinstance(data, dict):
        return None
    raw = _text(data.get("state"))
    if raw.lower() in ("", "unknown", "unavailable", "none", "null", "nan", "inf", "-inf"):
        return None
    attrs = data.get("attributes") or {}
    if not isinstance(attrs, dict):
        return None
    label = custom.get("label")
    if not label or label == entity:
        label = attrs.get("friendly_name") or entity.split(".")[-1].replace("_", " ")
    unit = custom.get("unit") or attrs.get("unit_of_measurement")
    sensor = {"label": _text(label), "value": raw, "unit": _text(unit, 20)}
    if "last_reported" in data or "last_updated" in data:
        sensor["ts"] = house_readings.reported_at(data)
    return sensor


def _service_history(entity, sensors, previous, now):
    """Keep actual per-minute measurements, with gaps for missed samples."""
    current = sensors.get(entity)
    old = previous.get("sensors", {}).get(entity, {})
    elapsed = now // 60 - previous.get("ts", 0) // 60
    if not current:
        if not old or not 0 <= elapsed < 30:
            return
        current = {"value": "—", "label": old["label"], "unit": ""}
        sensors[entity] = current
    history = []
    if 0 <= elapsed < 30:
        history = list(old.get("history", []))
        if elapsed == 0:
            history = history[:-1]
        else:
            history.extend([None] * (elapsed - 1))
    raw = current["value"].lower()
    try:
        value = float({"on": 100, "off": 0}.get(raw, raw))
        if not math.isfinite(value):
            value = None
    except (ValueError, OverflowError):
        value = None
    current["history"] = ([None] * 29 + history + [value])[-30:]


def _hour(ts):
    local = datetime.fromtimestamp(ts)
    return ts - local.minute * 60 - local.second


def _price(value, unit):
    return house_readings._value("price", {
        "state": value, "attributes": {"unit_of_measurement": unit}
    })


def _schedule(data, now):
    """Read timestamped Nord Pool / Tibber rows or local-day value arrays."""
    attrs = data.get("attributes") or {}
    unit = attrs.get("unit_of_measurement")
    updated = _stamp(data.get("last_updated")) or now
    rates = {}
    for key in ("raw_today", "raw_tomorrow", "today", "tomorrow", "prices", "entries", "data"):
        rows = attrs.get(key)
        if not isinstance(rows, list):
            continue
        # Plain arrays refer to the update's local day. Only timestamped rows
        # can be interpreted when the state date is out of range.
        dated = abs(updated - now) < 48 * 3600
        local = datetime.fromtimestamp(updated if dated else now).date()
        local += timedelta(days=int("tomorrow" in key))
        start = int(datetime.combine(local, datetime.min.time()).timestamp())
        end = int(datetime.combine(local + timedelta(days=1), datetime.min.time()).timestamp())
        step = (end - start) // len(rows) if rows else 0
        for index, row in enumerate(rows[:240]):
            if isinstance(row, dict):
                ts = _stamp(row.get("start") or row.get("startsAt") or row.get("time"))
                raw = row.get("value", row.get("total", row.get("price")))
            elif dated and key in ("today", "tomorrow") and step in (3600, 1800, 900):
                ts = start + step * index
                raw = row
            else:
                continue
            price = _price(raw, unit)
            if ts is not None and price is not None and _hour(now) <= ts <= now + 48 * 3600:
                rates.setdefault(ts, price)
    grouped = {}
    for ts, price in sorted(rates.items()):
        grouped.setdefault(_hour(ts), []).append(price)
    return [{"ts": ts, "price": round(sum(items) / len(items), 5)}
            for ts, items in list(grouped.items())[:12]]


def _history(client, entity, unit, hour):
    """Time-weight recorded prices across each past hour. Omit gaps."""
    start = hour - 11 * 3600
    params = urlencode(dict(filter_entity_id=entity, minimal_response=1,
                            no_attributes=1, end_time=_iso(hour)))
    rows = _read(client, "/api/history/period/" + _iso(start) + "?" + params)
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], list):
        return []
    samples = {}
    for row in rows[0]:
        if not isinstance(row, dict):
            continue
        ts = _stamp(row.get("last_changed") or row.get("last_updated"))
        if ts is not None and ts <= hour:
            samples[max(ts, start)] = _price(row.get("state"), unit)
    times = sorted(samples)
    seconds, costs = {}, {}
    for ts, end in zip(times, times[1:] + [hour]):
        price = samples[ts]
        if price is None:
            continue
        while ts < end:
            bucket = _hour(ts)
            duration = min(end, bucket + 3600) - ts
            seconds[bucket] = seconds.get(bucket, 0) + duration
            costs[bucket] = costs.get(bucket, 0) + duration * price
            ts += duration
    return [{"ts": ts, "price": round(cost / 3600, 5)}
            for ts, cost in costs.items() if seconds[ts] == 3600]


def _prices(client, entity, data, now):
    rows = _schedule(data, now)
    hour = _hour(now)
    if rows and rows[-1]["ts"] > hour:
        return rows, False
    unit = (data.get("attributes") or {}).get("unit_of_measurement")
    rows = _cached(("history", id(client), entity, _text(unit), hour), now, 900,
                   lambda: _history(client, entity, unit, hour))
    price = _price(data.get("state"), unit)
    return rows + ([{"ts": hour, "price": price}] if price is not None else []), True


def _calendar(client, entity, now):
    params = urlencode(dict(start=_iso(now), end=_iso(now + 7 * 86400)))
    events = _read(client, "/api/calendars/" + entity + "?" + params)
    result = []
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict):
                continue
            ts = _stamp(event.get("start"))
            title = _text(event.get("summary"))
            if ts and ts >= now and title:
                result.append((ts, title))
    return sorted(result)[:16]


def _events(client, selected, states, calendar, now):
    events = set()
    if _fresh(calendar, now):
        for event in calendar.get("events") or []:
            if not isinstance(event, dict):
                continue
            ts = _stamp(event.get("start"))
            title = _text(event.get("title"))
            if title and ts:
                events.add((ts, title))
    for entity in selected[:4]:
        if not entity.startswith("calendar.") or not _ENTITY.fullmatch(entity):
            continue
        extras = _cached(("calendar", id(client), entity), now, 600,
                         lambda: _calendar(client, entity, now))
        events.update(extras)
        # State attributes also cover integrations without a calendar endpoint.
        attrs = (states.get(entity) or {}).get("attributes") or {}
        ts = _stamp(attrs.get("start_time"))
        title = _text(attrs.get("message"))
        if title and ts:
            events.add((ts, title))
    return [{"ts": ts, "title": title} for ts, title in sorted(events) if ts >= now][:10]


def _codex(selected, sensors, usage, now):
    result = {}
    for i, key in enumerate(("short", "weekly")):
        number = None
        if i < len(selected) and selected[i]:
            reading = sensors.get(selected[i], {})
            if reading.get("unit") in ("", "%"):
                number = reading["value"].removesuffix("%")
        elif _fresh(usage, now, "updated_at"):
            window = usage.get(("primary_window", "secondary_window")[i]) or {}
            if not isinstance(window, dict):
                continue
            reset = _stamp(window.get("reset_at"))
            if reset and reset > now:
                number = window.get("used_percent")
        try:
            percent = float(number)
            if 0 <= percent <= 100:
                result[key] = percent
        except (TypeError, ValueError, OverflowError):
            continue
    return result


def _github(repo, token):
    """Request one row per query. Count open issues and pull requests separately."""
    result = {}
    with requests.Session() as session:
        session.trust_env = False
        session.headers.update({"Accept": "application/vnd.github+json", "User-Agent": "Paperboard"})
        if token:
            session.headers["Authorization"] = "Bearer " + token

        def read(path, **params):
            try:
                response = session.get("https://api.github.com/" + path, params=params,
                                       timeout=(4, 8), allow_redirects=False)
                if response.status_code == 200:
                    return response.json()
            except (requests.RequestException, ValueError):
                pass
            return None

        for key, kind in (("prs", "pr"), ("issues", "issue")):
            data = read("search/issues", q=f"repo:{repo} is:{kind} is:open", per_page=1)
            if (isinstance(data, dict) and not data.get("incomplete_results")
                    and type(data.get("total_count")) is int):
                result[key] = data["total_count"]
        rows = read(f"repos/{repo}/commits", per_page=1)
        if isinstance(rows, list) and rows and isinstance(rows[0], dict):
            commit = rows[0].get("commit") or {}
            if not isinstance(commit, dict):
                return result
            subject = (commit.get("message") or "")
            if not isinstance(subject, str):
                return result
            subject = subject.partition("\n")[0]
            committer = commit.get("committer") or {}
            ts = _stamp(committer.get("date")) if isinstance(committer, dict) else None
            if subject:
                result["commit"] = _text(subject, 120)
                if ts:
                    result["ts"] = ts
    return result


def _repository(settings, stock, now, shared_github=None):
    repos = settings.get("repositories") or []
    if not repos or not _REPO.fullmatch(repos[0]) or repos[0].split("/")[1] in (".", ".."):
        return {}
    repo = repos[0]
    token = settings.get("token") or ""
    if shared_github is not None:
        # Managed installs already collect metadata, activity and workflow data.
        # An independent standalone reader keeps its three-request budget.
        return shared_github(repo, token, now)
    result = dict(_cached(("github", repo, hash(token)), now, 900, lambda: _github(repo, token)))
    if _fresh(stock, now):
        for item in stock.get("repos") or []:
            if isinstance(item, dict) and item.get("repo") == repo:
                for key, field in (("prs", "pulls"), ("issues", "issues")):
                    if type(item.get(field)) is int:
                        result.setdefault(key, item[field])
                break
    if result:
        result["repository"] = repo
    return result


def _ticks():
    with Path("/proc/stat").open() as stats:
        values = [int(v) for v in stats.readline().split()[1:9]]
    return sum(values), values[3] + values[4]


def _system():
    """Pi-wide load and memory usage. No shell, extra packages or root needed."""
    result = {}
    try:
        ticks = _CACHE.get("cpu")
        if ticks is None:
            ticks = _ticks()
            time.sleep(0.15)
        current = _CACHE["cpu"] = _ticks()
        total = current[0] - ticks[0]
        idle = current[1] - ticks[1]
        if total and 0 <= idle <= total:
            result["cpu"] = round(100 * (total - idle) / total)
    except (OSError, ValueError, IndexError):
        pass
    try:
        memory = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, value = line.split(":", 1)
            if key in ("MemTotal", "MemAvailable"):
                memory[key] = int(value.split()[0])
        total, free = memory["MemTotal"], memory["MemAvailable"]
        if total and 0 <= free <= total:
            result["ram"] = round(100 * (total - free) / total)
    except (OSError, ValueError, KeyError, IndexError):
        pass
    try:
        result["uptime"] = int(float(Path("/proc/uptime").read_text().split()[0]))
    except (OSError, ValueError, IndexError, OverflowError):
        pass
    try:
        temp = float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000
        if math.isfinite(temp):
            result["temp"] = round(temp, 1)
    except (OSError, ValueError):
        pass
    return result


def fetch(client, config, stock, previous=None, *, shared_github=None):
    """Poll each requested entity once, independently of the display refresh."""
    now = int(time.time())
    stock = stock or {}
    enabled = config.get("widgets", {})
    settings = config.get("integrations", {})
    sources = config.get("sources", {})
    custom = {item.get("entity_id"): item
              for item in settings.get("homeassistant", {}).get("entities", [])}
    selected = [value for group in ("air", "lab", "services", "events", "codex")
                for value in sources.get(group, [])]
    prices = sources.get("prices") or [config.get("house", {}).get("sensors", {}).get("price")]
    selected.extend(prices)
    for profile in config.get("profiles", {}).values():
        selected.extend(tile.get("sensor") for tile in profile.get("tiles", []))
    states, sensors = {}, {}
    offline = client is None
    if client is not None:
        entities = dict.fromkeys(v for v in selected if isinstance(v, str) and _ENTITY.fullmatch(v))
        # 96 selected IDs plus the implicitly inherited price sensor.
        limit = 96 if sources.get("prices") else 97
        errors = 0
        for entity in list(entities)[:limit]:
            try:
                data = client.get("/api/states/" + entity)
                errors = 0
            except Exception:
                # Avoid repeating transport timeouts once for every mapping.
                errors += 1
                if errors >= 2:
                    offline = True
                    break
                continue
            value = _sensor(data, entity, custom.get(entity, {}))
            if value:
                sensors[entity] = value
                states[entity] = data

    result = {"ts": now, "sensors": sensors, "prices": [], "price_history": False,
              "pi": _system(), "github": {}}
    for entity in sources.get("services", []):
        _service_history(entity, sensors, previous or {}, now)
    for group in ("air", "lab", "services"):
        result[group] = [sensors[v] for v in sources.get(group, []) if v in sensors]
    for entity in prices:
        if entity in states:
            rows, history = _prices(client, entity, states[entity], now)
            if rows:
                result["prices"], result["price_history"] = rows, history
                result["price_source"] = entity
                result["price_unit"] = house_readings.price_unit(
                    (states[entity].get("attributes") or {}).get("unit_of_measurement"))
                break
    calendar = stock.get("calendar", {}) if enabled.get("calendar") else {}
    usage = stock.get("openai", {}) if enabled.get("openai") else {}
    result["events"] = _events(client, [] if offline else sources.get("events", []), states, calendar, now)
    result["codex"] = _codex(sources.get("codex", []), sensors, usage, now)
    if enabled.get("github"):
        result["github"] = _repository(settings.get("github", {}), stock.get("github", {}), now,
                                        shared_github)
    return result

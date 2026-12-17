"""Read-only Integration Hub adapters. Provider responses and credentials stay on the Pi.

Discovery is explicit. The regular poll only publishes selected fields, inherited
House mappings and public display data from enabled collectors. Times are Unix
seconds except for sunrise/sunset (local minutes since midnight).
"""

from __future__ import annotations

import ipaddress
import json
import logging
import math
import re
import ssl
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import requests

from dashboard import board_sources, house_forecast, house_readings


# Readout keys are stable across profiles. Units describe the normalized value,
# including when the sensor reports a different but convertible unit.
_FIELDS = {}


def _group(group, rows):
    for row in rows.splitlines():
        if row.strip():
            key, label, unit = row.strip().split("|")
            kind = unit if unit in ("text", "bool") else "number"
            _FIELDS[key] = dict(label=label, group=group, type=kind,
                                unit=unit if kind == "number" else "")


_group("rooms", """
living|Living room|°C
bedroom|Bedroom|°C
workshop|Workshop|°C
co2|Indoor CO₂|ppm
indoorRH|Room humidity|%
bedRH|Bedroom humidity|%
meanTemp|Indoor mean|°C
hottest|Warmest room|°C
coldest|Coolest room|°C
roomSpan|Room spread|°C
gap|Living minus outside|°C
""")
_group("energy", """
grid|Grid import|kW
watts|Power in watts|W
export|Grid export|kW
daily|Imported today|kWh
rate|Price per kWh|kr/kWh
solar|Solar output|kW
peak|Peak today|kW
cost|Today at current rate|kr
hourCost|Cost per hour at current rate|kr/h
""")
_group("budget", """
hourEstimate|Hour forecast|kWh
hourGoal|Hourly target|kWh
targetPct|Forecast vs target|%
rateRoom|Forecast margin|kWh
todayCost|Cost today|kr
monthEnergy|Month so far|kWh
monthCost|Monthly cost|kr
highHour|Highest hour|kWh
meter|Meter reading|kWh
""")
_group("ev", """
charge|Battery|%
range|Estimated range|km
cable|Plugged in|bool
chargePower|Charging power|kW
chargeState|Charging status|text
target|Charge limit|%
toTarget|To charge limit|pts
fullRange|Estimated full range|km
""")
for _p in ("p1", "p2"):
    _group(_p, """
@pct|Progress|%
@status|Print status|text
@left|Time left|min
@layer|Current layer|
@total|Total layers|
@remain|Layers left|
@finish|Finish time|text
@bed|Bed|°C
@nozzle|Nozzle|°C
@online|Online|bool
@error|Job fault|bool
""".replace("@", _p))
_group("vacuum", """
robotStatus|Vacuum status|text
robotBattery|Vacuum battery|%
robotArea|Cleaned area|m²
robotProgress|Cleaning progress|%
robotTime|Cleaning time|min
robotFilter|Filter life|h
robotBrush|Main brush life|h
robotSideBrush|Side brush life|h
robotTotalArea|Lifetime cleaned area|m²
robotTotalTime|Lifetime cleaning time|h
robotRuns|Total cleanings|
robotError|Vacuum fault|text
""")
_group("weather", """
outside|Outside|°C
feels|Feels like|°C
humidity|Outdoor humidity|%
wind|Wind|m/s
rain|Rain chance|%
weather|Conditions|text
""")
_group("sky", """
sunrise|Sunrise|min
sunset|Sunset|min
sunLeft|Until sunrise or sunset|min
daylight|Day length|min
skyPhase|Sky|text
""")
_group("lab", """
cpu1|Node 1 CPU|%
ram1|Node 1 memory|%
cpu2|Node 2 CPU|%
ram2|Node 2 memory|%
piCPU|Pi CPU|%
piRAM|Pi memory|%
piTemp|Pi temperature|°C
piUptime|Pi uptime|h
""")
_group("network", """
internet|Internet|ms
ha|Home Assistant|ms
router|Router|ms
dns|DNS|ms
bridge|House bridge|ms
backup|Backup mirror|ms
primary|Primary host|ms
secondary|Secondary host|ms
uptime24|24 h uptime|%
uptime30|30 d uptime|%
cluster|Cluster and backups|text
""")
_group("git", """
repo|Repository|text
branch|Default branch|text
commit|Latest commit|text
commits|Commits today (UTC)|
commitWeek|Commits this week (UTC)|
commitTotal|Commits in 91 days|
streak|Commit streak|d
prs|Open pull requests|
issues|Open issues|
reviews|PRs awaiting review|
build|Latest workflow|text
buildTime|Workflow duration|min
""")
_group("agenda", """
event|Up next|text
next|Starts|text
later|Following event|text
""")
_group("ai", """
shortUse|5 h used|%
weeklyUse|Week used|%
shortFree|5 h left|%
weeklyFree|Week left|%
""")
_group("sensors", """
lightsOn|Lights on|
door|Door open|bool
luxUp|Upstairs light|lx
luxDown|Downstairs light|lx
motionUp|Upstairs motion|bool
motionDown|Downstairs motion|bool
climateBattery|Climate battery|%
motionBattery|Motion battery|%
""")
_group("utility", """
fridgeGoal|Fridge target|°C
freezerGoal|Freezer target|°C
deskPrinter|Desk printer|text
washLast|Last wash|text
washPower|Washer power|W
""")
_group("plugs", """
tvNow|TV equipment|W
tvToday|TV today|kWh
tvMonth|TV month|kWh
serverNow|Rack power|W
serverToday|Rack today|kWh
serverMonth|Rack month|kWh
""")


def catalog():
    return {k: dict(v) for k, v in _FIELDS.items()}


_ENTITY = re.compile(r"(?:(?:sensor|binary_sensor|calendar)\.[a-z0-9_]{1,220}|"
                     r"vacuum\.[a-z0-9_]{1,220}(?:#battery_level)?)")
_CUSTOM = re.compile(r"custom_[A-Za-z0-9_]{1,48}")
_SENSITIVE = re.compile(
    r"(?:^|[._\s-])(?:password|secret|token|credential|auth|otp|access_code|code|key|pin|"
    r"coordinates?|gps|latitude|longitude|location|address|geocoded|ssid|bssid|ip|email|"
    r"phone_number|serial|user_id|url|uri|link|qr|notification|message|clipboard|text|"
    r"last_called|last_notification|vin|file_name|filename|mac|alarm_code)(?:$|[._\s-])", re.I)
_LEAK = re.compile(r"https?[:/]|www\.|@|(?:\d{1,3}\.){3}\d{1,3}|[A-F0-9]{24,}|"
                   r"[\x00-\x1f<>]|(?:gh[pousr]_|github_pat_|Bearer\s+)", re.I)
_UNKNOWN = {"", "unknown", "unavailable", "null", "none", "n/a", "nan", "inf", "-inf", "infinity"}


def _eligible(entity):
    return isinstance(entity, str) and _ENTITY.fullmatch(entity) and not _SENSITIVE.search(entity)


def validate(bindings):
    """Validate both save and poll paths. An empty value disables inheritance."""
    if not isinstance(bindings, dict) or len(bindings) > 96:
        raise ValueError("Select up to 96 Home Assistant readings.")
    clean = {}
    for key, entity in bindings.items():
        if not isinstance(key, str) or not (key in _FIELDS or _CUSTOM.fullmatch(key)):
            raise ValueError("Choose a recognized reading.")
        if not isinstance(entity, str) or (entity.strip() and not _eligible(entity.strip())):
            raise ValueError("Select a supported, non-sensitive Home Assistant sensor.")
        clean[key] = entity.strip()
    return clean


def _text(raw, maxlen=80):
    if not isinstance(raw, str) or _LEAK.search(raw):
        return ""
    return " ".join(raw.split())[:maxlen]


def _number(raw):
    if type(raw) not in (str, int, float):
        return None
    try:
        val = float(raw)
        if math.isfinite(val) and abs(val) < 1e14:
            return int(val) if val.is_integer() else round(val, 9 if abs(val) < .001 else 5)
    except (ValueError, OverflowError):
        pass
    return None


def _ha_client(config):
    import paperboard
    return paperboard.home_client(config)


_HOUSE = {
    "grid_w": "grid", "export_w": "export", "today_kwh": "daily", "price": "rate",
    "living_c": "living", "bed_c": "bedroom", "living_humidity": "indoorRH",
    "bed_humidity": "bedRH", "charge": "charge", "range_km": "range",
    "charge_kw": "chargePower", "cable": "cable", "ev_state": "chargeState",
}
for _source, _dest in (("p3c", "p1"), ("a1", "p2")):
    for _field, _name in dict(progress="pct", hours="left", layer="layer", layers="total",
                              bed="bed", online="online", error="error", status="status").items():
        _HOUSE[_source + "_" + _field] = _dest + _name


def _inherited(config):
    sensors = config.get("house", {}).get("sensors", {})
    return {_HOUSE[k]: v for k, v in sensors.items() if k in _HOUSE and _eligible(v)}


def _device(group, config):
    labels = config.get("house", {}).get("labels", {})
    key = {"p1": "p3c", "p2": "a1", "ev": "ev"}.get(group)
    return _text(labels.get(key), 32) or {
        "p1": "Printer 1", "p2": "Printer 2", "ev": "EV", "vacuum": "Vacuum"
    }.get(group, "Home Assistant")


_PRINTER = {
    "print_progress": "pct", "progress": "pct", "remaining_time": "left",
    "remaining_print_time": "left", "current_layer": "layer", "total_layer_count": "total",
    "total_layers": "total", "total_layer": "total", "bed_temperature": "bed", "nozzle_temperature": "nozzle",
    "print_status": "status", "printer_status": "status", "online": "online",
    "print_error": "error", "job_error": "error"
}
_VACUUM = {
    "cleaned_area": "robotArea", "cleaning_area": "robotArea", "current_clean_area": "robotArea",
    "current_cleaning_area": "robotArea", "clean_area": "robotArea",
    "battery": "robotBattery", "battery_level": "robotBattery", "cleaning_progress": "robotProgress",
    "cleaning_time": "robotTime", "filter_time_left": "robotFilter", "filter_remaining": "robotFilter",
    "main_brush_time_left": "robotBrush", "status": "robotStatus", "vacuum_error": "robotError",
    "current_clean_duration": "robotTime", "current_cleaning_time": "robotTime",
    "side_brush_time_left": "robotSideBrush", "total_cleaning_area": "robotTotalArea",
    "total_cleaning_time": "robotTotalTime", "total_cleaning_count": "robotRuns",
}
_HINTS = {
    "co2": "co2", "carbon_dioxide": "co2", "living_room_temperature": "living",
    "living_temperature": "living", "bedroom_temperature": "bedroom",
    "workshop_temperature": "workshop", "outdoor_temperature": "outside",
    "outside_temperature": "outside", "living_room_humidity": "indoorRH",
    "bedroom_humidity": "bedRH", "power_import": "grid", "grid_import": "grid",
    "energy_import_today": "daily", "electricity_price": "rate", "solar_power": "solar",
    "current_electricity_price": "rate", "codex_weekly_used": "weeklyUse",
    "codex_5h_used": "shortUse", "internet_ping": "internet", "lights_on": "lightsOn",
    "power_grid_import": "grid", "grid_power_import": "grid", "grid_import_power": "grid",
    "daily_energy_import": "daily", "power_grid_export": "export", "power_export": "export",
    "outdoor_humidity": "humidity", "washer_power": "washPower", "tv_power": "tvNow",
    "server_rack_power": "serverNow", "server_power": "serverNow",
    "upstairs_illuminance": "luxUp", "downstairs_illuminance": "luxDown",
    "upstairs_motion": "motionUp", "downstairs_motion": "motionDown",
    "front_door_contact": "door", "electricity_cost_today": "todayCost",
    "energy_this_month": "monthEnergy", "cost_this_month": "monthCost",
    "room_humidity": "indoorRH",
    "home_assistant_ping": "ha", "router_ping": "router", "dns_ping": "dns",
    "network_uptime_24h": "uptime24", "network_uptime_30d": "uptime30",
    "charging_power": "chargePower", "charging_state": "chargeState",
    "charging_cable_connected": "cable", "electric_range": "range", "charge_limit": "target",
    "battery_state_of_charge": "charge", "state_of_charge": "charge",
}
_VEHICLE = {"battery": "charge", "battery_level": "charge", "range": "range",
            "plug_connected": "cable", "charging_cable": "cable", "charging_status": "chargeState",
            "battery_percentage": "charge", "battery_charge_limit": "target"}
for _options in (_PRINTER, _VACUUM, _HINTS, _VEHICLE):
    # Longest first, once at import. Discovery can involve thousands of entities.
    _ordered = sorted(_options.items(), key=lambda item: len(item[0]), reverse=True)
    _options.clear()
    _options.update(_ordered)


def _suffix(name, options):
    for suffix in options:
        if name.endswith("_" + suffix) or name == suffix:
            return name[:-len(suffix)].rstrip("_"), options[suffix]
    return "", ""


def _identity(config, rows):
    """Use existing printer assignments first, then pair by shared entity prefix."""
    known = {v: k for k, v in _inherited(config).items()}
    printers, robots, candidates = {}, set(), set()
    for row in rows:
        entity = row.get("entity_id")
        if not _eligible(entity):
            continue
        name = entity.split(".")[1]
        if entity.startswith("vacuum."):
            robots.add(name)
        prefix, part = _suffix(name, _PRINTER)
        if prefix and known.get(entity, "")[:2] in ("p1", "p2"):
            printers[prefix] = known[entity][:2]
        if prefix and (part in ("layer", "nozzle", "total", "bed") or
                       name.endswith("_print_progress") or "bambu" in prefix):
            candidates.add(prefix)
    free = [p for p in ("p1", "p2") if p not in printers.values()]
    for name in sorted(candidates - printers.keys()):
        printers[name] = free.pop(0) if free else "printer"
    return known, printers, robots


def _classify(config, identity, entity, label):
    known, printers, robots = identity
    name = entity.split(".")[1]
    prefix, part = _suffix(name, _PRINTER)
    robot, detail = _suffix(name, _VACUUM)
    hint = known.get(entity, "")
    if hint:
        group = _FIELDS[hint]["group"]
        return group, hint, _device(group, config)
    if entity.startswith("vacuum."):
        return "vacuum", "robotBattery" if "#" in name else "robotStatus", label.removesuffix(" battery")
    if robot in robots or re.search(r"(?:roborock|vacuum|robot_cleaner)", name):
        return "vacuum", detail, robot.replace("_", " ").title() or "Vacuum"
    if prefix in printers:
        group = printers[prefix]
        return group, group + part if group in ("p1", "p2") else "", prefix.replace("_", " ").title()
    if entity.startswith("calendar."):
        return "agenda", "event", "Calendar"
    _, hint = _suffix(name, _HINTS)
    if re.search(r"enyaq|skoda|electric_vehicle|(?:^|_)ev_", name):
        _, kind = _suffix(name, _VEHICLE)
        return "ev", hint or kind, _device("ev", config)
    group = _FIELDS.get(hint, {}).get("group", "ha")
    return group, hint, _device(group, config)


def max_age(key, unit=""):
    """HA freshness windows in seconds, independent of the Pi polling rate.

    Prefer last_reported over last_updated. A binary switch or target setting
    can legitimately remain unchanged for weeks on event-only integrations.
    """
    if unit.lower() in ("kw", "w", "mw") or key in (
            "grid", "export", "solar", "chargePower", "washPower", "tvNow", "serverNow",
            "robotProgress", "p1pct", "p2pct", "p1left", "p2left", "p1layer", "p2layer"):
        return 600
    meta = _FIELDS.get(key, {})
    if meta.get("group") in ("lab", "network"):
        return 1800
    if meta.get("type") == "bool" or key in ("hourGoal", "target", "fridgeGoal", "freezerGoal",
                                             "washLast", "motionBattery", "climateBattery"):
        return 30 * 86400
    if unit.lower() in ("°c", "°f", "ppm") or meta.get("group") in ("rooms", "weather"):
        return 6 * 3600
    if key in ("rate", "hourEstimate", "rateRoom"):
        return 2 * 3600
    return 36 * 3600


def _reading(entity, row, now, key=""):
    attrs = row.get("attributes") or {}
    if not isinstance(attrs, dict):
        return None
    name = attrs.get("friendly_name") or entity.split(".")[1].replace("_", " ")
    label = _text(name)
    if not label or _SENSITIVE.search(label):
        return None
    raw = row.get("state")
    unit = _text(attrs.get("unit_of_measurement"), 20)
    if entity.endswith("#battery_level"):
        if str(raw).lower() not in _UNKNOWN:
            raw = attrs.get("battery_level")
        label, unit = label + " battery", "%"
    ts = house_readings.reported_at(row)
    val = None
    kind = "number" if unit else "text"
    text = str(raw).strip().lower()
    if entity.startswith(("binary_sensor.", "calendar.")):
        kind, val = "bool", {"on": True, "off": False}.get(text)
    elif entity.endswith("_vacuum_error") and isinstance(raw, str) and text == "none":
        val, kind = "None", "text"
    elif text not in _UNKNOWN:
        number = _number(raw)
        if number is not None:
            val, kind = number, "number"
        elif re.fullmatch(r"[a-z][a-z0-9 _-]{0,39}", text) and _text(text) and not _SENSITIVE.search(text):
            # HA text, URL and free-form payloads aren't a display data source.
            if not (entity.startswith("vacuum.") or attrs.get("device_class") == "enum" or
                    re.search(r"_(?:status|state|error|mode|stage|last_wash|printer|cluster)$", entity)):
                return None
            val, kind, unit = text.replace("_", " ").capitalize(), "text", ""
        else:
            return None
    state = "live" if val is not None else "unavailable"
    if val is not None and not -60 <= now - ts <= max_age(key, unit):
        state, val = "stale", None
    return dict(id=entity, label=label, value=val, unit=unit, type=kind, state=state, ts=ts)


def discover(config, client=None):
    """Return a safe selection list, never the source's raw attributes."""
    try:
        rows = (client or _ha_client(config)).get("/api/states")
        if not isinstance(rows, list):
            raise ValueError
    except Exception:
        raise ValueError("Could not read Home Assistant. Check the connection and sign in again.") from None
    rows = [r for r in rows if isinstance(r, dict) and _eligible(r.get("entity_id"))]
    identity = _identity(config, rows)
    result = []
    now = int(time.time())
    for row in rows:
        entity = row["entity_id"]
        options = [entity]
        if entity.startswith("vacuum.") and isinstance(row.get("attributes"), dict) and "battery_level" in row["attributes"]:
            options.append(entity + "#battery_level")
        for key in options:
            group, hint, device = _classify(config, identity, key, "")
            data = _reading(key, row, now, hint)
            if data:
                if not device:
                    device = data["label"].removesuffix(" battery")
                if (hint and data["state"] == "live" and not key.startswith("calendar.")
                        and _converted(hint, data["value"], data["unit"]) is None):
                    # Keep a reading discoverable even if we cannot confidently
                    # offer a compatible destination for its native unit.
                    hint = ""
                data.update(group=group, hint=hint, device=device, provider="homeassistant")
                result.append(data)
    # Roborock exposes overlapping measurements. Suggest one source per device,
    # keeping both options available for manual selection. Never collapse two
    # separate vacuums' sensors into one automatic assignment.
    duplicates = {}
    for item in result:
        if item["state"] == "live" and item["hint"] in ("robotBattery", "robotStatus"):
            name = item["id"].split(".")[1]
            prefix = name.split("#")[0] if item["id"].startswith("vacuum.") else _suffix(name, _VACUUM)[0]
            duplicates.setdefault((prefix, item["hint"]), []).append(item)
    for matches in duplicates.values():
        if len(matches) > 1 and any(row["id"].startswith("sensor.") for row in matches):
            for row in matches:
                if row["id"].startswith("vacuum."):
                    row["hint"] = ""
    return sorted(result, key=lambda r: (not r["hint"], r["group"], r["device"], r["label"]))[:4000]


class _Reconnect(ValueError):
    """A provider rejected credentials. Never pass its response body to the UI."""


def _activity(rows, now):
    # The commit_activity endpoint uses UTC weeks starting on Sunday. Do not
    # manufacture zeroes for unavailable days (e.g. still calculating statistics).
    days = {}
    today = now // 86400
    for item in rows if isinstance(rows, list) else ():
        if not isinstance(item, dict) or type(item.get("week")) is not int:
            continue
        values = item.get("days")
        if isinstance(values, list) and len(values) == 7:
            for i, count in enumerate(values):
                day = item["week"] // 86400 + i
                if 0 <= today - day < 91 and type(count) is int and count >= 0:
                    days[day] = count
    result = {}
    if today in days:
        result["commits"] = days[today]
        monday = today - datetime.fromtimestamp(now, timezone.utc).weekday()
        if all(d in days for d in range(monday, today + 1)):
            result["commitWeek"] = sum(days[d] for d in range(monday, today + 1))
        day = today if days[today] else today - 1
        pos = day
        while days.get(pos):
            pos -= 1
        if pos in days:
            result["streak"] = day - pos
    if len(days) == 91:
        result["commitTotal"] = sum(days.values())
    return result, [dict(ts=d * 86400, value=days[d]) for d in sorted(days)]


def _github(repo, token, now, check=False):
    if not isinstance(repo, str) or not board_sources._REPO.fullmatch(repo) or repo.split("/")[1] in (".", ".."):
        raise ValueError("Enter a GitHub repository as owner/repository.")
    base = "repos/" + repo
    start = time.monotonic()
    pending = set()
    with requests.Session() as session:
        session.trust_env = False
        session.headers.update({"User-Agent": "Paperboard", "Accept": "application/vnd.github+json"})
        if token:
            session.headers["Authorization"] = "Bearer " + token

        def read(path, **params):
            if time.monotonic() - start > 12:
                return None
            try:
                response = session.get("https://api.github.com/" + path, params=params,
                                       timeout=(3, 5), allow_redirects=False)
                if response.status_code == 200:
                    return response.json()
                if response.status_code == 202:
                    pending.add(path)
            except (requests.RequestException, ValueError):
                return None
            if response.status_code == 401:
                raise _Reconnect("Reconnect to GitHub with a valid sign-in.")
            return None

        meta = read(base)
        if not isinstance(meta, dict) or not isinstance(meta.get("full_name"), str) or meta["full_name"].lower() != repo.lower():
            raise ValueError("Check the repository, read permissions and GitHub rate limit.")
        data = {"repo": repo}
        branch = _text(meta.get("default_branch"))
        if branch:
            data["branch"] = branch
        if check:
            return data, []
        # GitHub may queue an uncached activity calculation. Let it run while
        # independent endpoints are being read, then make just one retry.
        statistics = base + "/stats/commit_activity"
        activity = read(statistics)
        for key, kind in (("prs", "is:pr"), ("issues", "is:issue"), ("reviews", "is:pr review:required")):
            row = read("search/issues", q=f"repo:{repo} is:open {kind}", per_page=1)
            if (isinstance(row, dict) and not row.get("incomplete_results")
                    and type(row.get("total_count")) is int):
                data[key] = row["total_count"]
        commits = read(base + "/commits", per_page=1)
        if isinstance(commits, list) and commits and isinstance(commits[0], dict):
            info = commits[0].get("commit")
            subject = info.get("message") if isinstance(info, dict) else None
            if isinstance(subject, str):
                subject = _text(subject.partition("\n")[0], 120)
                if subject:
                    data["commit"] = subject[:80]
                    data["subject"] = subject
                    author = info.get("committer")
                    if isinstance(author, dict):
                        data["commit_ts"] = board_sources._stamp(author.get("date"))
        actions = read(base + "/actions/runs", per_page=1)
        runs = actions.get("workflow_runs") if isinstance(actions, dict) else None
        if runs == []:
            data["build"] = "No runs"
        if isinstance(runs, list) and runs and isinstance(runs[0], dict):
            run = runs[0]
            data["workflow"] = _text(run.get("name"))
            data["updated_at"] = _text(run.get("updated_at"), 32)
            status = _text(run.get("conclusion") or run.get("status"), 24)
            if status:
                data["workflow_status"] = status
                data["build"] = {"success": "Passed", "failure": "Failed"}.get(
                    status, status.replace("_", " ").capitalize())
            # updated_at can change months later (retention, deletion). Only
            # actual completed jobs give a trustworthy end to the latest run.
            begun = board_sources._stamp(run.get("run_started_at"))
            if run.get("conclusion") and begun and type(run.get("id")) is int:
                jobs = read(base + "/actions/runs/" + str(run["id"]) + "/jobs", per_page=100)
                if (isinstance(jobs, dict) and isinstance(jobs.get("jobs"), list)
                        and len(jobs["jobs"]) == jobs.get("total_count")):
                    end = max((board_sources._stamp(j.get("completed_at")) or 0
                               for j in jobs["jobs"] if isinstance(j, dict)), default=0)
                    if 0 <= end - begun <= 35 * 86400:
                        data["buildTime"] = round((end - begun) / 60, 1)
        if statistics in pending:
            activity = read(statistics)
        counts, series = _activity(activity, now)
        data.update(counts)
        return data, series


def test_github(repo, token=""):
    """Verify one repository without burning the anonymous search quota."""
    return _github(repo, token, int(time.time()), check=True)[0]


_GITHUB_CACHE = {}
_GITHUB_LOCK = threading.Lock()


def _cached_github(repo, token, now):
    key = (repo, hash(token))
    with _GITHUB_LOCK:
        if _GITHUB_CACHE.get("key") == key and 0 <= now - _GITHUB_CACHE["ts"] < _GITHUB_CACHE["ttl"]:
            return _GITHUB_CACHE["result"]
        try:
            data, commits = _github(repo, token, now)
            result = data, commits, "live", now
        except _Reconnect:
            result = {}, [], "reconnect", now
        except ValueError:
            result = {}, [], "unavailable", now
        _GITHUB_CACHE.update(key=key, ts=now, ttl=900 if result[0] else 180, result=result)
        return result


def modular_github(repo, token, now):
    """Project the shared reading into the modular dashboard's established format."""
    data, _, state, _ = _cached_github(repo, token, now)
    if state != "live":
        return {}
    result = {"repository": repo}
    for key, src in (("prs", "prs"), ("issues", "issues"), ("commit", "subject"), ("ts", "commit_ts")):
        if data.get(src) is not None:
            result[key] = data[src]
    return result


def classic_github(repo, token, now):
    """Same poll, including workflow metadata for the classic multi-repo widget."""
    data, _, state, _ = _cached_github(repo, token, now)
    if state != "live":
        return None
    return dict(repo=repo, pulls=data.get("prs", "—"), issues=data.get("issues", "—"),
                workflow=data.get("workflow") or "workflow",
                workflow_status=data.get("workflow_status", "unknown"),
                updated_at=data.get("updated_at") or None)


def _printer_report(report):
    values = {}
    state = _text(report.get("gcode_state"), 22)
    if state and state.lower() not in _UNKNOWN:
        values["p1status"] = state.replace("_", " ").capitalize()
    for source, key in {
        "mc_percent": "pct", "mc_remaining_time": "left", "layer_num": "layer",
        "total_layer_num": "total", "bed_temper": "bed", "nozzle_temper": "nozzle"
    }.items():
        value = _number(report.get(source))
        if value is not None and 0 <= value <= {"pct": 100, "bed": 180, "nozzle": 500}.get(key, 100000):
            values["p1" + key] = value
    if _number(report.get("print_error")) is not None:
        values["p1error"] = _number(report["print_error"]) != 0
    if values:
        values["p1online"] = True
    return values


def _printer_context(serial):
    # Printers present their serial as the TLS name. Connect to the user's
    # explicit LAN IP but verify the manufacturer's chain and that serial
    # before paho sends any MQTT credentials.
    class PrinterContext(ssl.SSLContext):
        def wrap_socket(self, sock, *args, **kwargs):
            kwargs["server_hostname"] = serial
            return super().wrap_socket(sock, *args, **kwargs)
    ctx = PrinterContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cafile=str(Path(__file__).with_name("bambu-roots.crt")))
    # The early BBL device roots omit key usage. Keep chain and identity checks.
    ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return ctx


def test_bambu(ip, serial, access_code):
    """Probe the LAN status topic only. No camera, FTP or printer operations."""
    try:
        address = ipaddress.IPv4Address(ip)
        if not any(address in ipaddress.IPv4Network(net) for net in
                   ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")):
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("Enter the printer's local IPv4 address.") from None
    if not isinstance(serial, str) or not re.fullmatch("[A-Za-z0-9]{8,32}", serial):
        raise ValueError("Enter the printer serial number from its network settings.")
    if not isinstance(access_code, str) or not re.fullmatch("[A-Za-z0-9]{6,32}", access_code):
        raise ValueError("Enter the printer LAN access code.")
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        raise ValueError("Connect through Home Assistant or install python3-paho-mqtt on the Pi.") from None
    topic = "device/" + serial + "/"
    values = {}

    def connected(client, userdata, flags, reason, *args):
        if reason != 0:
            raise _Reconnect("Check the printer access code and LAN settings.")
        client.subscribe(topic + "report")
        client.publish(topic + "request", '{"pushing":{"sequence_id":"0","command":"pushall"}}')

    def message(client, userdata, msg):
        if msg.topic != topic + "report" or len(msg.payload) > 512000:
            return
        try:
            row = json.loads(msg.payload)
        except (ValueError, UnicodeError, RecursionError):
            return
        if isinstance(row, dict) and isinstance(row.get("print"), dict):
            values.update(_printer_report(row["print"]))

    client = None
    try:
        options = (mqtt.CallbackAPIVersion.VERSION2,) if hasattr(mqtt, "CallbackAPIVersion") else ()
        client = mqtt.Client(*options, protocol=mqtt.MQTTv311)
        client.tls_set_context(_printer_context(serial))
        client.username_pw_set("bblp", access_code)
        client.on_connect, client.on_message = connected, message
        if hasattr(client, "connect_timeout"):
            client.connect_timeout = 4
        client.connect(str(address), 8883, keepalive=15)
        stop = time.monotonic() + 6
        while time.monotonic() < stop and client.loop(timeout=0.5) == 0:
            if "p1status" in values or "p1pct" in values:
                return values
    except _Reconnect:
        raise
    except ssl.SSLCertVerificationError:
        raise ValueError("Cannot verify this printer. Check its serial number or connect via Home Assistant.") from None
    except Exception:
        pass
    finally:
        if client is not None:
            try:
                client.disconnect()
            except Exception:
                pass
    raise ValueError("No printer report. Check LAN access or connect through Home Assistant.")


def _converted(key, raw, unit):
    """Convert compatible source units. A wrong unit must never relabel a value."""
    meta = _FIELDS[key]
    if raw is None:
        return None
    if meta["type"] == "bool":
        if type(raw) is bool:
            return raw
        return {"on": True, "off": False, "connected": True, "disconnected": False,
                "online": True, "offline": False, "plugged in": True, "unplugged": False}.get(str(raw).lower())
    if meta["type"] == "text":
        text = _text(raw)
        return text.replace("_", " ").capitalize() if text else None
    val = _number(raw)
    if val is None:
        return None
    target = meta["unit"]
    src = "".join(unit.lower().split())
    if key == "rate":
        return house_readings._value("price", dict(state=val, attributes={"unit_of_measurement": unit}))
    if target in ("kr", "kr/h") and src:
        raw_unit = unit.strip()
        if target == "kr/h":
            if not src.endswith("/h"):
                return None
            raw_unit = raw_unit.rsplit("/", 1)[0]
        if "/" in raw_unit:
            return None
        try:
            return _number(val * house_readings._price_info(raw_unit)[1])
        except ValueError:
            return None
    if target in ("kW", "W", "kWh"):
        scale = house_readings.power_scale(unit, target)
        return _number(val * scale) if scale is not None else None
    if src and src != target.lower():
        if target == "°C" and src in ("f", "°f"):
            val = (val - 32) / 1.8
        else:
            ratio = {
                "°C": {"c": 1},
                "km": {"m": .001, "mi": 1.609344},
                "min": {"h": 60, "hr": 60, "hours": 60, "hour": 60, "s": 1/60,
                        "minutes": 1, "minute": 1},
                "h": {"min": 1/60, "s": 1/3600, "hours": 1}, "ms": {"s": 1000},
                "m²": {"m2": 1, "ft²": .092903}, "m/s": {"km/h": 1/3.6},
                "": {"layers": 1, "layer": 1, "cleanings": 1, "times": 1},
            }.get(target, {}).get(src)
            if ratio is None:
                return None
            val *= ratio
    if target == "%" and key != "targetPct" and not 0 <= val <= 100:
        return None
    if target in ("min", "ms", "h", "m²", "km", "") and val < 0:
        return None
    return _number(val)


class _Snapshot:
    def __init__(self, config, bindings, now, previous):
        self.config = config
        # Keep mappings reserved even when the account is disabled or unlinked.
        # A blank override explicitly opts out of a legacy House assignment.
        self.bindings = bindings
        self.reserved = {**_inherited(config), **bindings}
        self.now = now
        self.fields = {}
        self.series = {}
        self.previous = previous or {}
        self.checked = set()
        self.providers = {k: dict(state="disconnected", count=0, ts=0)
                          for k in (*ADAPTERS, "roborock", "calendar")}

    def put(self, key, value, provider, device, *, source="", ts=None, state=None, meta=None,
            native_unit=""):
        if self.reserved.get(key) and self.reserved[key] != source:
            return
        info = meta or _FIELDS[key]
        if key == "rate" and native_unit:
            info = dict(info, unit=house_readings.price_unit(native_unit))
        if key in ("cost", "hourCost", "monthCost", "todayCost"):
            if provider == "derived":
                currency = self.fields["rate"]["unit"].split("/")[0]
            else:
                currency = house_readings.price_unit(native_unit.split("/")[0]).split("/")[0]
            info = dict(info, unit=currency + ("/h" if key == "hourCost" else ""))
        if value is not None and info["type"] == "number":
            value = _number(value)
        ts = self.now if ts is None else ts
        if provider == "homeassistant" and value is not None and not (
                -60 <= self.now - ts <= max_age(key, info["unit"])):
            state = "stale"
        if value is None and state != "stale":
            state = "unavailable"
        state = state or "live"
        self.fields[key] = dict(info, id=source or key, provider=provider, device=device,
                                state=state, value=value if state == "live" else None, ts=ts)

    def status(self, name, state, ts=None):
        self.checked.add(name)
        past = self.previous.get("providers", {}).get(name, {})
        last = ts or (self.now if state == "live" else past.get("ts", 0))
        self.providers[name].update(state=state, ts=last)

    def derived(self, key, sources, operation):
        if self.reserved.get(key) or not all(self.fields.get(k, {}).get("state") == "live" for k in sources):
            return
        values = [self.fields[k] for k in sources]
        try:
            value = operation(*(v["value"] for v in values))
        except (ArithmeticError, OverflowError, ValueError):
            return
        self.put(key, value, "derived", "Calculated", ts=min(v["ts"] for v in values))

    def finish(self):
        # A device card may summarize HA data only if there is no independent
        # connection to that device. An explicit health check is authoritative.
        checked = self.checked.copy()
        for item in self.fields.values():
            names = {item["provider"]}
            if item["group"] in ("p1", "p2") and item["provider"] == "homeassistant" and "bambu" not in checked:
                names.add("bambu")
            if item["group"] == "vacuum" and item["provider"] == "homeassistant" and "roborock" not in checked:
                names.add("roborock")
            for name in names.intersection(self.providers):
                p = self.providers[name]
                if item["state"] == "live":
                    p["count"] += 1
                if name in checked:
                    continue
                if p["state"] == "disconnected":
                    self.status(name, "stale" if item["state"] == "stale" else "unavailable")
                if item["state"] == "live":
                    if p["state"] != "live" or item["ts"] > p["ts"]:
                        self.status(name, "live", item["ts"])
        return dict(ts=self.now, fields=self.fields, providers=self.providers, series=self.series)


def _selected(snapshot, samples, client):
    config, now = snapshot.config, snapshot.now
    home = samples.get("home", {})
    extras = samples.get("extras", {})
    up = config.get("house", {}).get("paired") or config.get("integrations", {}).get("homeassistant", {}).get("token")
    if not config.get("hub_ha", True) or not (client or up):
        return
    inherited = _inherited(config)
    keys = snapshot.reserved
    pending = {}
    saved = {v: k for k, v in _HOUSE.items()}
    stamp = home.get("ts", 0)
    fresh = -60 <= now - stamp <= 180
    confirmed = False
    for key, entity in keys.items():
        if not entity:
            continue
        if fresh and inherited.get(key) == entity and saved[key] in home:
            value = home[saved[key]]
            if key in ("grid", "export") and value is not None:
                value /= 1000
            if key in ("p1left", "p2left") and value is not None:
                value *= 60
            if _FIELDS[key]["type"] != "number":
                value = _converted(key, value, "")
            snapshot.put(key, value, "homeassistant", _device(_FIELDS[key]["group"], config),
                         source=entity, ts=home.get("reported", {}).get(saved[key], stamp),
                         native_unit=home.get("price_unit", "") if key == "rate" else "",
                         state="stale" if key == "grid" and home.get("grid_stale") else None)
            confirmed = True
        else:
            pending[key] = entity

    # A fresh House snapshot avoids a second poll for the same printer/room.
    # More than eight mappings use one batch request to avoid blocking the Pi.
    states = {}
    ids = dict.fromkeys(v.split("#")[0] for v in pending.values())
    try:
        if ids or not confirmed:
            client = client or _ha_client(config)
        if len(ids) > 8:
            rows = client.get("/api/states")
            if not isinstance(rows, list):
                raise RuntimeError
            states = {r["entity_id"]: r for r in rows if isinstance(r, dict) and
                      isinstance(r.get("entity_id"), str) and r["entity_id"] in ids}
            del rows
        elif ids:
            for entity in ids:
                row = client.get("/api/states/" + entity)
                if isinstance(row, dict):
                    states[entity] = row
        elif not confirmed and not isinstance(client.get("/api/"), dict):
            raise RuntimeError
        snapshot.status("homeassistant", "live")
    except Exception as exc:
        state = "reconnect" if type(exc).__name__ == "Reconnect" else "unavailable"
        snapshot.status("homeassistant", state)

    for key, entity in pending.items():
        row = states.get(entity.split("#")[0], {})
        data = _reading(entity, row, now, key)
        if key == "event" and entity.startswith("calendar."):
            if client and row:
                events = board_sources._events(client, [entity], states, {}, now)
                _calendar(snapshot, events, now, entity)
            continue
        meta = _FIELDS.get(key)
        value = data["value"] if data else None
        if meta is None:
            meta = dict(label=data["label"] if data else "Sensor", type=data["type"] if data else "text",
                        unit=data["unit"] if data else "", group="ha")
        elif data:
            # Cold startup can precede the first legacy House sample. Preserve
            # that mapping's declared units for sensors that don't report one.
            unit = data["unit"]
            if not unit and inherited.get(key) == entity:
                unit = {"grid": "W", "export": "W", "p1left": "h", "p2left": "h"}.get(key, "")
            value = _converted(key, value, unit)
        device = _device(meta["group"], config)
        snapshot.put(key, value, "homeassistant", device, source=entity, meta=meta,
                     native_unit=data["unit"] if data else "",
                     state=data["state"] if data else None, ts=data["ts"] if data else None)
        if key == "rate" and row and value is not None:
            rates = board_sources._schedule(row, now)
            snapshot.series["prices"] = [dict(ts=r["ts"], value=r["price"]) for r in rates]

    # The original profile editor also has explicit opt-in sensor groups.
    if not -60 <= now - extras.get("ts", 0) <= 180:
        return
    groups = config.get("sources", {})
    for group in ("air", "services", "lab", "prices"):
        for entity in groups.get(group, []):
            row = extras.get("sensors", {}).get(entity)
            if not row or not _eligible(entity):
                continue
            _, key = _suffix(entity.split(".")[1], _HINTS)
            if group == "prices":
                key = "rate"
            if group == "air" and row.get("unit") == "ppm" and "co2" in entity:
                key = "co2"
            if key and key not in snapshot.fields:
                value = _converted(key, row.get("value"), row.get("unit", ""))
                snapshot.put(key, value, "homeassistant", "Home Assistant", source=entity,
                             native_unit=row.get("unit", ""), ts=row.get("ts", extras["ts"]))
    if "prices" not in snapshot.series and "rate" not in snapshot.bindings:
        if snapshot.reserved.get("rate") and extras.get("price_source") != snapshot.reserved["rate"]:
            return
        snapshot.series["prices"] = [dict(ts=r["ts"], value=r["price"]) for r in extras.get("prices", [])
                                     if type(r.get("ts")) is int and _number(r.get("price")) is not None]


def _calendar(snapshot, events, ts, source=""):
    usable = [dict(title=_text(e.get("title")), ts=e["ts"]) for e in events
              if isinstance(e, dict) and type(e.get("ts")) is int and
              e["ts"] >= snapshot.now and _text(e.get("title"))]
    if not usable:
        return
    snapshot.series["events"] = usable[:10]
    today = datetime.fromtimestamp(snapshot.now).date()
    snapshot.put("event", usable[0]["title"], "calendar", "Calendar", ts=ts, source=source)
    for key, event in zip(("next", "later"), usable):
        at = datetime.fromtimestamp(event["ts"])
        snapshot.put(key, at.strftime("%H:%M" if at.date() == today else "%a %H:%M"),
                     "calendar", "Calendar", ts=ts, source=source)


def _weather(snapshot, data):
    stamp = data.get("ts", 0)
    if not -60 <= snapshot.now - stamp <= 3600:
        snapshot.status("weather", "stale" if stamp else "unavailable", stamp)
        return
    snapshot.status("weather", "live", stamp)
    hourly = [dict(ts=r["ts"], temp=r["temp"], rain=r["rain"], code=r["code"])
              for r in data.get("hourly", []) if isinstance(r, dict) and
              all(_number(r.get(k)) is not None for k in ("ts", "temp", "rain", "code"))
              and r["ts"] > snapshot.now]
    snapshot.series["hourly"] = hourly[:48]
    values = {k: data.get(s) for k, s in dict(outside="temp", feels="feels", wind="wind", humidity="humidity").items()}
    if hourly:
        values["rain"] = hourly[0]["rain"]
    code = data.get("code")
    if code is not None:
        for codes, label in (((0,), "Clear"), ((1,), "Mostly clear"), ((2,), "Partly cloudy"), ((3,), "Overcast"),
                             ((45, 48), "Fog"), ((51, 53, 55), "Drizzle"), ((56, 57, 66, 67), "Freezing rain"),
                             ((61, 63, 65), "Rain"), ((71, 73, 75, 77, 85, 86), "Snow"),
                             ((80, 81, 82), "Showers"), ((95, 96, 99), "Thunderstorms")):
            if code in codes:
                values["weather"] = label
                break
    for key in ("sunrise", "sunset"):
        ts = board_sources._stamp(data.get(key))
        if ts:
            moment = datetime.fromtimestamp(ts)
            if moment.date() == datetime.fromtimestamp(snapshot.now).date():
                values[key] = moment.hour * 60 + moment.minute
    for key, value in values.items():
        if value is not None:
            snapshot.put(key, value, "weather", "Open-Meteo", ts=stamp)


def _local(snapshot, samples, enabled):
    extras, stock = samples.get("extras", {}), samples.get("stock", {})
    now = snapshot.now
    fresh = -60 <= now - extras.get("ts", 0) <= 180
    pi = extras.get("pi") if fresh else None
    if not pi:
        pi = board_sources._system()
    snapshot.status("system", "live" if pi else "unavailable")
    for name, key in dict(cpu="piCPU", ram="piRAM", uptime="piUptime", temp="piTemp").items():
        if name in pi:
            value = pi[name] / 3600 if name == "uptime" else pi[name]
            snapshot.put(key, value, "system", "Paperboard")
    # Node 1 is the display itself unless the user assigned another host.
    for src, key in (("cpu", "cpu1"), ("ram", "ram1")):
        if src in pi:
            snapshot.put(key, pi[src], "system", "Paperboard")
    if fresh and "event" not in snapshot.bindings and (
            enabled.get("calendar") or snapshot.providers["homeassistant"]["state"] == "live"):
        _calendar(snapshot, extras.get("events", []), extras["ts"])
    if fresh:
        for src, key in (("short", "shortUse"), ("weekly", "weeklyUse")):
            item = extras.get("codex", {}).get(src)
            if item is not None and (enabled.get("openai") or snapshot.providers["homeassistant"]["state"] == "live"):
                snapshot.put(key, item, "codex", "Codex", ts=extras["ts"])
    if enabled.get("roborock"):
        robot = stock.get("roborock", {})
        ts = board_sources._stamp(robot.get("ts"))
        if ts and -60 <= now - ts <= 180:
            snapshot.status("roborock", "live", ts)
            for name, key in dict(status="robotStatus", battery="robotBattery", current_area="robotArea", pct="robotProgress").items():
                if name in robot and key not in snapshot.fields:
                    snapshot.put(key, _converted(key, robot[name], ""), "roborock", "Roborock", ts=ts)
        else:
            snapshot.status("roborock", "stale" if ts else "unavailable", ts)


def _bambu(snapshot, stock, settings, direct):
    stamp = snapshot.now
    if direct:
        try:
            values = test_bambu(settings.get("ip"), settings.get("serial"), settings.get("access_code"))
        except ValueError as exc:
            snapshot.status("bambu", "reconnect" if isinstance(exc, _Reconnect) else "unavailable")
            return
    else:
        report = stock.get("printer", {})
        stamp = board_sources._stamp(stock.get("last_update", {}).get("printer")) or board_sources._stamp(report.get("ts"))
        if not stamp or not -60 <= snapshot.now - stamp <= 180:
            snapshot.status("bambu", "stale" if stamp else "unavailable", stamp)
            return
        if str(report.get("status", "")).lower() == "offline":
            values = {"p1online": False, "p1status": "Offline"}
        else:
            parts = str(report.get("layers", "")).split("/")
            values = _printer_report(dict(gcode_state=report.get("status"), mc_percent=report.get("percentage"),
                                    mc_remaining_time=report.get("remaining_time"), layer_num=parts[0],
                                    total_layer_num=parts[1] if len(parts) == 2 else None))
    snapshot.status("bambu", "live" if values else "unavailable", stamp if values else None)
    for key, value in values.items():
        snapshot.put(key, value, "bambu", _device("p1", snapshot.config), ts=stamp)


def _calculate(s):
    s.derived("watts", ["grid"], lambda k: round(k * 1000))
    s.derived("cost", ["daily", "rate"], lambda k, r: round(k * r, 2))
    s.derived("hourCost", ["grid", "rate"], lambda k, r: round(k * r, 2))
    s.derived("rateRoom", ["hourGoal", "hourEstimate"], lambda goal, est: goal - est)
    s.derived("targetPct", ["hourEstimate", "hourGoal"], lambda est, goal: round(100 * est / goal))
    s.derived("toTarget", ["target", "charge"], lambda t, c: max(0, t - c))
    s.derived("fullRange", ["range", "charge"], lambda dist, c: round(dist * 100 / c))
    s.derived("gap", ["living", "outside"], lambda a, b: a - b)
    rooms = [k for k in ("living", "bedroom", "workshop") if s.fields.get(k, {}).get("state") == "live"]
    if len(rooms) >= 2:
        s.derived("meanTemp", rooms, lambda *xs: round(sum(xs) / len(xs), 1))
        s.derived("coldest", rooms, min)
        s.derived("hottest", rooms, max)
        s.derived("roomSpan", rooms, lambda *xs: max(xs) - min(xs))
    dt = datetime.fromtimestamp(s.now)
    minute = dt.hour * 60 + dt.minute
    s.derived("daylight", ["sunrise", "sunset"], lambda a, b: (b - a) % 1440)
    s.derived("sunLeft", ["sunrise", "sunset"], lambda a, b: min((a - minute) % 1440, (b - minute) % 1440))
    s.derived("skyPhase", ["sunrise", "sunset"], lambda a, b: "Daylight" if a <= minute < b else "Night")
    for p in ("p1", "p2"):
        s.derived(p + "remain", [p + "total", p + "layer"], lambda a, b: max(0, a - b))
        s.derived(p + "finish", [p + "left"], lambda mins: (dt + timedelta(minutes=mins)).strftime("%H:%M") if mins else None)
    for key in ("short", "weekly"):
        s.derived(key + "Free", [key + "Use"], lambda x: 100 - x)


def _collect_github(s, samples, client):
    if not s.config.get("widgets", {}).get("github"):
        return
    gh = s.config.get("integrations", {}).get("github", {})
    repos = gh.get("repositories") or []
    if not repos:
        return
    readings, series, state, ts = _cached_github(repos[0], gh.get("token", ""), s.now)
    s.status("github", state, ts if state == "live" else None)
    for key, value in readings.items():
        if key in _FIELDS and _FIELDS[key]["group"] == "git":
            s.put(key, value, "github", repos[0], ts=ts)
    if series:
        s.series["commits"] = series


def _collect_bambu(s, samples, client):
    if s.config.get("hub_bambu") or s.config.get("widgets", {}).get("bambu"):
        _bambu(s, samples.get("stock", {}), s.config.get("integrations", {}).get("bambu", {}),
               s.config.get("hub_bambu"))


# Every adapter receives the current snapshot, already sampled inputs and an
# optional HA client. Use put() for normalized fields and status() for explicit
# connection health. Keep provider responses, device settings and credentials
# out of the result. Derived signals run only after every adapter has reported.
ADAPTERS: dict[str, Callable[[_Snapshot, dict, object], None]] = {
    "homeassistant": _selected,
    "weather": lambda s, samples, client: _weather(s, samples.get("weather", {})),
    "system": lambda s, samples, client: _local(s, samples, s.config.get("widgets", {})),
    "bambu": _collect_bambu,
    "github": _collect_github,
}


def fetch(config, bindings=None, samples=None, client=None, previous=None):
    """Collect one display-safe snapshot. samples={} reuses offline/test inputs.

    Network reads stay out of the rendering path. A failed provider cannot stop
    unrelated collectors. No placeholder figures are substituted on failure.
    """
    now = int(time.time())
    s = _Snapshot(config, validate({} if bindings is None else bindings), now, previous)
    if samples is None:
        samples = {}
        loc = config.get("location", {})
        if "lat" in loc and "lon" in loc:
            try:
                samples["weather"] = house_forecast.fetch(loc["lat"], loc["lon"])
            except (RuntimeError, ValueError):
                pass
    for name, sample in ADAPTERS.items():
        try:
            sample(s, samples, client)
        except Exception as exc:
            # A malformed response cannot stop the rest of the screen. Provider
            # exception text may include private URLs, headers and account IDs.
            logging.warning("Integration %s unavailable (%s)", name, type(exc).__name__)
            s.status(name, "reconnect" if isinstance(exc, _Reconnect) else "unavailable")
    _calculate(s)
    return s.finish()

"""Daily white-screen interval on the display's own local clock."""
from datetime import datetime, timedelta
from functools import lru_cache
import re
import time

_HHMM = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


@lru_cache(maxsize=48)
def _boundary(day, clock, zone):
    # Pick the first occurrence of a repeated time in autumn. Move a nonexistent
    # time in spring to the next valid minute, rather than sleeping an extra hour.
    hour, minute = map(int, clock.split(':'))
    point = datetime(day.year, day.month, day.day, hour, minute)
    for _ in range(181):
        stamp = int(point.timestamp())
        if datetime.fromtimestamp(stamp) == point:
            return stamp
        point += timedelta(minutes=1)
    return None


def window(doc, now):
    """Return the active half-open interval, or None. Never depend on an edge event."""
    display = (doc.get('project') or {}).get('displayAll') or {}
    if display.get('sleepEnabled') is not True:
        return None
    start, end = display.get('sleepStart'), display.get('sleepEnd')
    if start == end or not all(isinstance(v, str) and _HHMM.fullmatch(v) for v in (start,end)):
        return None
    today = datetime.fromtimestamp(now).date()
    zone = (time.tzname, time.timezone, time.altzone)
    overnight = end < start
    for day in (today, today - timedelta(days=1)) if overnight else (today,):
        begin = _boundary(day, start, zone)
        finish = _boundary(day + timedelta(days=int(overnight)), end, zone)
        if begin is not None and finish is not None and begin <= now < finish:
            return begin, finish
    return None


def scheduled(doc, now):
    return window(doc, now) is not None

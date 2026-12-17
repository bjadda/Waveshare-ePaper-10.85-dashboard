#!/usr/bin/python3
# -*- coding:utf-8 -*-
import sys
import os
import time
import logging
import threading
import requests
import io
import gc
import socket
import signal
import json
import asyncio
import pickle
import subprocess
import urllib.parse
from getpass import getpass
from dashboard.private_store import private_file
from collections import deque
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from PIL import Image, ImageDraw, ImageOps, ImageEnhance
from dashboard import panel_guard, dashboard_config, dashboard_defaults, dashboard_registry, dashboard_widgets, presentation
from logging.handlers import RotatingFileHandler

# --- SYSTEM LIMITS ---
try:
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (hard, hard))
except ImportError:
    pass  # Offline previews can also run on Windows.
except Exception as e:
    print(f"Failed to set rlimit: {e}")

# --- PATHS ---
BASE_DIR = os.path.dirname(os.path.realpath(__file__))
LIB_DIR = os.path.join(BASE_DIR, 'lib')
FONT_DIR = os.path.join(BASE_DIR, 'fnt')
ICON_DIR = os.path.join(BASE_DIR, 'icons')
LOG_FILE = os.path.join(BASE_DIR, 'dashboard.log')

# ######################
# --- WIDGET TOGGLES ---
# ######################
ENABLE_STRAVA = dashboard_defaults.DEFAULT_WIDGETS['strava']
ENABLE_BAMBU = dashboard_defaults.DEFAULT_WIDGETS['bambu']
ENABLE_ROBOROCK = dashboard_defaults.DEFAULT_WIDGETS['roborock']
ENABLE_ANTIGRAVITY = dashboard_defaults.DEFAULT_WIDGETS['antigravity']
ENABLE_CLAUDE = dashboard_defaults.DEFAULT_WIDGETS['claude']
ENABLE_OPENAI = dashboard_defaults.DEFAULT_WIDGETS['openai']
ENABLE_SPOTIFY = dashboard_defaults.DEFAULT_WIDGETS['spotify']
ENABLE_CALENDAR = dashboard_defaults.DEFAULT_WIDGETS['calendar']
ENABLE_HOMEASSISTANT = dashboard_defaults.DEFAULT_WIDGETS['homeassistant']
ENABLE_GITHUB = dashboard_defaults.DEFAULT_WIDGETS['github']

# --- DYNAMIC WIDGET SLOTS ---
# Each slot keeps today's first-available fallback behavior by default.
# Set rotate=True per slot to cycle through every currently available widget.
WIDGET_SLOTS = {
    slot_name: {
        'widgets': tuple(slot['widgets']),
        'rotate': slot['rotate'],
        'seconds': slot['seconds']
    }
    for slot_name, slot in dashboard_defaults.DEFAULT_WIDGET_SLOTS.items()
}
ACTIVE_PROFILE = 'home'
DISPLAY = {}
house_renderer = None
house_outlook = None
board_sample = {}
SCREEN_REGIONS = dashboard_defaults.DEFAULT_REGIONS.copy()
WIDGET_REFRESH = dict(dashboard_defaults.DEFAULT_REFRESH)
def widget_slot_can_show(widget_id):
    for slot in WIDGET_SLOTS.values():
        widgets = slot.get('widgets', ())
        if widget_id in widgets and (slot.get('rotate', False) or widgets[0] == widget_id):
            return True
    return False
# --- API ENDPOINTS ---
API_ENDPOINTS = {
    'weather': 'https://api.open-meteo.com/v1/forecast',
    'aqi': 'https://air-quality-api.open-meteo.com/v1/air-quality',
    'strava_token': 'https://www.strava.com/oauth/token',
    'strava_auth': 'https://www.strava.com/oauth/authorize',
    'strava_activities': 'https://www.strava.com/api/v3/athlete/activities',
    'btc': 'https://api.coingecko.com/api/v3/coins/bitcoin/market_chart',
    'eth': 'https://api.coingecko.com/api/v3/coins/ethereum/market_chart',
    'lastfm': 'http://ws.audioscrobbler.com/2.0/'
}

# --- CONFIGURATION ---
# Change to your GEO location
LOCATION_LAT = dashboard_defaults.DEFAULT_LOCATION_LAT
LOCATION_LON = dashboard_defaults.DEFAULT_LOCATION_LON

PRINTER_CONF = dict(dashboard_defaults.DEFAULT_PRINTER_CONF)
ROBOROCK_CONF = dict(dashboard_defaults.DEFAULT_ROBOROCK_CONF)
LASTFM_CONF = dict(dashboard_defaults.DEFAULT_LASTFM_CONF)
STRAVA_CONF = {
    'TOKEN_FILE': os.path.join(BASE_DIR, 'strava_token.json')
}

OPENAI_CONF = {
    'LABEL': dashboard_defaults.DEFAULT_OPENAI_CONF['LABEL'],
    'PROJECT_IDS': list(dashboard_defaults.DEFAULT_OPENAI_CONF['PROJECT_IDS']),
    'MODEL_FILTERS': list(dashboard_defaults.DEFAULT_OPENAI_CONF['MODEL_FILTERS'])
}

CALENDAR_CONF = {
    'LABEL': 'CALENDAR',
    'URLS': [],
    'PATH': '',
    'LOOKAHEAD_DAYS': 14,
    'MAX_EVENTS': 3
}

HOMEASSISTANT_CONF = {
    'BASE_URL': '',
    'TOKEN': '',
    'ENTITIES': []
}

GITHUB_CONF = {
    'LABEL': 'GITHUB / DEVOPS',
    'TOKEN': '',
    'REPOSITORIES': []
}

def select_layout(config, now, profile=None):
    """Switch the view without restarting background workers or the panel."""
    global ACTIVE_PROFILE, DISPLAY, SCREEN_REGIONS, WIDGET_REFRESH, WIDGET_SLOTS
    DISPLAY = config.get('display') or {}
    SCREEN_REGIONS = config.get('regions', dashboard_defaults.DEFAULT_REGIONS)
    WIDGET_REFRESH = config.get('refresh', dashboard_defaults.DEFAULT_REFRESH)
    ACTIVE_PROFILE = profile or presentation.profile_at(config, now)
    WIDGET_SLOTS = config['profiles'][ACTIVE_PROFILE]['slots']


def _config_stamp():
    try:
        info = os.stat(dashboard_config.config_path(BASE_DIR))
        return (info.st_ino, info.st_mtime_ns, info.st_size)
    except OSError:
        return None


def _live_layout(now):
    global _runtime_config, _runtime_stamp
    stamp = _config_stamp()
    if stamp is not None and stamp != _runtime_stamp:
        # A configurator save uses atomic replacement. If a manual edit is
        # incomplete, continue showing the last usable configuration.
        try:
            with open(dashboard_config.config_path(BASE_DIR), encoding='utf-8') as src:
                raw = json.load(src)
            if not isinstance(raw, dict):
                raise ValueError('Expected a configuration object')
            _runtime_config = dashboard_config.merge_config(raw, dashboard_defaults.dashboard_config_defaults())
            _runtime_stamp = stamp
        except (OSError, TypeError, ValueError):
            logging.warning('Could not reload the layout. Keeping the last valid settings.')
    select_layout(_runtime_config, now)


def apply_dashboard_config(config=None):
    global LOCATION_LAT, LOCATION_LON
    global ENABLE_STRAVA, ENABLE_BAMBU, ENABLE_ROBOROCK, ENABLE_ANTIGRAVITY
    global ENABLE_CLAUDE, ENABLE_OPENAI, ENABLE_SPOTIFY
    global ENABLE_CALENDAR, ENABLE_HOMEASSISTANT, ENABLE_GITHUB
    global _runtime_config, _runtime_stamp

    if config is None:
        _runtime_stamp = _config_stamp()
        config = dashboard_config.load_config(BASE_DIR, dashboard_defaults.dashboard_config_defaults())
        _runtime_config = config

    LOCATION_LAT = config['location']['lat']
    LOCATION_LON = config['location']['lon']

    ENABLE_STRAVA = config['widgets']['strava']
    ENABLE_BAMBU = config['widgets']['bambu']
    ENABLE_ROBOROCK = config['widgets']['roborock']
    ENABLE_ANTIGRAVITY = config['widgets']['antigravity']
    ENABLE_CLAUDE = config['widgets']['claude']
    ENABLE_OPENAI = config['widgets']['openai']
    ENABLE_SPOTIFY = config['widgets']['spotify']
    ENABLE_CALENDAR = config['widgets']['calendar']
    ENABLE_HOMEASSISTANT = config['widgets']['homeassistant']
    ENABLE_GITHUB = config['widgets']['github']

    PRINTER_CONF.update({
        'IP': config['integrations']['bambu']['ip'],
        'SERIAL': config['integrations']['bambu']['serial'],
        'ACCESS_CODE': config['integrations']['bambu']['access_code']
    })
    ROBOROCK_CONF.update({
        'EMAIL': config['integrations']['roborock']['email']
    })
    LASTFM_CONF.update({
        'API_KEY': config['integrations']['lastfm']['api_key'],
        'USERNAME': config['integrations']['lastfm']['username']
    })
    OPENAI_CONF.update({
        'LABEL': config['integrations']['openai']['label'],
        'PROJECT_IDS': config['integrations']['openai']['project_ids'],
        'MODEL_FILTERS': config['integrations']['openai']['model_filters']
    })
    CALENDAR_CONF.update({
        'LABEL': config['integrations']['calendar']['label'],
        'URLS': config['integrations']['calendar']['urls'],
        'PATH': config['integrations']['calendar']['path'],
        'LOOKAHEAD_DAYS': config['integrations']['calendar']['lookahead_days'],
        'MAX_EVENTS': config['integrations']['calendar']['max_events']
    })
    HOMEASSISTANT_CONF.update({
        'BASE_URL': config['integrations']['homeassistant']['base_url'],
        'TOKEN': config['integrations']['homeassistant']['token'],
        'ENTITIES': config['integrations']['homeassistant']['entities']
    })
    GITHUB_CONF.update({
        'LABEL': config['integrations']['github']['label'],
        'TOKEN': config['integrations']['github']['token'],
        'REPOSITORIES': config['integrations']['github']['repositories']
    })

    select_layout(config, time.time())


apply_dashboard_config()

# --- FILES & SCOPES ---
GMAIL_TOKEN_PATH = os.path.join(BASE_DIR, 'token.json')
ROBOROCK_TOKEN_FILE = os.path.join(BASE_DIR, 'roborock_session.pkl')
ROBOROCK_STATS_FILE = os.path.join(BASE_DIR, 'roborock_stats.json')
GMAIL_SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

if os.path.exists(LIB_DIR):
    sys.path.append(LIB_DIR)

# Load each optional integration independently of the hardware driver.
if ENABLE_ROBOROCK:
    try:
        from roborock.web_api import RoborockApiClient
        from roborock.devices.device_manager import create_device_manager, UserParams
    except ImportError as exc:
        print(f"Roborock unavailable: {exc}")
        ENABLE_ROBOROCK = False

# --- LOGGING ---
logging.getLogger("bambulabs_api").setLevel(logging.CRITICAL)
logging.getLogger("urllib3").setLevel(logging.CRITICAL)
logging.getLogger("roborock").setLevel(logging.CRITICAL)
logging.getLogger("aiomqtt").setLevel(logging.CRITICAL)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S')

console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
file_handler = RotatingFileHandler(LOG_FILE, maxBytes=1 * 1024 * 1024, backupCount=1, delay=True)
file_handler.setFormatter(formatter)

logger.handlers.clear()
logger.addHandler(console_handler)
logger.addHandler(file_handler)

icon_cache = {}
global_printer = None


# The single-core Zero W needs a panel reset before every partial frame.
PANEL_REINIT_EACH_FRAME = (os.cpu_count() or 1) == 1
MAX_PARTIALS = 5


def load_display_driver():
    # Select the backend before the vendor driver allocates GPIO pins.
    # Respect an explicit override and let gpiozero fall back on older images.
    if not os.environ.get("GPIOZERO_PIN_FACTORY"):
        try:
            from gpiozero import Device
            from gpiozero.pins.lgpio import LGPIOFactory
            if Device.pin_factory is None:
                Device.pin_factory = LGPIOFactory()
        except Exception as exc:  # lgpio.error is a direct Exception subclass
            logging.warning("lgpio unavailable, using gpiozero default: %s", exc)
    from waveshare_epd import epd10in85
    return epd10in85


def timeout_handler(signum, frame):
    raise TimeoutError("Display transfer exceeded the hardware watchdog")


@contextmanager
def display_watchdog(seconds):
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)


_in_transfer = False
_stop_requested = False


def request_stop(signum, frame):
    global _stop_requested
    _stop_requested = True
    if not _in_transfer:
        raise SystemExit(0)


@contextmanager
def panel_transfer(epd, seconds, deep=False):
    """Finish the current waveform before a normal stop. Cut power on faults."""
    global _in_transfer
    panel_guard.notify()
    _in_transfer = True
    try:
        with display_watchdog(seconds):
            yield
            if deep:
                epd.sleep()  # includes POF, BUSY, deep sleep and HAT power-down
            else:
                epd.power_off()
    except BaseException:
        try:
            epd.abort_transfer()
        except Exception as exc:
            # Give the independent stop hook a chance to force PWR low.
            raise SystemExit(1) from exc
        raise
    finally:
        _in_transfer = False
        if _stop_requested:
            raise SystemExit(0)


def clear_display(epd, deep=False):
    with panel_transfer(epd, 35, deep=deep):
        if epd.init() == -1:
            raise OSError("Panel initialization failed")
        epd.Clear()


def refresh_display(epd, buf, counter):
    if counter >= MAX_PARTIALS:
        logging.info("Full Refresh cycle")
        with panel_transfer(epd, 35):
            if epd.init() == -1:
                raise OSError("Panel initialization failed")
            epd.display(buf)
        return 0

    logging.info("Partial Refresh")
    with panel_transfer(epd, 30):
        if PANEL_REINIT_EACH_FRAME or not counter:
            if epd.init_Part() == -1:
                raise OSError("Partial initialization failed")
        else:
            epd.power_on()
        epd.display_Partial(buf, 0, 0, epd.width, epd.height)
    return counter + 1


# --- ROBUST NETWORK MANAGER ---
class NetworkManager:
    def __init__(self):
        self.session = None
        self.create_session()

    def create_session(self):
        if self.session:
            try:
                self.session.close()
            except:
                pass
        gc.collect()
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=5, pool_maxsize=10,
            max_retries=requests.adapters.Retry(total=1, backoff_factor=0.5)
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)

    def get_json(self, url, headers=None, data=None, method='GET', timeout=10):
        try:
            if self.session is None: self.create_session()
            if method == 'POST':
                resp = self.session.post(url, headers=headers, data=data, timeout=timeout)
            else:
                resp = self.session.get(url, headers=headers, timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            self.create_session()
            return None

    def get_image(self, url, timeout=15):
        try:
            if self.session is None: self.create_session()
            resp = self.session.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp.content
        except Exception as e:
            self.create_session()
            return None


net = NetworkManager()


def refresh_seconds(widget_id, default):
    return dashboard_config.int_value(
        WIDGET_REFRESH.get(widget_id), default, minimum=5, maximum=86400
    )


def current_utc_iso():
    return datetime.now(timezone.utc).isoformat()


def unfold_ics_lines(text):
    lines = []
    for raw_line in text.replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        if raw_line.startswith((' ', '\t')) and lines:
            lines[-1] += raw_line[1:]
        else:
            lines.append(raw_line)
    return lines


def parse_ics_datetime(value, key):
    value = str(value or '').strip()
    key_upper = str(key or '').upper()
    all_day = 'VALUE=DATE' in key_upper or (len(value) == 8 and value.isdigit())
    try:
        if all_day:
            dt = datetime.strptime(value[:8], '%Y%m%d').replace(tzinfo=timezone.utc)
            return dt, True
        if value.endswith('Z'):
            return datetime.strptime(value, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc), False
        dt = datetime.strptime(value[:15], '%Y%m%dT%H%M%S')
        return dt.replace(tzinfo=timezone.utc), False
    except (TypeError, ValueError):
        return None, all_day


def clean_ics_text(value):
    return str(value or '').replace('\\n', ' ').replace('\\,', ',').replace('\\;', ';').strip()


def parse_ics_events(text):
    events = []
    current = None
    for line in unfold_ics_lines(text):
        if not line:
            continue
        upper = line.upper()
        if upper == 'BEGIN:VEVENT':
            current = {}
            continue
        if upper == 'END:VEVENT':
            if current:
                events.append(current)
            current = None
            continue
        if current is None or ':' not in line:
            continue
        key, value = line.split(':', 1)
        key_name = key.split(';', 1)[0].upper()
        if key_name == 'SUMMARY':
            current['title'] = clean_ics_text(value)
        elif key_name == 'LOCATION':
            current['location'] = clean_ics_text(value)
        elif key_name == 'DTSTART':
            start, all_day = parse_ics_datetime(value, key)
            if start:
                current['start_dt'] = start
                current['start'] = start.isoformat()
                current['all_day'] = all_day
        elif key_name == 'DTEND':
            end, _ = parse_ics_datetime(value, key)
            if end:
                current['end'] = end.isoformat()
    return events


def fetch_calendar_data():
    texts = []
    if net.session is None:
        net.create_session()
    for url in [item for item in CALENDAR_CONF.get('URLS', []) if item]:
        try:
            resp = net.session.get(url, timeout=15)
            resp.raise_for_status()
            texts.append(resp.text)
        except Exception as e:
            logging.error("Calendar fetch failed (%s)", type(e).__name__)

    path = CALENDAR_CONF.get('PATH')
    if path:
        try:
            with open(path, 'r', encoding='utf-8') as calendar_file:
                texts.append(calendar_file.read())
        except OSError as e:
            logging.error("Calendar file unavailable (%s)", type(e).__name__)

    if not texts:
        return {'error': True, 'events': [], 'message': 'No ICS source configured'}

    now = datetime.now(timezone.utc)
    horizon = now + timedelta(days=int(CALENDAR_CONF.get('LOOKAHEAD_DAYS', 14)))
    events = []
    for text in texts:
        for event in parse_ics_events(text):
            start = event.get('start_dt')
            if not start or start < now or start > horizon:
                continue
            events.append(event)

    events.sort(key=lambda item: item.get('start_dt'))
    max_events = int(CALENDAR_CONF.get('MAX_EVENTS', 3))
    clean_events = []
    for event in events[:max_events]:
        clean_events.append({
            'title': event.get('title') or 'Untitled event',
            'start': event.get('start'),
            'end': event.get('end'),
            'all_day': bool(event.get('all_day')),
            'location': event.get('location', '')
        })

    return {
        'error': False,
        'label': CALENDAR_CONF.get('LABEL', 'CALENDAR'),
        'events': clean_events,
        'last_success': current_utc_iso(),
        'stale': False
    }


def fetch_homeassistant_data():
    base_url = str(HOMEASSISTANT_CONF.get('BASE_URL', '')).rstrip('/')
    token = HOMEASSISTANT_CONF.get('TOKEN', '')
    entities = HOMEASSISTANT_CONF.get('ENTITIES', [])
    if not base_url or not token or not entities:
        return {'error': True, 'connected': False, 'entities': [], 'message': 'Home Assistant is not configured'}

    headers = {'Authorization': f"Bearer {token}", 'Accept': 'application/json'}
    output = []
    failures = 0
    for entity in entities[:6]:
        entity_id = str(entity.get('entity_id', '')).strip()
        if not entity_id:
            continue
        url = f"{base_url}/api/states/{urllib.parse.quote(entity_id, safe='')}"
        data = net.get_json(url, headers=headers, timeout=8)
        if not data:
            failures += 1
            continue
        attrs = data.get('attributes', {}) if isinstance(data.get('attributes'), dict) else {}
        output.append({
            'entity_id': entity_id,
            'label': entity.get('label') or attrs.get('friendly_name') or entity_id,
            'state': str(data.get('state', 'unknown')),
            'unit': entity.get('unit') or attrs.get('unit_of_measurement') or '',
            'updated_at': data.get('last_updated')
        })

    return {
        'error': failures > 0 and not output,
        'connected': bool(output),
        'entities': output,
        'last_success': current_utc_iso() if output else None,
        'stale': False,
        'message': 'No entity data fetched' if not output else ''
    }


def github_headers():
    headers = {
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'epaper-dashboard/1.0'
    }
    token = GITHUB_CONF.get('TOKEN')
    if token and os.environ.get('PAPERBOARD_SERVICE') == '1':
        from dashboard import hub_git
        token = hub_git.resolve(_runtime_config)['integrations']['github']['token']
    if token:
        headers['Authorization'] = f"Bearer {token}"
    return headers


def fetch_github_data():
    repos = [repo for repo in GITHUB_CONF.get('REPOSITORIES', []) if '/' in repo]
    if not repos:
        return {'error': True, 'repos': [], 'message': 'No GitHub repositories configured'}

    headers = github_headers()
    results = []
    failures = 0
    for index, repo in enumerate(repos[:4]):
        repo = repo.strip()
        if index == 0 and os.environ.get('PAPERBOARD_SERVICE') == '1':
            # All three dashboard modes run in this process. Reuse the Hub
            # poll for the shared repository, retaining the other three below.
            from dashboard import hub_sources
            token = headers.get('Authorization', '').removeprefix('Bearer ')
            result = hub_sources.classic_github(repo, token, int(time.time()))
            if result is not None:
                results.append(result)
            else:
                failures += 1
            continue
        base = f"https://api.github.com/repos/{repo}"
        pulls = net.get_json(f"{base}/pulls?state=open&per_page=100", headers=headers, timeout=10)
        issues = net.get_json(f"{base}/issues?state=open&per_page=100", headers=headers, timeout=10)
        runs = net.get_json(f"{base}/actions/runs?per_page=1", headers=headers, timeout=10)
        if pulls is None and issues is None and runs is None:
            failures += 1
            continue

        pull_items = pulls if isinstance(pulls, list) else []
        issue_items = issues if isinstance(issues, list) else []
        open_issues = [issue for issue in issue_items if 'pull_request' not in issue]
        latest_run = (runs.get('workflow_runs') or [{}])[0] if isinstance(runs, dict) else {}
        results.append({
            'repo': repo,
            'pulls': len(pull_items),
            'issues': len(open_issues),
            'workflow': latest_run.get('name') or 'workflow',
            'workflow_status': latest_run.get('conclusion') or latest_run.get('status') or 'unknown',
            'updated_at': latest_run.get('updated_at')
        })

    return {
        'error': failures > 0 and not results,
        'label': GITHUB_CONF.get('LABEL', 'GITHUB / DEVOPS'),
        'repos': results,
        'last_success': current_utc_iso() if results else None,
        'stale': False,
        'message': 'No GitHub data fetched' if not results else ''
    }

# --- GLOBAL DATA STORE ---
class DataStore:
    def __init__(self):
        self.lock = threading.Lock()
        self.weather = {}
        self.aqi = 0
        self.strava = {
            'rides': 0, 'total_distance': 0,
            'rides_curr': 0, 'distance_curr': 0,
            'rides_prev': 0, 'distance_prev': 0,
            'bike_total': 0, 'hike_total': 0
        }
        self.printer = {'status': 'OFFLINE'}
        self.gmail_unread = 0
        self.gmail_connected = False
        self.calendar = {'error': False, 'events': []}
        self.homeassistant = {'error': False, 'connected': False, 'entities': []}
        self.github = {'error': False, 'repos': []}
        self.spotify = {'status': 'PAUSED', 'text': '', 'cover': None}
        self.claude = {'error': False, 'five_hour': {}, 'seven_day': {}}
        self.openai = {'error': False, 'window_24h': {}, 'window_7d': {}, 'models': []}
        self.antigravity = {'error': False, 'models': []}
        self.roborock = {
            'status': 'OFFLINE', 'battery': 0, 'is_cleaning': False,
            'current_area': 0.0, 'ref_area': 0.0, 'pct': 0.0, 'last_date': '-'
        }
        self.sysload = {'cpu': 0, 'ram_free': 0, 'history': deque(maxlen=30)}
        self.crypto = {'btc': 0, 'eth': 0, 'btc_hist': [], 'eth_hist': []}
        self.ping = {'current': 0, 'history': deque(maxlen=50)}

        self.last_update = {
            'weather': 0, 'strava': 0, 'printer': 0, 'gmail': 0,
            'spotify': 0, 'crypto': 0, 'sysload': 0, 'ping': 0,
            'calendar': 0, 'homeassistant': 0, 'github': 0,
            'claude': 0, 'openai': 0, 'antigravity': 0
        }


data_store = DataStore()


# --- HELPERS ---
def ping_printer(ip):
    try:
        result = subprocess.run(
            ['ping', '-c', '1', '-W', '1', ip],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return result.returncode == 0
    except:
        return False


def get_cached_icon(name, size, is_white=False):
    key = f"{name}_{size[0]}x{size[1]}_{'white' if is_white else 'black'}"
    if key not in icon_cache:
        path = os.path.join(ICON_DIR, f"{name}.bmp")
        if os.path.exists(path):
            try:
                with Image.open(path) as f_img:
                    img = f_img.convert("L").resize(size)
                    img = ImageOps.invert(img)
                    icon_cache[key] = img.convert("1")
            except:
                return None
        else:
            icon_cache[key] = None
    return icon_cache.get(key)


def time_until(iso_str):
    if not iso_str: return "N/A"
    try:
        # Handling the explicit +00:00 timezone format
        target = datetime.fromisoformat(iso_str.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        diff = target - now
        if diff.total_seconds() < 0: return "Resetting..."
        hours, rem = divmod(diff.total_seconds(), 3600)
        days, hours = divmod(hours, 24)
        if days > 0:
            return f"{int(days)}d {int(hours)}h"
        else:
            minutes = rem // 60
            return f"{int(hours)}h {int(minutes)}m"
    except Exception:
        return "N/A"


def compact_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "0"

    abs_number = abs(number)
    if abs_number >= 1_000_000_000:
        scaled = f"{number / 1_000_000_000:.1f}".rstrip('0').rstrip('.')
        return f"{scaled}B"
    if abs_number >= 1_000_000:
        scaled = f"{number / 1_000_000:.1f}".rstrip('0').rstrip('.')
        return f"{scaled}M"
    if abs_number >= 1_000:
        scaled = f"{number / 1_000:.1f}".rstrip('0').rstrip('.')
        return f"{scaled}K"
    return str(int(number))


def format_model_label(model_name):
    if not model_name:
        return "Unknown"
    known_labels = {
        'gpt-5-codex': 'GPT-5 Codex',
        'gpt-5.3-codex': 'GPT-5.3 Codex',
        'codex-mini-latest': 'Codex Mini'
    }
    return known_labels.get(model_name, model_name.replace('-', ' ')[:20])


def format_window_label(seconds):
    try:
        seconds = int(seconds)
    except (TypeError, ValueError):
        return "Window"
    if seconds >= 3600:
        hours = seconds // 3600
        return f"{hours}h Window"
    if seconds >= 60:
        minutes = seconds // 60
        return f"{minutes}m Window"
    return f"{seconds}s Window"


# --- AUTH & FETCH THREADS ---

def _can_prompt():
    return os.environ.get('PAPERBOARD_SERVICE') != '1' and bool(sys.stdin and sys.stdin.isatty())


def auth_claude():
    global ENABLE_CLAUDE
    if not ENABLE_CLAUDE: return
    try:
        from dashboard import claude
        success = claude.interactive_auth() if _can_prompt() else claude.load_credentials()
        if not success:
            ENABLE_CLAUDE = False
            print("Claude widget is disabled.")
    except ImportError:
        print("dashboard/claude.py not found. Claude widget disabled.")
        ENABLE_CLAUDE = False


def auth_antigravity():
    global ENABLE_ANTIGRAVITY
    if not ENABLE_ANTIGRAVITY: return
    try:
        from dashboard import antigravity
        success = (antigravity.interactive_auth() if _can_prompt()
                   else antigravity.client_credentials() and antigravity.load_tokens())
        if not success:
            ENABLE_ANTIGRAVITY = False
            print("Antigravity widget is disabled.")
    except ImportError:
        print("dashboard/antigravity.py not found. Antigravity widget disabled.")
        ENABLE_ANTIGRAVITY = False


def auth_openai():
    global ENABLE_OPENAI
    if not ENABLE_OPENAI: return
    try:
        from dashboard import openai_codex
        if _can_prompt():
            success = openai_codex.interactive_auth({
                'label': OPENAI_CONF.get('LABEL', 'OPENAI / CODEX'),
                'project_ids': OPENAI_CONF.get('PROJECT_IDS', []),
                'model_filters': OPENAI_CONF.get('MODEL_FILTERS', [])
            })
        else:
            success = openai_codex.load_codex_auth() or openai_codex.load_dashboard_credentials()
        if not success:
            ENABLE_OPENAI = False
            print("OpenAI / Codex widget is disabled.")
    except ImportError:
        print("dashboard/openai_codex.py not found. OpenAI / Codex widget disabled.")
        ENABLE_OPENAI = False


def auth_strava():
    global ENABLE_STRAVA
    if not ENABLE_STRAVA: return

    if os.path.exists(STRAVA_CONF['TOKEN_FILE']):
        return
    if not _can_prompt():
        ENABLE_STRAVA = False
        return

    print("\n--- STRAVA CONFIGURATION REQUIRED ---")
    c_id = input("Enter Strava Client ID (or press Enter to disable): ").strip()
    if not c_id:
        print("Strava is disabled. Fallback widget (System Load) will be used.\n")
        ENABLE_STRAVA = False
        return

    c_secret = getpass("Enter Strava Client Secret: ").strip()

    auth_url = (
        f"{API_ENDPOINTS['strava_auth']}?"
        f"client_id={c_id}&"
        f"response_type=code&"
        f"redirect_uri=http://localhost&"
        f"approval_prompt=force&"
        f"scope=activity:read_all"
    )

    print("\n[!] To get a token with the correct permissions, open this link in your browser:\n")
    print(f"--> {auth_url} <--\n")
    print("Click 'Authorize'. You will be redirected to an empty/error page (localhost).")
    print("Look at the address bar. Copy the 'code' parameter.")

    code_input = getpass("Enter the 'code' from the URL (or paste the full URL): ").strip()

    if not code_input:
        print("Authorization cancelled. Strava is disabled.\n")
        ENABLE_STRAVA = False
        return

    if 'code=' in code_input:
        try:
            parsed = urllib.parse.urlparse(code_input)
            params = urllib.parse.parse_qs(parsed.query)
            code = params.get('code', [code_input])[0]
        except:
            code = code_input.split('code=')[1].split('&')[0]
    else:
        code = code_input

    print("Fetching Access Token...")
    data = {'client_id': c_id, 'client_secret': c_secret, 'code': code, 'grant_type': 'authorization_code'}

    try:
        resp = requests.post(API_ENDPOINTS['strava_token'], data=data, timeout=20)
        resp.raise_for_status()
        token_data = resp.json()
        token_data['client_id'] = c_id
        token_data['client_secret'] = c_secret

        with private_file(STRAVA_CONF['TOKEN_FILE']) as f:
            json.dump(token_data, f, indent=4)
        print("Strava Authorization Successful!\n")
    except Exception as e:
        print(f"Failed to fetch Strava tokens: {type(e).__name__}")
        ENABLE_STRAVA = False


def fetch_strava_data():
    if not os.path.exists(STRAVA_CONF['TOKEN_FILE']): return None
    with open(STRAVA_CONF['TOKEN_FILE'], 'r') as f:
        token_data = json.load(f)

    c_id = token_data.get('client_id')
    c_secret = token_data.get('client_secret')

    if time.time() > token_data.get('expires_at', 0):
        data = {'client_id': c_id, 'client_secret': c_secret, 'grant_type': 'refresh_token',
                'refresh_token': token_data.get('refresh_token')}
        new_token = net.get_json(API_ENDPOINTS['strava_token'], data=data, method='POST')
        if new_token and 'access_token' in new_token:
            new_token['client_id'] = c_id
            new_token['client_secret'] = c_secret
            token_data = new_token
            with private_file(STRAVA_CONF['TOKEN_FILE']) as f:
                json.dump(token_data, f, indent=4)
        else:
            return None

    access_token = token_data['access_token']

    now_year = datetime.now().year
    start_curr_ts = datetime(now_year, 1, 1).timestamp()
    start_prev_ts = datetime(now_year - 1, 1, 1).timestamp()
    end_prev_ts = datetime(now_year - 1, 12, 31, 23, 59, 59).timestamp()

    page = 1
    total_rides, total_dist = 0, 0
    rides_curr, dist_curr = 0, 0
    rides_prev, dist_prev = 0, 0
    bike_total, hike_total = 0, 0

    headers = {"Authorization": f"Bearer {access_token}"}

    while True:
        url = f"{API_ENDPOINTS['strava_activities']}?page={page}&per_page=100"
        activities = net.get_json(url, headers=headers)
        if not activities: break

        for act in activities:
            t = act.get('type')
            d = act.get('distance', 0)
            act_time = datetime.strptime(act['start_date'], "%Y-%m-%dT%H:%M:%SZ").timestamp()

            if t in ['Ride', 'VirtualRide', 'EBikeRide', 'GravelRide', 'MountainBikeRide']:
                total_rides += 1
                total_dist += d
                bike_total += d
                if act_time >= start_curr_ts:
                    rides_curr += 1
                    dist_curr += d
                elif start_prev_ts <= act_time <= end_prev_ts:
                    rides_prev += 1
                    dist_prev += d
            elif t in ['Hike', 'Walk']:
                hike_total += d

        if len(activities) < 100: break
        page += 1

    return {
        "rides": total_rides,
        "total_distance": round(total_dist / 1000, 1),
        "rides_curr": rides_curr,
        "distance_curr": round(dist_curr / 1000, 1),
        "rides_prev": rides_prev,
        "distance_prev": round(dist_prev / 1000, 1),
        "bike_total": round(bike_total / 1000, 1),
        "hike_total": round(hike_total / 1000, 1)
    }


def auth_roborock(email):
    global ENABLE_ROBOROCK
    if not ENABLE_ROBOROCK: return None

    if os.path.exists(ROBOROCK_TOKEN_FILE):
        try:
            with open(ROBOROCK_TOKEN_FILE, "rb") as f:
                return pickle.load(f)
        except:
            pass

    if not _can_prompt():
        ENABLE_ROBOROCK = False
        return None

    print("\n--- ROBOROCK AUTHORIZATION REQUIRED ---")

    async def _do_auth():
        web_api = RoborockApiClient(username=email)
        await web_api.request_code()
        code = getpass("Enter 6-digit Roborock auth code sent to your email (or press Enter to disable): ").strip()
        if not code: return None
        user_data = await web_api.code_login(code)
        with private_file(ROBOROCK_TOKEN_FILE, binary=True) as f: pickle.dump(user_data, f)
        print("Roborock Authorization Successful!\n")
        return user_data

    if sys.platform == "win32": asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    try:
        user_data = asyncio.run(_do_auth())
        if not user_data:
            print("Roborock is disabled. Fallback widget (Ping) will be used.\n")
            ENABLE_ROBOROCK = False
        return user_data
    except Exception as e:
        print(f"Failed to auth Roborock: {type(e).__name__}")
        ENABLE_ROBOROCK = False
        return None


def roborock_update_thread(user_data, email):
    if not ENABLE_ROBOROCK or not user_data: return

    async def _loop():
        ref_area, last_date = 0.0, "-"
        if os.path.exists(ROBOROCK_STATS_FILE):
            try:
                with open(ROBOROCK_STATS_FILE, "r") as f:
                    stats = json.load(f)
                    ref_area, last_date = stats.get("ref_area", 0.0), stats.get("last_date", "-")
            except:
                pass

        user_params = UserParams(username=email, user_data=user_data)
        device_manager = await create_device_manager(user_params)

        short_states = {
            5: "Clean", 6: "Return", 8: "Charge", 10: "Pause",
            17: "Spot", 18: "Room", 22: "Empty", 23: "Wash",
            26: "ToWash", 29: "Map"
        }

        while True:
            try:
                devices = await device_manager.get_devices()
                if devices and devices[0].v1_properties:
                    device = devices[0]
                    status_trait = device.v1_properties.status
                    await status_trait.refresh()
                    current_area = (status_trait.clean_area / 1000000) if status_trait.clean_area else 0

                    is_cleaning = status_trait.state in [5, 6, 10, 17, 18, 22, 23, 26, 29]
                    status_str = short_states.get(status_trait.state, f"S:{status_trait.state}")

                    if not is_cleaning and current_area > 0 and current_area != ref_area:
                        ref_area = current_area
                        last_date = datetime.now().strftime("%d %b %H:%M")
                        with open(ROBOROCK_STATS_FILE, "w") as f: json.dump(
                            {"ref_area": ref_area, "last_date": last_date}, f)

                    pct = (current_area / ref_area) * 100 if is_cleaning and ref_area > 0 else 0.0

                    with data_store.lock:
                        data_store.roborock = {
                            'ts': int(time.time()),
                            'status': status_str, 'battery': status_trait.battery,
                            'is_cleaning': is_cleaning, 'current_area': current_area,
                            'ref_area': ref_area, 'pct': pct, 'last_date': last_date
                        }
            except Exception as e:
                logging.error(f"Roborock error: {type(e).__name__}")
            await asyncio.sleep(60)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_loop())


def update_data_thread():
    global global_printer

    if ENABLE_BAMBU:
        try:
            import bambulabs_api as bl
            global_printer = bl.Printer(PRINTER_CONF['IP'], PRINTER_CONF['ACCESS_CODE'], PRINTER_CONF['SERIAL'])
        except Exception as e:
            logging.error(f"Bambu init error: {type(e).__name__}")
            global_printer = None

    is_connected = False

    while True:
        now = time.time()

        if (LOCATION_LAT or LOCATION_LON) and now - data_store.last_update['weather'] > refresh_seconds('weather', 600):
            weather_url = f"{API_ENDPOINTS['weather']}?latitude={LOCATION_LAT}&longitude={LOCATION_LON}&current=temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m,wind_direction_10m,weather_code,is_day,uv_index&hourly=temperature_2m,precipitation_probability,weather_code,cloud_cover&timezone=auto&forecast_days=2"
            aqi_url = f"{API_ENDPOINTS['aqi']}?latitude={LOCATION_LAT}&longitude={LOCATION_LON}&current=european_aqi&timezone=auto"
            w_data = net.get_json(weather_url)
            a_data = net.get_json(aqi_url)
            with data_store.lock:
                if w_data: data_store.weather = w_data
                if a_data and 'current' in a_data: data_store.aqi = a_data['current'].get('european_aqi', 0)
            data_store.last_update['weather'] = now

        if ENABLE_STRAVA:
            if now - data_store.last_update['strava'] > refresh_seconds('strava', 900):
                try:
                    s_data = fetch_strava_data()
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    logging.warning('Strava data unavailable. Check saved credentials.')
                    s_data = None
                if s_data:
                    with data_store.lock: data_store.strava = s_data
                data_store.last_update['strava'] = now
        if (not ENABLE_STRAVA) or widget_slot_can_show('sysload'):
            if now - data_store.last_update['sysload'] > refresh_seconds('sysload', 30):
                try:
                    with open('/proc/loadavg', 'r') as f:
                        cpu = float(f.read().split()[0]) * 10
                    with open('/proc/meminfo', 'r') as f:
                        lines = f.readlines()
                        free = int(lines[1].split()[1]) // 1024
                    with data_store.lock:
                        data_store.sysload['cpu'] = min(int(cpu), 100)
                        data_store.sysload['ram_free'] = free
                        data_store.sysload['history'].append(min(int(cpu), 100))
                except:
                    pass
                data_store.last_update['sysload'] = now

        if ENABLE_BAMBU:
            update_interval = 5 if is_connected else refresh_seconds('bambu', 15)
            if now - data_store.last_update['printer'] > update_interval:
                is_alive = ping_printer(PRINTER_CONF['IP'])
                if is_alive:
                    try:
                        if not is_connected and global_printer:
                            global_printer.connect()
                            time.sleep(1)
                            is_connected = True
                        if global_printer:
                            status = global_printer.get_state()
                            if status and status != "UNKNOWN":
                                with data_store.lock:
                                    data_store.printer = {
                                        'ts': int(time.time()),
                                        'status': status,
                                        'percentage': global_printer.get_percentage(),
                                        'remaining_time': global_printer.get_time(),
                                        'layers': f"{global_printer.current_layer_num()}/{global_printer.total_layer_num()}"
                                    }
                    except Exception as e:
                        is_connected = False
                        with data_store.lock:
                            data_store.printer = {'status':'OFFLINE','ts':int(time.time())}
                        try:
                            if global_printer: global_printer.disconnect()
                        except:
                            pass
                else:
                    if is_connected:
                        is_connected = False
                        try:
                            global_printer.disconnect()
                        except:
                            pass
                    with data_store.lock:
                        data_store.printer = {'status':'OFFLINE','ts':int(time.time())}
                data_store.last_update['printer'] = now
        if (not ENABLE_BAMBU) or widget_slot_can_show('crypto'):
            if now - data_store.last_update['crypto'] > refresh_seconds('crypto', 600):
                btc_url = f"{API_ENDPOINTS['btc']}?vs_currency=usd&days=7"
                eth_url = f"{API_ENDPOINTS['eth']}?vs_currency=usd&days=7"
                btc_data = net.get_json(btc_url)
                eth_data = net.get_json(eth_url)
                with data_store.lock:
                    if btc_data:
                        prices = [p[1] for p in btc_data.get('prices', [])]
                        if prices:
                            data_store.crypto['btc'] = int(prices[-1])
                            data_store.crypto['btc_hist'] = prices[::max(1, len(prices) // 50)][:50]
                    if eth_data:
                        prices = [p[1] for p in eth_data.get('prices', [])]
                        if prices:
                            data_store.crypto['eth'] = int(prices[-1])
                            data_store.crypto['eth_hist'] = prices[::max(1, len(prices) // 50)][:50]
                data_store.last_update['crypto'] = now

        if (not ENABLE_ROBOROCK and not ENABLE_ANTIGRAVITY) or widget_slot_can_show('ping'):
            if now - data_store.last_update['ping'] > refresh_seconds('ping', 20):
                try:
                    out = subprocess.check_output(['ping', '-c', '1', '-W', '1', '8.8.8.8']).decode('utf-8')
                    ms = float(out.split('time=')[1].split(' ms')[0])
                except:
                    ms = 0
                with data_store.lock:
                    data_store.ping['current'] = int(ms)
                    data_store.ping['history'].append(int(ms))
                data_store.last_update['ping'] = now

        if now - data_store.last_update['gmail'] > refresh_seconds('gmail', 300):
            try:
                creds = None
                if os.path.exists(GMAIL_TOKEN_PATH):
                    from googleapiclient.discovery import build
                    from google.oauth2.credentials import Credentials
                    from google.auth.transport.requests import Request
                    creds = Credentials.from_authorized_user_file(GMAIL_TOKEN_PATH, GMAIL_SCOPES)
                    if creds and creds.expired and creds.refresh_token:
                        creds.refresh(Request())
                        with private_file(GMAIL_TOKEN_PATH) as t: t.write(creds.to_json())
                if creds and creds.valid:
                    service = build('gmail', 'v1', credentials=creds, cache_discovery=False)
                    label_info = service.users().labels().get(userId='me', id='INBOX').execute()
                    with data_store.lock:
                        data_store.gmail_unread = label_info.get('messagesUnread', 0)
                        data_store.gmail_connected = True
            except Exception as exc:
                logging.warning("Gmail update failed (%s)", type(exc).__name__)
            data_store.last_update['gmail'] = now

        if ENABLE_CALENDAR and now - data_store.last_update['calendar'] > refresh_seconds('calendar', 900):
            try:
                calendar_data = fetch_calendar_data()
                with data_store.lock:
                    if calendar_data.get('error') and data_store.calendar.get('events'):
                        data_store.calendar['stale'] = True
                        data_store.calendar['error'] = False
                    else:
                        data_store.calendar = calendar_data
            except Exception as e:
                logging.error(f"Calendar update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.calendar['error'] = True
            data_store.last_update['calendar'] = now

        if ENABLE_HOMEASSISTANT and now - data_store.last_update['homeassistant'] > refresh_seconds('homeassistant', 60):
            try:
                ha_data = fetch_homeassistant_data()
                with data_store.lock:
                    if ha_data.get('error') and data_store.homeassistant.get('entities'):
                        data_store.homeassistant['stale'] = True
                        data_store.homeassistant['error'] = False
                    else:
                        data_store.homeassistant = ha_data
            except Exception as e:
                logging.error(f"Home Assistant update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.homeassistant['error'] = True
            data_store.last_update['homeassistant'] = now

        github_interval = max(900 if os.environ.get('PAPERBOARD_SERVICE') else 0, refresh_seconds('github',300))
        if ENABLE_GITHUB and now - data_store.last_update['github'] > github_interval:
            try:
                github_data = fetch_github_data()
                with data_store.lock:
                    if github_data.get('error') and data_store.github.get('repos'):
                        data_store.github['stale'] = True
                        data_store.github['error'] = False
                    else:
                        data_store.github = github_data
            except Exception as e:
                logging.error(f"GitHub update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.github['error'] = True
            data_store.last_update['github'] = now
        # Claude Data Fetching (Run external script every 10 min)
        if ENABLE_CLAUDE and now - data_store.last_update['claude'] > refresh_seconds('ai_usage', 600):
            try:
                subprocess.run([sys.executable, os.path.join(BASE_DIR, 'dashboard', 'claude.py')], capture_output=True, timeout=30)
                usage_path = os.path.join(BASE_DIR, 'usage.json')
                if os.path.exists(usage_path):
                    with open(usage_path, 'r') as f:
                        usage_data = json.load(f)
                    with data_store.lock:
                        data_store.claude = usage_data
                        if "error" in usage_data and "five_hour" not in usage_data:
                            data_store.claude['error'] = True
                        else:
                            data_store.claude['error'] = False
                else:
                    with data_store.lock:
                        data_store.claude['error'] = True
            except Exception as e:
                logging.error(f"Claude update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.claude['error'] = True
            data_store.last_update['claude'] = now

        if ENABLE_OPENAI and now - data_store.last_update['openai'] > refresh_seconds('ai_usage', 600):
            try:
                subprocess.run([sys.executable, os.path.join(BASE_DIR, 'dashboard', 'openai_codex.py')], capture_output=True, timeout=30)
                openai_usage_path = os.path.join(BASE_DIR, 'openai_usage.json')
                if os.path.exists(openai_usage_path):
                    with open(openai_usage_path, 'r', encoding='utf-8') as f:
                        openai_data = json.load(f)
                    with data_store.lock:
                        data_store.openai = openai_data
                        if "error" in openai_data and "window_24h" not in openai_data:
                            data_store.openai['error'] = True
                        else:
                            data_store.openai['error'] = False
                else:
                    with data_store.lock:
                        data_store.openai['error'] = True
            except Exception as e:
                logging.error(f"OpenAI / Codex update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.openai['error'] = True
            data_store.last_update['openai'] = now

        if ENABLE_ANTIGRAVITY and now - data_store.last_update['antigravity'] > refresh_seconds('antigravity', 60):
            try:
                subprocess.run([sys.executable, os.path.join(BASE_DIR, 'dashboard', 'antigravity.py')], capture_output=True, timeout=30)
                limits_path = os.path.join(BASE_DIR, 'limits.json')
                if os.path.exists(limits_path):
                    with open(limits_path, 'r', encoding='utf-8') as f:
                        limits_data = json.load(f)
                    with data_store.lock:
                        data_store.antigravity = limits_data
                        if "error" in limits_data:
                            data_store.antigravity['error'] = True
                        else:
                            data_store.antigravity['error'] = False
                else:
                    with data_store.lock:
                        data_store.antigravity['error'] = True
            except Exception as e:
                logging.error(f"Antigravity update error: {type(e).__name__}")
                with data_store.lock:
                    data_store.antigravity['error'] = True
            data_store.last_update['antigravity'] = now

        if ENABLE_SPOTIFY and now - data_store.last_update['spotify'] > refresh_seconds('spotify', 20):
            url = f"{API_ENDPOINTS['lastfm']}?method=user.getrecenttracks&user={LASTFM_CONF['USERNAME']}&api_key={LASTFM_CONF['API_KEY']}&format=json&limit=2&rnd={int(now)}"
            s_data = net.get_json(url, timeout=5)
            if s_data:
                try:
                    tracks = s_data.get('recenttracks', {}).get('track', [])
                    if isinstance(tracks, dict): tracks = [tracks]
                    if tracks:
                        current_track = tracks[0]
                        is_playing = current_track.get('@attr', {}).get('nowplaying') == 'true'
                        if is_playing:
                            track_name = current_track.get('name', 'Unknown')
                            artist = current_track.get('artist', {}).get('#text', 'Unknown')
                            img_url = ""
                            for img in current_track.get('image', []):
                                if img.get('size') == 'extralarge': img_url = img.get('#text', '')
                            cover_dithered = None
                            if img_url:
                                img_bytes = net.get_image(img_url)
                                if img_bytes:
                                    img_pil = Image.open(io.BytesIO(img_bytes)).convert("L").resize((120, 120))
                                    enhancer = ImageEnhance.Contrast(img_pil)
                                    img_pil = enhancer.enhance(3.0)
                                    cover_dithered = img_pil.convert("1", dither=Image.NONE)
                            with data_store.lock:
                                data_store.spotify = {'status': 'PLAYING', 'text': f"{artist} - {track_name}",
                                                      'cover': cover_dithered}
                        else:
                            with data_store.lock:
                                data_store.spotify = {'status': 'PAUSED', 'text': '', 'cover': None}
                except:
                    pass
            data_store.last_update['spotify'] = now

        gc.collect()
        time.sleep(1)


# --- GRAPHICS FUNCTIONS ---
def draw_icon(draw, x, y, name, size=(40, 40), is_white=False):
    icon = get_cached_icon(name, size, is_white)
    if icon:
        draw.bitmap((x, y), icon, fill=255 if is_white else 0)
    else:
        draw.rectangle((x, y, x + size[0], y + size[1]), outline=255 if is_white else 0)


def draw_sparkline(draw, x, y, data, max_items=50, width=400, height=60, color=0, style="bar"):
    if not data: return
    max_val = max(data) if max(data) > 0 else 1
    step = width / max(max_items - 1, 1)

    if style == "line":
        points = []
        for i, val in enumerate(data):
            px = x + i * step
            py = y + height - (val / max_val) * height
            points.append((px, py))
        if len(points) > 1: draw.line(points, fill=color, width=2)
    elif style == "bar":
        bar_w = max(int(step) - 1, 1)
        for i, val in enumerate(data):
            bh = int((val / max_val) * height)
            bx = x + i * step
            by = y + height - bh
            draw.rectangle((bx, by, bx + bar_w, y + height), fill=color)


def get_weather_icon(code, is_day=1):
    if code == 0:
        return "icon_sun" if is_day else "icon_moon"
    elif code in [1, 2]:
        return "icon_partly-cloudy-day"
    elif code == 3:
        return "icon_clouds"
    elif code in [45, 48]:
        return "icon_wind"
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "icon_rain"
    elif code in [71, 73, 75, 85, 86]:
        return "icon_snow"
    elif code in [95, 96, 99]:
        return "icon_lightning"
    return "icon_sun"


def snapshot_data_store():
    if not data_store.lock.acquire(timeout=2.0):
        return None

    try:
        sysload = data_store.sysload.copy()
        sysload['history'] = list(sysload.get('history', []))
        ping = data_store.ping.copy()
        ping['history'] = list(ping.get('history', []))

        return {
            'weather': data_store.weather.copy(),
            'aqi': data_store.aqi,
            'strava': data_store.strava.copy(),
            'printer': data_store.printer.copy(),
            'roborock': data_store.roborock.copy(),
            'gmail_unread': data_store.gmail_unread,
            'gmail_connected':data_store.gmail_connected,
            'calendar': data_store.calendar.copy(),
            'homeassistant': data_store.homeassistant.copy(),
            'github': data_store.github.copy(),
            'spotify': data_store.spotify.copy(),
            'claude': data_store.claude.copy(),
            'openai': data_store.openai.copy(),
            'antigravity': data_store.antigravity.copy(),
            'sysload': sysload,
            'crypto': data_store.crypto.copy(),
            'ping': ping,
            'now': datetime.now()
        }
    finally:
        data_store.lock.release()


def is_widget_available(widget_id):
    if widget_id == 'strava':
        return ENABLE_STRAVA
    if widget_id == 'bambu':
        return ENABLE_BAMBU
    if widget_id == 'roborock':
        return ENABLE_ROBOROCK
    if widget_id == 'antigravity':
        return ENABLE_ANTIGRAVITY
    if widget_id == 'ai_usage':
        return ENABLE_CLAUDE or ENABLE_OPENAI
    if widget_id == 'spotify':
        return ENABLE_SPOTIFY
    if widget_id == 'calendar':
        return ENABLE_CALENDAR
    if widget_id == 'homeassistant':
        return ENABLE_HOMEASSISTANT
    if widget_id == 'github':
        return ENABLE_GITHUB
    return widget_id in ('sysload', 'crypto', 'ping', 'time_progress')


def choose_slot_widget(slot_name, now_ts=None):
    slot = WIDGET_SLOTS.get(slot_name, {})
    widgets = slot.get('widgets', ())
    available = [widget_id for widget_id in widgets if is_widget_available(widget_id)]
    if not available:
        return None

    if not slot.get('rotate', False):
        return available[0]

    try:
        seconds = max(1, int(slot.get('seconds', 300)))
    except (TypeError, ValueError):
        seconds = 300

    if now_ts is None:
        now_ts = time.time()
    return available[int(now_ts // seconds) % len(available)]


def get_widget_slot_rects(epd):
    return dashboard_registry.runtime_region_rects(epd.width, epd.height, SCREEN_REGIONS)


def _render_widgets(epd, fonts, now_ts, state=None):
    Himage = Image.new('1', (epd.width, epd.height), 255)
    draw = ImageDraw.Draw(Himage)

    if state is None:
        state = snapshot_data_store()
    if state is None:
        return Himage

    col_w = epd.width // 3
    col1_x = 20
    col2_x = col_w + 20
    col3_x = col_w * 2 + 30
    slot_rects = get_widget_slot_rects(epd)
    dashboard_widgets.configure(
        draw_icon, draw_sparkline, get_weather_icon, time_until,
        compact_number, format_model_label, format_window_label,
        OPENAI_CONF, ENABLE_CLAUDE, ENABLE_OPENAI
    )

    dashboard_widgets.draw_slot(choose_slot_widget('left_top', now_ts), Himage, draw, fonts, state, slot_rects['left_top'][0], slot_rects['left_top'][1], clear_rect=slot_rects['left_top'])
    draw.line((col1_x, 150, col_w - 20, 150), fill=0, width=2)

    dashboard_widgets.draw_slot(choose_slot_widget('left_middle', now_ts), Himage, draw, fonts, state, slot_rects['left_middle'][0], slot_rects['left_middle'][1], clear_rect=slot_rects['left_middle'])
    draw.line((col1_x, 320, col_w - 20, 320), fill=0, width=2)

    dashboard_widgets.draw_slot(choose_slot_widget('left_bottom', now_ts), Himage, draw, fonts, state, slot_rects['left_bottom'][0], slot_rects['left_bottom'][1], clear_rect=slot_rects['left_bottom'])
    draw.line((col_w, 10, col_w, 470), fill=0, width=2)

    dashboard_widgets.draw_weather_panel(draw, fonts, state, slot_rects['weather'][0], col_w)
    draw.line((col_w * 2, 10, col_w * 2, 470), fill=0, width=2)

    dashboard_widgets.draw_time_header(draw, fonts, state, slot_rects['clock'][0])
    draw.line((col3_x, 220, epd.width - 20, 220), fill=0, width=2)

    dashboard_widgets.draw_slot(choose_slot_widget('right_middle', now_ts), Himage, draw, fonts, state, slot_rects['right_middle'][0], slot_rects['right_middle'][1],
                                clear_rect=slot_rects['right_middle'])
    draw.line((col3_x, 380, epd.width - 20, 380), fill=0, width=2)

    dashboard_widgets.draw_gmail_widget(draw, fonts, state, slot_rects['gmail'][0], slot_rects['gmail'][1])

    return Himage


def _render_layout(epd, fonts, now, state=None, config=None):
    current = _runtime_config if config is None else config
    tiles = current['profiles'][ACTIVE_PROFILE].get('tiles')
    if tiles:
        from dashboard import boards
        image = boards.draw(tiles, board_sample, current, now)
        return presentation.finish(image, DISPLAY)
    family = DISPLAY.get('font', 'original')
    if fonts is None or family != 'original':
        fonts = presentation.fonts_for(FONT_DIR, family)
    if ACTIVE_PROFILE == 'house' and house_renderer is not None:
        image = house_renderer(epd, fonts)
    else:
        image = _render_widgets(epd, fonts, now, state)
        if house_outlook is not None:
            from dashboard import on_screen
            image = on_screen.hints(image,sys.modules[__name__],state or snapshot_data_store() or {},now,house_outlook)
    return presentation.finish(image, DISPLAY)


def render_screen(epd, fonts=None):
    """Return the current panel image using one snapshot of display settings."""
    now = time.time()
    _live_layout(now)
    if DISPLAY.get('setup') and house_renderer is not None:
        from dashboard.on_screen import welcome
        return welcome()
    return _render_layout(epd, fonts, now)


def render_preview(config, state=None, profile=None, now=None):
    """Render an unsaved configuration in a separate preview process.

    No GPIO initialization, data fetch, authentication or service startup.
    The preview uses the same module globals as main, so a caller in the
    display daemon must run this function in a separate process.
    """
    now = time.time() if now is None else now
    config = dashboard_config.merge_config(config, dashboard_defaults.dashboard_config_defaults())
    apply_dashboard_config(config)
    select_layout(config, now, profile)
    snapshot = snapshot_data_store() or {}
    if state is not None:
        snapshot.update(state)
    snapshot['now'] = datetime.fromtimestamp(now)
    panel = SimpleNamespace(**dashboard_registry.BASE_SCREEN)
    return _render_layout(panel, None, now, snapshot, config)


# --- MAIN LOOP ---
def main(wait_for_refresh=None, sleep_due=None):
    auth_strava()
    auth_claude()
    auth_openai()
    auth_antigravity()
    roborock_user_data = auth_roborock(ROBOROCK_CONF['EMAIL'])

    signal.signal(signal.SIGALRM, timeout_handler)
    signal.signal(signal.SIGTERM, request_stop)
    epd10in85 = load_display_driver()

    try:
        epd = epd10in85.EPD()
        panel_guard.notify(ready=True)
        # The night path does its own single full clear before deep sleep.
        blanked = not (sleep_due and sleep_due())
        if blanked:
            clear_display(epd)
            time.sleep(1)

        t_data = threading.Thread(target=update_data_thread)
        t_data.daemon = True
        t_data.start()

        if ENABLE_ROBOROCK:
            t_robo = threading.Thread(target=roborock_update_thread, args=(roborock_user_data, ROBOROCK_CONF['EMAIL']))
            t_robo.daemon = True
            t_robo.start()

        refresh_counter = 0 if blanked else MAX_PARTIALS

        while True:
            start_time = time.monotonic()
            try:
                # On the original Zero W the CPU can spend several seconds on
                # rendering. The transfer has its own shorter timeout.
                buf = epd.getbuffer(render_screen(epd))
                refresh_counter = refresh_display(epd, buf, refresh_counter)
                del buf
                if refresh_counter % 10 == 0:
                    gc.collect()
            except TimeoutError:
                logging.exception("Display timed out. Retrying with a full refresh next cycle.")
                refresh_counter = MAX_PARTIALS
            except OSError as exc:
                logging.exception("Display I/O failed")
                if exc.errno == 24:
                    os.execv(sys.executable, ['python'] + sys.argv)
                refresh_counter = MAX_PARTIALS
            except Exception:
                logging.exception("Unexpected error in main")
                refresh_counter = MAX_PARTIALS

            if wait_for_refresh:
                wait_for_refresh(start_time)
            else:
                elapsed = time.monotonic() - start_time
                time.sleep(max(5, 60 - elapsed))

    except KeyboardInterrupt:
        raise SystemExit(0)
    finally:
        signal.alarm(0)
        epd10in85.epdconfig.module_exit(cleanup=True)


if __name__ == '__main__':
    main()

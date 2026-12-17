#!/usr/bin/python3
# -*- coding:utf-8 -*-
import argparse
import copy
import hmac
import io
import json
import os
import platform
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from dashboard import dashboard_config, dashboard_defaults, dashboard_registry

BASE_DIR = os.path.dirname(os.path.realpath(__file__))
DEFAULTS = dashboard_defaults.dashboard_config_defaults()

LOG_SOURCES = {
    'dashboard': 'dashboard.log',
    'claude': 'claude_monitor.log',
    'openai': 'openai_monitor.log',
    'limits': 'limits.log',
}

DEBUG_FILES = {
    'dashboard_config.json': 'dashboard_config.json',
    'dashboard.log': 'dashboard.log',
    'dashboard.log.1': 'dashboard.log.1',
    'claude_monitor.log': 'claude_monitor.log',
    'openai_monitor.log': 'openai_monitor.log',
    'limits.log': 'limits.log',
    'usage.json': 'usage.json',
    'openai_usage.json': 'openai_usage.json',
    'limits.json': 'limits.json',
    'roborock_stats.json': 'roborock_stats.json',
}

PRIVATE_FIELDS = {
    'bambu': 'access_code', 'lastfm': 'api_key', 'homeassistant': 'token',
    'github': 'token', 'calendar': 'urls',
}
WRITE = threading.Lock()
REVISION_KEY = secrets.token_bytes(32)


class InputError(ValueError):
    """Only fixed, non-sensitive messages should be passed to the browser."""


def _read_settings():
    # The display can fall back to defaults on read errors. The editor must
    # never overwrite a damaged but recoverable file with those defaults.
    try:
        with open(dashboard_config.config_path(BASE_DIR), encoding='utf-8-sig') as source:
            raw = json.load(source)
    except FileNotFoundError:
        return dashboard_config.default_config(DEFAULTS)
    if not isinstance(raw, dict):
        raise ValueError('Invalid settings format')
    return dashboard_config.merge_config(raw, DEFAULTS)


def _revision(config):
    # A process-local MAC avoids publishing a reusable hash of the credentials.
    return hmac.digest(REVISION_KEY, json.dumps(config, sort_keys=True).encode(), 'sha256').hex()


def _valid_base(url):
    if not url:
        return True
    try:
        parts = urllib.parse.urlsplit(url)
        return (parts.scheme in ('http', 'https') and bool(parts.hostname) and
                parts.username is None and parts.password is None and not parts.query and
                not parts.fragment and parts.port != 0 and '\\' not in url and
                not any(c.isspace() for c in url))
    except ValueError:
        return False


def _public_settings(config):
    public = copy.deepcopy(config)
    links = public['integrations']
    for provider, field in PRIVATE_FIELDS.items():
        links[provider][field] = [] if field == 'urls' else ''
    if not _valid_base(links['homeassistant']['base_url']):
        links['homeassistant']['base_url'] = ''
    return public


def _config_payload(config):
    return dict(config=_public_settings(config), revision=_revision(config),
                stored=[name for name, field in PRIVATE_FIELDS.items()
                        if config['integrations'][name][field]],
                path=dashboard_config.config_path(BASE_DIR))


def _merge_private(incoming, old):
    """Keep secrets on the device. Never carry a saved secret to a new target."""
    clear = incoming.get('clear', [])
    if (not isinstance(clear, list) or
            not all(isinstance(name, str) and name in PRIVATE_FIELDS for name in clear)):
        raise InputError('Choose the saved credentials to remove.')
    submitted = incoming.get('integrations')
    if not isinstance(submitted, dict):
        raise InputError('Reload the settings and try again.')
    new = dashboard_config.merge_config(incoming, DEFAULTS)
    for provider, field in PRIVATE_FIELDS.items():
        before = old['integrations'][provider]
        target = new['integrations'][provider]
        data = submitted.get(provider, {})
        if not isinstance(data, dict):
            raise InputError('Check the integration settings.')
        value = data.get(field)
        if field == 'urls':
            if isinstance(value, str):
                # Older classic clients submit an empty string or CSV.
                value = dashboard_config.list_value(value)
            if value is not None and not (isinstance(value, list) and all(isinstance(s, str) for s in value)):
                raise InputError('Enter one calendar URL per line.')
            value = dashboard_config.list_value(value or [])
        else:
            if value is not None and not isinstance(value, str):
                raise InputError('Check the new credentials.')
            value = (value or '').strip()
        if provider in clear:
            if value:
                raise InputError('Choose either remove or replace for the same credential.')
            target[field] = [] if field == 'urls' else ''
        elif value:
            target[field] = value
        else:
            if before[field]:
                if provider == 'homeassistant' and before['base_url'] != target['base_url']:
                    raise InputError('Enter a new token or remove the saved token before changing servers.')
                if provider == 'bambu' and any(before[k] != target[k] for k in ('ip','serial')):
                    raise InputError('Enter a new access code or remove the saved code before changing printers.')
            target[field] = before[field]
    if not _valid_base(new['integrations']['homeassistant']['base_url']):
        raise InputError('Use a Home Assistant base URL without embedded credentials or query parameters.')
    return new


def _widget_meta(widget_id, widget):
    return {
        'id': widget_id,
        'label': widget.get('label', widget_id),
        'description': widget.get('description', ''),
        'icon': widget.get('icon', 'grid'),
        'supports': list(widget.get('supports', ())),
        'refreshSeconds': int(widget.get('refresh_seconds', 300)),
    }


WIDGET_META = [
    _widget_meta(widget_id, widget)
    for widget_id, widget in dashboard_registry.WIDGET_REGISTRY.items()
    if widget.get('toggle') == widget_id
]

_DYNAMIC_REGION_TYPES = {
    region.get('type')
    for region in dashboard_registry.DEFAULT_REGIONS.values()
    if region.get('dynamic')
}

SLOT_WIDGET_META = [
    _widget_meta(widget_id, widget)
    for widget_id, widget in dashboard_registry.WIDGET_REGISTRY.items()
    if _DYNAMIC_REGION_TYPES.intersection(set(widget.get('supports', ())))
]

SLOT_META = [
    dict({'id': region_id}, **region)
    for region_id, region in dashboard_registry.DEFAULT_REGIONS.items()
    if region.get('dynamic')
]
HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Waveshare Dashboard Configurator</title>
  <link rel="stylesheet" href="/app.css">
</head>
<body>
  <svg class="svg-sprite" aria-hidden="true" focusable="false">
    <symbol id="icon-activity" viewBox="0 0 24 24"><path d="M3 13h4l2-7 4 14 3-7h5"/></symbol>
    <symbol id="icon-printer" viewBox="0 0 24 24"><path d="M7 8V3h10v5"/><path d="M7 17H5a2 2 0 0 1-2-2v-4a3 3 0 0 1 3-3h12a3 3 0 0 1 3 3v4a2 2 0 0 1-2 2h-2"/><path d="M7 14h10v7H7z"/></symbol>
    <symbol id="icon-vacuum" viewBox="0 0 24 24"><path d="M4 13a8 8 0 0 1 16 0v4H4z"/><path d="M7 17v3m10-3v3"/><path d="M9 11h.01M15 11h.01"/></symbol>
    <symbol id="icon-code" viewBox="0 0 24 24"><path d="m8 9-4 3 4 3"/><path d="m16 9 4 3-4 3"/><path d="m14 5-4 14"/></symbol>
    <symbol id="icon-gauge" viewBox="0 0 24 24"><path d="M4 14a8 8 0 0 1 16 0"/><path d="M12 14l4-5"/><path d="M7 18h10"/></symbol>
    <symbol id="icon-music" viewBox="0 0 24 24"><path d="M9 18V5l10-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="16" cy="16" r="3"/></symbol>
    <symbol id="icon-cpu" viewBox="0 0 24 24"><rect x="7" y="7" width="10" height="10" rx="1"/><path d="M9 1v4m6-4v4M9 19v4m6-4v4M1 9h4m-4 6h4m14-6h4m-4 6h4"/></symbol>
    <symbol id="icon-coins" viewBox="0 0 24 24"><ellipse cx="9" cy="6" rx="6" ry="3"/><path d="M3 6v6c0 1.7 2.7 3 6 3s6-1.3 6-3V6"/><path d="M15 10c3.4.2 6 1.4 6 3s-2.7 3-6 3c-1.2 0-2.4-.2-3.3-.5"/><path d="M21 13v5c0 1.7-2.7 3-6 3-2.3 0-4.3-.6-5.3-1.5"/></symbol>
    <symbol id="icon-wifi" viewBox="0 0 24 24"><path d="M5 13a10 10 0 0 1 14 0"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M12 20h.01"/></symbol>
    <symbol id="icon-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
    <symbol id="icon-calendar" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></symbol>
    <symbol id="icon-home" viewBox="0 0 24 24"><path d="m3 11 9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/></symbol>
    <symbol id="icon-mail" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></symbol>
    <symbol id="icon-grid" viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></symbol>
    <symbol id="icon-save" viewBox="0 0 24 24"><path d="M5 3h12l2 2v16H5z"/><path d="M8 3v6h8V3"/><path d="M8 21v-7h8v7"/></symbol>
    <symbol id="icon-rotate" viewBox="0 0 24 24"><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/><path d="M3 21v-5h5"/><path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M21 3v5h-5"/></symbol>
    <symbol id="icon-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
    <symbol id="icon-trash" viewBox="0 0 24 24"><path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M7 7l1 14h8l1-14"/></symbol>
    <symbol id="icon-up" viewBox="0 0 24 24"><path d="m6 15 6-6 6 6"/></symbol>
    <symbol id="icon-down" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
    <symbol id="icon-eye" viewBox="0 0 24 24"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></symbol>
    <symbol id="icon-terminal" viewBox="0 0 24 24"><path d="m4 7 5 5-5 5"/><path d="M12 17h8"/></symbol>
    <symbol id="icon-github" viewBox="0 0 24 24"><path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.9a3.4 3.4 0 0 0-.9-2.6c3-.3 6.1-1.5 6.1-6.7a5.2 5.2 0 0 0-1.4-3.6 4.8 4.8 0 0 0-.1-3.6s-1.1-.3-3.7 1.4a12.8 12.8 0 0 0-6.8 0C6.6 2.3 5.5 2.6 5.5 2.6a4.8 4.8 0 0 0-.1 3.6A5.2 5.2 0 0 0 4 9.8c0 5.2 3.1 6.4 6.1 6.7a3 3 0 0 0-.8 1.9V22"/></symbol>
  </svg>

  <a class="skip-link" href="#settings">Skip to settings</a>

  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true"><svg><use href="#icon-grid"></use></svg></span>
        <div>
          <p class="eyebrow">Waveshare 10.85 e-paper</p>
          <h1>Dashboard control panel</h1>
        </div>
      </div>
      <nav class="github-actions" aria-label="Project links">
        <a class="github-link" href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard">
          <svg aria-hidden="true"><use href="#icon-github"></use></svg>
          Repository
        </a>
        <a class="github-link" href="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard/issues">
          <svg aria-hidden="true"><use href="#icon-github"></use></svg>
          Issues
        </a>
      </nav>
      <div class="status-stack">
        <span id="saveStatus" class="status-pill" role="status" aria-live="polite">Loading config</span>
        <span id="configPath" class="path-label"></span>
      </div>
    </header>

    <main class="app-grid">
      <aside class="preview-panel" aria-labelledby="previewTitle">
        <div class="panel-heading">
          <span aria-hidden="true"><svg><use href="#icon-grid"></use></svg></span>
          <div>
            <h2 id="previewTitle">Screen map</h2>
            <p>Physical screen regions.</p>
          </div>
        </div>
        <div id="screenPreview" class="screen-preview" aria-label="Dashboard screen region preview"></div>
        <div class="preview-footer">
          <button id="restartButton" class="secondary-button" type="button">
            <svg aria-hidden="true"><use href="#icon-rotate"></use></svg>
            Restart dashboard
          </button>
          <button id="debugBundleButton" class="secondary-button" type="button">
            <svg aria-hidden="true"><use href="#icon-terminal"></use></svg>
            Debug bundle
          </button>
        </div>
      </aside>

      <form id="settings" class="settings" aria-labelledby="settingsTitle">
        <div class="settings-header">
          <div>
            <p class="eyebrow">Runtime settings</p>
            <h2 id="settingsTitle">Compose the dashboard</h2>
          </div>
          <div class="profile-toolbar" aria-label="Dashboard profile controls">
            <label class="profile-select" for="profileSelect">
              <span>Profile</span>
              <select id="profileSelect"></select>
            </label>
            <button id="duplicateProfileButton" class="secondary-button" type="button">Duplicate</button>
            <button id="deleteProfileButton" class="secondary-button" type="button">Delete</button>
          </div>
          <div class="action-row">
            <button id="resetButton" class="secondary-button" type="button">Reset defaults</button>
            <button id="saveButton" class="primary-button" type="submit" disabled>
              <svg aria-hidden="true"><use href="#icon-save"></use></svg>
              Save changes
            </button>
          </div>
        </div>

        <section class="panel" aria-labelledby="widgetsTitle">
          <div class="panel-heading">
            <span aria-hidden="true"><svg><use href="#icon-gauge"></use></svg></span>
            <div>
              <h3 id="widgetsTitle">Widget switches</h3>
              <p>Live data sources and optional panels.</p>
            </div>
          </div>
          <div id="widgetToggles" class="toggle-grid"></div>
        </section>

        <section class="panel" aria-labelledby="slotsTitle">
          <div class="panel-heading">
            <span aria-hidden="true"><svg><use href="#icon-grid"></use></svg></span>
            <div>
              <h3 id="slotsTitle">Screen slots</h3>
              <p>Widget order and rotation by screen region.</p>
            </div>
          </div>
          <div id="slotEditors" class="slot-grid"></div>
        </section>

        <section class="panel" aria-labelledby="locationTitle">
          <div class="panel-heading">
            <span aria-hidden="true"><svg><use href="#icon-wifi"></use></svg></span>
            <div>
              <h3 id="locationTitle">Location</h3>
              <p>Coordinates for weather, air quality, and sunrise calculations.</p>
            </div>
          </div>
          <div class="form-grid">
            <label class="field">
              <span>Latitude</span>
              <input id="locationLat" type="number" step="0.000001" inputmode="decimal" autocomplete="off">
            </label>
            <label class="field">
              <span>Longitude</span>
              <input id="locationLon" type="number" step="0.000001" inputmode="decimal" autocomplete="off">
            </label>
          </div>
        </section>

        <section class="panel" aria-labelledby="integrationsTitle">
          <div class="panel-heading">
            <span aria-hidden="true"><svg><use href="#icon-terminal"></use></svg></span>
            <div>
              <h3 id="integrationsTitle">Integrations</h3>
              <p>Saved credentials stay on the Pi. Leave fields blank to keep them, or enter replacements.</p>
            </div>
          </div>
          <div class="integration-grid">
            <fieldset>
              <legend>Bambu Lab</legend>
              <label class="field"><span>Printer IP</span><input id="bambuIp" autocomplete="off"></label>
              <label class="field"><span>Serial number</span><input id="bambuSerial" autocomplete="off"></label>
              <label class="field secret-field">
                <span>Access code</span>
                <span class="secret-control">
                  <input id="bambuAccessCode" type="password" autocomplete="off">
                  <button class="icon-button reveal-button" type="button" data-target="bambuAccessCode" aria-label="Show Bambu access code" aria-pressed="false"><svg aria-hidden="true"><use href="#icon-eye"></use></svg></button>
                </span>
              </label>
            </fieldset>

            <fieldset>
              <legend>Roborock</legend>
              <label class="field"><span>Account email</span><input id="roborockEmail" type="email" autocomplete="email"></label>
            </fieldset>

            <fieldset>
              <legend>Last.fm</legend>
              <label class="field secret-field">
                <span>API key</span>
                <span class="secret-control">
                  <input id="lastfmApiKey" type="password" autocomplete="off">
                  <button class="icon-button reveal-button" type="button" data-target="lastfmApiKey" aria-label="Show Last.fm API key" aria-pressed="false"><svg aria-hidden="true"><use href="#icon-eye"></use></svg></button>
                </span>
              </label>
              <label class="field"><span>Username</span><input id="lastfmUsername" autocomplete="username"></label>
            </fieldset>

            <fieldset>
              <legend>OpenAI / Codex</legend>
              <label class="field"><span>Widget label</span><input id="openaiLabel" autocomplete="off"></label>
              <label class="field"><span>Project IDs</span><textarea id="openaiProjectIds" rows="3" spellcheck="false"></textarea></label>
              <label class="field"><span>Model filters</span><textarea id="openaiModelFilters" rows="3" spellcheck="false"></textarea></label>
            </fieldset>

            <fieldset>
              <legend>Calendar</legend>
              <label class="field"><span>Label</span><input id="calendarLabel" autocomplete="off"></label>
              <label class="field"><span>ICS URLs</span><textarea id="calendarUrls" rows="3" autocomplete="off" spellcheck="false"></textarea></label>
              <label class="field"><span>Local ICS path</span><input id="calendarPath" autocomplete="off"></label>
              <label class="field"><span>Max events</span><input id="calendarMaxEvents" type="number" min="1" max="10" step="1"></label>
            </fieldset>

            <fieldset>
              <legend>Home Assistant</legend>
              <label class="field"><span>Base URL</span><input id="haBaseUrl" placeholder="http://homeassistant.local:8123" autocomplete="off"></label>
              <label class="field secret-field">
                <span>Long-lived token</span>
                <span class="secret-control">
                  <input id="haToken" type="password" autocomplete="off">
                  <button class="icon-button reveal-button" type="button" data-target="haToken" aria-label="Show Home Assistant token" aria-pressed="false"><svg aria-hidden="true"><use href="#icon-eye"></use></svg></button>
                </span>
              </label>
              <label class="field"><span>Entities</span><textarea id="haEntities" rows="4" spellcheck="false" placeholder="sensor.office_temp | Office | C"></textarea></label>
            </fieldset>

            <fieldset>
              <legend>GitHub / DevOps</legend>
              <label class="field"><span>Widget label</span><input id="githubLabel" autocomplete="off"></label>
              <label class="field secret-field">
                <span>Token</span>
                <span class="secret-control">
                  <input id="githubToken" type="password" autocomplete="off">
                  <button class="icon-button reveal-button" type="button" data-target="githubToken" aria-label="Show GitHub token" aria-pressed="false"><svg aria-hidden="true"><use href="#icon-eye"></use></svg></button>
                </span>
              </label>
              <label class="field"><span>Repositories</span><textarea id="githubRepositories" rows="3" spellcheck="false" placeholder="owner/repo"></textarea></label>
            </fieldset>
          </div>
        </section>
      </form>
    </main>
  </div>

  <script src="/app.js"></script>
</body>
</html>
"""

CSS = r""":root {
  color-scheme: light;
  --paper: #eef2f0;
  --panel: #fffef9;
  --panel-strong: #f8faf8;
  --ink: #181c1f;
  --muted: #5f686f;
  --line: #c9d0cf;
  --line-strong: #879190;
  --cyan: #007d8f;
  --cyan-dark: #005766;
  --amber: #b86800;
  --green: #1d7b4f;
  --red: #b94040;
  --focus: #0f6fff;
  --shadow: 0 18px 50px rgba(24, 28, 31, 0.12);
}

* {
  box-sizing: border-box;
}

html {
  min-width: 320px;
}

body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  line-height: 1.5;
}

button,
input,
select,
textarea {
  font: inherit;
}

button,
input,
select,
textarea {
  border-radius: 6px;
}

svg {
  display: block;
  width: 1.1rem;
  height: 1.1rem;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.9;
}

.svg-sprite {
  display: none;
}

.skip-link {
  position: absolute;
  left: 16px;
  top: 12px;
  z-index: 20;
  transform: translateY(-140%);
  background: var(--ink);
  color: white;
  padding: 10px 12px;
  border-radius: 6px;
}

.skip-link:focus {
  transform: translateY(0);
}

:focus-visible {
  outline: 3px solid var(--focus);
  outline-offset: 3px;
}

.shell {
  width: min(1440px, calc(100% - 32px));
  margin: 0 auto;
  padding: 22px 0 36px;
}

.topbar,
.settings-header,
.panel-heading,
.brand,
.github-actions,
.action-row,
.preview-footer,
.status-stack {
  display: flex;
  align-items: center;
}

.topbar {
  justify-content: space-between;
  gap: 20px;
  padding: 8px 0 20px;
}

.github-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.github-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-height: 34px;
  padding: 6px 10px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: var(--panel);
  color: var(--ink);
  font-weight: 800;
  text-decoration: none;
}

.github-link:hover {
  border-color: var(--cyan);
  color: var(--cyan-dark);
}

.brand {
  gap: 14px;
  min-width: 0;
}

.brand-mark,
.panel-heading > span {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 42px;
  height: 42px;
  border: 1px solid var(--line-strong);
  border-radius: 8px;
  background: var(--panel);
  color: var(--cyan-dark);
}

.brand-mark svg {
  width: 1.35rem;
  height: 1.35rem;
}

.eyebrow {
  margin: 0 0 2px;
  color: var(--cyan-dark);
  font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0;
  text-transform: uppercase;
}

h1,
h2,
h3,
p {
  margin-top: 0;
}

h1 {
  margin-bottom: 0;
  font-size: 1.75rem;
  line-height: 1.12;
}

h2,
h3 {
  margin-bottom: 2px;
  line-height: 1.2;
}

h2 {
  font-size: 1.25rem;
}

h3 {
  font-size: 1.05rem;
}

.panel-heading p,
.preview-slot p,
.field span,
.path-label {
  color: var(--muted);
}

.panel-heading p,
.preview-slot p {
  margin-bottom: 0;
  font-size: 0.92rem;
}

.status-stack {
  align-items: flex-end;
  flex-direction: column;
  gap: 6px;
  min-width: 220px;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 7px 12px;
  border: 1px solid var(--line-strong);
  border-radius: 999px;
  background: var(--panel);
  color: var(--muted);
  font-weight: 700;
}

.status-pill.is-dirty {
  border-color: var(--amber);
  color: var(--amber);
}

.status-pill.is-saved {
  border-color: var(--green);
  color: var(--green);
}

.status-pill.is-error {
  border-color: var(--red);
  color: var(--red);
}

.path-label {
  font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
  font-size: 0.78rem;
  overflow-wrap: anywhere;
  text-align: right;
}

.app-grid {
  display: grid;
  grid-template-columns: minmax(300px, 420px) minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.preview-panel,
.panel {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel);
}

.preview-panel {
  position: sticky;
  top: 16px;
  padding: 16px;
  box-shadow: var(--shadow);
}

.panel {
  padding: 16px;
}

.panel + .panel {
  margin-top: 14px;
}

.panel-heading {
  gap: 12px;
  align-items: flex-start;
  margin-bottom: 14px;
}

.screen-preview {
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: repeat(3, minmax(88px, 1fr));
  gap: 8px;
  aspect-ratio: 10 / 7.46;
  min-height: 300px;
  padding: 10px;
  border: 2px solid var(--ink);
  border-radius: 6px;
  background:
    linear-gradient(#d5dddc 1px, transparent 1px),
    linear-gradient(90deg, #d5dddc 1px, transparent 1px),
    #fbfcfa;
  background-size: 18px 18px;
}

.preview-slot {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: space-between;
  width: 100%;
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  background: rgba(255, 254, 249, 0.92);
  color: var(--ink);
  text-align: left;
  cursor: pointer;
}

.preview-slot:hover {
  border-color: var(--cyan);
}

.preview-slot[data-slot="right_middle"] {
  grid-column: 2;
  grid-row: 2 / 4;
}

.preview-slot[data-slot="left_top"] {
  grid-column: 1;
  grid-row: 1;
}

.preview-slot[data-slot="left_middle"] {
  grid-column: 1;
  grid-row: 2;
}

.preview-slot[data-slot="left_bottom"] {
  grid-column: 1;
  grid-row: 3;
}

.preview-slot[data-slot="weather"] {
  grid-column: 2;
  grid-row: 1;
  cursor: default;
}

.slot-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 800;
}

.slot-name svg {
  color: var(--cyan-dark);
}

.slot-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 100%;
  padding: 3px 8px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-strong);
  color: var(--muted);
  font-size: 0.8rem;
  font-weight: 700;
}

.chip svg {
  width: 0.9rem;
  height: 0.9rem;
}

.preview-footer,
.settings-header {
  justify-content: space-between;
  gap: 12px;
  margin-top: 14px;
}

.settings-header {
  margin-top: 0;
  margin-bottom: 14px;
  padding: 14px 16px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel);
}

.action-row {
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.profile-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: flex-end;
  gap: 8px;
}

.profile-select {
  display: grid;
  gap: 5px;
  min-width: 180px;
  color: var(--muted);
  font-weight: 800;
}

.profile-select select {
  min-height: 40px;
}
.primary-button,
.secondary-button,
.icon-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 40px;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  font-weight: 800;
  cursor: pointer;
}

.primary-button {
  padding: 0 14px;
  background: var(--ink);
  color: white;
  border-color: var(--ink);
}

.secondary-button {
  padding: 0 12px;
  background: var(--panel-strong);
  color: var(--ink);
}

.primary-button:hover,
.secondary-button:hover,
.icon-button:hover {
  border-color: var(--cyan);
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.toggle-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.switch-row {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  min-height: 76px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel-strong);
}

.switch-row strong,
.slot-item strong {
  display: block;
  overflow-wrap: anywhere;
}

.switch-row small {
  display: block;
  color: var(--muted);
}

.switch-row input[type="checkbox"],
.rotate-row input[type="checkbox"] {
  appearance: none;
  position: relative;
  width: 48px;
  height: 28px;
  border: 2px solid var(--line-strong);
  border-radius: 999px;
  background: #dfe6e4;
  cursor: pointer;
}

.switch-row input[type="checkbox"]::after,
.rotate-row input[type="checkbox"]::after {
  content: "";
  position: absolute;
  top: 3px;
  left: 3px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: white;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
  transition: transform 0.18s ease;
}

.switch-row input[type="checkbox"]:checked,
.rotate-row input[type="checkbox"]:checked {
  border-color: var(--cyan-dark);
  background: var(--cyan);
}

.switch-row input[type="checkbox"]:checked::after,
.rotate-row input[type="checkbox"]:checked::after {
  transform: translateX(20px);
}

.slot-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.slot-editor {
  min-width: 0;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel-strong);
}

.slot-editor h4 {
  margin: 0 0 4px;
  font-size: 1rem;
}

.slot-editor > p {
  margin: 0 0 10px;
  color: var(--muted);
  font-size: 0.88rem;
}

.slot-list {
  display: grid;
  gap: 8px;
  margin: 0 0 10px;
  padding: 0;
  list-style: none;
}

.slot-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  gap: 8px;
  align-items: center;
  min-width: 0;
  padding: 8px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--panel);
}

.slot-actions {
  display: flex;
  gap: 4px;
}

.icon-button {
  width: 36px;
  min-height: 36px;
  padding: 0;
  background: white;
  color: var(--ink);
}

.slot-add {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 8px;
}

.rotate-row {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 8px;
  align-items: center;
  margin-top: 12px;
}

.rotate-row label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 800;
}

.seconds-field {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
  color: var(--muted);
  font-size: 0.9rem;
}

.seconds-field input {
  width: 92px;
}

.form-grid,
.integration-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

fieldset {
  margin: 0;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--panel-strong);
}

legend {
  padding: 0 6px;
  font-weight: 900;
}

.field {
  display: grid;
  gap: 5px;
  min-width: 0;
  margin-bottom: 10px;
  font-weight: 750;
}

.field:last-child {
  margin-bottom: 0;
}

input,
select,
textarea {
  width: 100%;
  min-width: 0;
  border: 1px solid var(--line-strong);
  background: white;
  color: var(--ink);
  padding: 9px 10px;
}

textarea {
  resize: vertical;
}

.secret-control {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 6px;
}

.credential-removal {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 0 12px;
  font-size: .88rem;
}
.credential-removal input { width: auto; }

@media (max-width: 1040px) {
  .app-grid {
    grid-template-columns: 1fr;
  }

  .preview-panel {
    position: static;
  }
}

@media (max-width: 760px) {
  .shell {
    width: min(100% - 20px, 1440px);
    padding-top: 12px;
  }

  .topbar,
  .settings-header {
    align-items: flex-start;
    flex-direction: column;
  }

  .github-actions,
  .status-stack,
  .action-row,
  .profile-toolbar,
  .preview-footer {
    align-items: stretch;
    width: 100%;
  }

  .path-label {
    text-align: left;
  }

  .screen-preview,
  .toggle-grid,
  .slot-grid,
  .form-grid,
  .integration-grid {
    grid-template-columns: 1fr;
  }

  .screen-preview {
    grid-template-rows: repeat(5, minmax(74px, auto));
    aspect-ratio: auto;
  }

  .preview-slot,
  .preview-slot[data-slot] {
    grid-column: auto;
    grid-row: auto;
  }

  .slot-add,
  .rotate-row {
    grid-template-columns: 1fr;
  }

  .seconds-field {
    justify-content: flex-start;
  }

  .primary-button,
  .secondary-button {
    width: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    scroll-behavior: auto !important;
    transition: none !important;
  }
}
"""

JS = r"""const state = {
  config: null,
  defaults: null,
  meta: null,
  dirty: false
};

const els = {};
const privateInputs = [
  ["homeassistant", "token", "haToken", "token"],
  ["github", "token", "githubToken", "token"],
  ["lastfm", "api_key", "lastfmApiKey", "API key"],
  ["bambu", "access_code", "bambuAccessCode", "access code"],
  ["calendar", "urls", "calendarUrls", "calendar URLs"]
];

// Keep replacement values out of the general configuration and preview state.
function resetPrivateInputs(stored = []) {
  state.stored = stored;
  document.querySelectorAll(".credential-removal").forEach(node => node.remove());
  for (const [provider, , id, label] of privateInputs) {
    const field = els[id];
    field.value = "";
    field.disabled = false;
    field.placeholder = stored.includes(provider) ? "Saved on Pi · leave blank to keep" : "Not configured";
    const reveal = field.closest(".field").querySelector(".reveal-button");
    if (reveal) {
      field.type = "password";
      reveal.setAttribute("aria-pressed", "false");
      reveal.setAttribute("aria-label", "Show new " + label);
      reveal.disabled = false;
    }
    if (!stored.includes(provider)) continue;
    const row = document.createElement("label");
    row.className = "credential-removal";
    const remove = document.createElement("input");
    remove.type = "checkbox";
    remove.dataset.removeProvider = provider;
    remove.addEventListener("change", () => {
      field.value = "";
      field.disabled = remove.checked;
      if (reveal) reveal.disabled = remove.checked;
      setDirty();
    });
    row.append(remove, "Remove saved " + label + " on save");
    field.closest(".field").after(row);
  }
}

function submission() {
  const draft = clone(state.config);
  draft.revision = state.revision;
  draft.clear = Array.from(document.querySelectorAll("[data-remove-provider]:checked"),
                           box => box.dataset.removeProvider);
  for (const [provider, key, id] of privateInputs) {
    const value = els[id].disabled ? "" : els[id].value.trim();
    draft.integrations[provider][key] = key === "urls" ? textToList(value) : value;
  }
  return draft;
}

function icon(name) {
  return `<svg aria-hidden="true"><use href="#icon-${name}"></use></svg>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function listToText(values) {
  return Array.isArray(values) ? values.join("\n") : "";
}


function entitiesToText(values) {
  return Array.isArray(values) ? values.map((entity) => {
    if (typeof entity === "string") return entity;
    return [entity.entity_id || entity.topic || "", entity.label || "", entity.unit || ""]
      .filter(Boolean)
      .join(" | ");
  }).join("\n") : "";
}

function textToEntities(value) {
  return String(value || "")
    .split(/\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const parts = line.split("|").map((part) => part.trim());
      return {
        entity_id: parts[0] || "",
        label: parts[1] || parts[0] || "",
        unit: parts[2] || ""
      };
    })
    .filter((entity) => entity.entity_id);
}
function textToList(value) {
  return String(value || "")
    .split(/\n|,/)
    .map((item) => item.trim())
    .filter(Boolean);
}

function setStatus(message, tone = "") {
  els.saveStatus.textContent = message;
  els.saveStatus.className = `status-pill ${tone}`.trim();
}

function setDirty(dirty = true) {
  state.dirty = dirty;
  els.saveButton.disabled = !dirty;
  if (dirty) {
    setStatus("Unsaved changes", "is-dirty");
  }
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function widgetById(id) {
  return state.meta.slotWidgets.find((widget) => widget.id === id) || {
    id,
    label: id,
    icon: "grid"
  };
}

function slotById(id) {
  return state.meta.slots.find((slot) => slot.id === id) || {
    id,
    label: id,
    description: ""
  };
}

function ensureConfigShape() {
  state.config.location ||= {};
  state.config.widgets ||= {};
  state.config.integrations ||= {};
  state.config.integrations.bambu ||= {};
  state.config.integrations.roborock ||= {};
  state.config.integrations.lastfm ||= {};
  state.config.integrations.openai ||= {};
  state.config.integrations.calendar ||= {};
  state.config.integrations.homeassistant ||= {};
  state.config.integrations.github ||= {};
  state.config.profiles ||= clone(state.defaults?.profiles || {});
  state.config.active_profile ||= state.defaults?.active_profile || Object.keys(state.config.profiles)[0] || "home";
  state.config.slots ||= {};

  for (const slot of state.meta.slots) {
    state.config.slots[slot.id] ||= { widgets: [], rotate: false, seconds: 300 };
    state.config.slots[slot.id].widgets ||= [];
  }
}

function activeProfile() {
  ensureConfigShape();
  if (!state.config.profiles[state.config.active_profile]) {
    const first = Object.keys(state.config.profiles)[0] || "home";
    state.config.active_profile = first;
  }
  return state.config.profiles[state.config.active_profile];
}

function syncActiveProfileMirror() {
  const profile = activeProfile();
  profile.slots ||= {};
  profile.slots = clone(state.config.slots || {});
}

function loadActiveProfileSlots() {
  const profile = activeProfile();
  profile.slots ||= {};
  state.config.slots = clone(profile.slots);
  for (const slot of state.meta.slots) {
    state.config.slots[slot.id] ||= { widgets: [], rotate: false, seconds: 300 };
    state.config.slots[slot.id].widgets ||= [];
  }
}

function renderProfiles() {
  const entries = Object.entries(state.config.profiles || {});
  els.profileSelect.innerHTML = entries.map(([id, profile]) =>
    `<option value="${escapeHtml(id)}" ${id === state.config.active_profile ? "selected" : ""}>${escapeHtml(profile.label || id)}</option>`
  ).join("");
  els.deleteProfileButton.disabled = entries.length <= 1;
}
function renderWidgets() {
  els.widgetToggles.innerHTML = state.meta.widgets.map((widget) => {
    const checked = state.config.widgets[widget.id] ? "checked" : "";
    const id = `widget-${widget.id}`;
    return `
      <label class="switch-row" for="${id}">
        ${icon(widget.icon)}
        <span>
          <strong>${escapeHtml(widget.label)}</strong>
          <small>${escapeHtml(widget.description)}</small>
        </span>
        <input id="${id}" type="checkbox" data-widget="${escapeHtml(widget.id)}" ${checked}>
      </label>
    `;
  }).join("");
}

function renderPreview() {
  const fixedWeather = `
    <article class="preview-slot" data-slot="weather" aria-label="Weather region">
      <span class="slot-name">${icon("wifi")} Weather</span>
      <p>Fixed daily context area</p>
      <span class="slot-meta"><span class="chip">Always on</span></span>
    </article>
  `;

  const slots = state.meta.slots.map((slot) => {
    const config = state.config.slots[slot.id] || {};
    const selected = (config.widgets || []).map(widgetById);
    const label = selected.length ? selected.map((widget) => widget.label).join(", ") : "No widgets selected";
    const chips = selected.slice(0, 3).map((widget) => `<span class="chip">${icon(widget.icon)} ${escapeHtml(widget.label)}</span>`).join("");
    const extra = selected.length > 3 ? `<span class="chip">+${selected.length - 3} more</span>` : "";
    const rotate = config.rotate ? `<span class="chip">${icon("rotate")} ${Number(config.seconds || 300)}s</span>` : `<span class="chip">Priority</span>`;
    return `
      <button class="preview-slot" type="button" data-slot="${escapeHtml(slot.id)}" aria-label="Edit ${escapeHtml(slot.label)} slot: ${escapeHtml(label)}">
        <span>
          <span class="slot-name">${icon("grid")} ${escapeHtml(slot.label)}</span>
          <p>${escapeHtml(label)}</p>
        </span>
        <span class="slot-meta">${chips}${extra}${rotate}</span>
      </button>
    `;
  }).join("");

  els.screenPreview.innerHTML = fixedWeather + slots;
}

function renderSlots() {
  els.slotEditors.innerHTML = state.meta.slots.map((slot) => {
    const config = state.config.slots[slot.id] || { widgets: [], rotate: false, seconds: 300 };
    const selected = config.widgets || [];
    const selectedRows = selected.map((widgetId, index) => {
      const widget = widgetById(widgetId);
      return `
        <li class="slot-item">
          ${icon(widget.icon)}
          <strong>${escapeHtml(widget.label)}</strong>
          <span class="slot-actions">
            <button class="icon-button" type="button" data-slot="${escapeHtml(slot.id)}" data-index="${index}" data-action="up" aria-label="Move ${escapeHtml(widget.label)} up" title="Move up" ${index === 0 ? "disabled" : ""}>${icon("up")}</button>
            <button class="icon-button" type="button" data-slot="${escapeHtml(slot.id)}" data-index="${index}" data-action="down" aria-label="Move ${escapeHtml(widget.label)} down" title="Move down" ${index === selected.length - 1 ? "disabled" : ""}>${icon("down")}</button>
            <button class="icon-button" type="button" data-slot="${escapeHtml(slot.id)}" data-index="${index}" data-action="remove" aria-label="Remove ${escapeHtml(widget.label)}" title="Remove">${icon("trash")}</button>
          </span>
        </li>
      `;
    }).join("");

    const available = state.meta.slotWidgets
      .filter((widget) => !selected.includes(widget.id) && (!slot.type || (widget.supports || []).includes(slot.type)))
      .map((widget) => `<option value="${escapeHtml(widget.id)}">${escapeHtml(widget.label)}</option>`)
      .join("");

    const rotateId = `${slot.id}-rotate`;
    const secondsId = `${slot.id}-seconds`;
    const selectId = `${slot.id}-add`;
    return `
      <section class="slot-editor" id="slot-editor-${escapeHtml(slot.id)}" aria-labelledby="${escapeHtml(slot.id)}-title">
        <h4 id="${escapeHtml(slot.id)}-title">${escapeHtml(slot.label)}</h4>
        <p>${escapeHtml(slot.description)}</p>
        <ul class="slot-list" aria-label="${escapeHtml(slot.label)} widget priority">
          ${selectedRows || `<li class="slot-item"><span></span><strong>No widgets selected</strong><span></span></li>`}
        </ul>
        <div class="slot-add">
          <label class="field" for="${selectId}">
            <span>Add widget</span>
            <select id="${selectId}" data-slot="${escapeHtml(slot.id)}">${available || '<option value="">All widgets selected</option>'}</select>
          </label>
          <button class="secondary-button" type="button" data-slot="${escapeHtml(slot.id)}" data-action="add" ${available ? "" : "disabled"}>
            ${icon("plus")}
            Add
          </button>
        </div>
        <div class="rotate-row">
          <label for="${rotateId}">
            <input id="${rotateId}" type="checkbox" data-slot="${escapeHtml(slot.id)}" data-action="rotate" ${config.rotate ? "checked" : ""}>
            Rotate selected widgets
          </label>
          <label class="seconds-field" for="${secondsId}">
            Seconds
            <input id="${secondsId}" type="number" min="30" max="86400" step="30" value="${Number(config.seconds || 300)}" data-slot="${escapeHtml(slot.id)}" data-action="seconds">
          </label>
        </div>
      </section>
    `;
  }).join("");
}

function renderFields() {
  els.locationLat.value = state.config.location.lat ?? "";
  els.locationLon.value = state.config.location.lon ?? "";
  els.bambuIp.value = state.config.integrations.bambu.ip ?? "";
  els.bambuSerial.value = state.config.integrations.bambu.serial ?? "";
  els.roborockEmail.value = state.config.integrations.roborock.email ?? "";
  els.lastfmUsername.value = state.config.integrations.lastfm.username ?? "";
  els.openaiLabel.value = state.config.integrations.openai.label ?? "OPENAI / CODEX";
  els.openaiProjectIds.value = listToText(state.config.integrations.openai.project_ids);
  els.openaiModelFilters.value = listToText(state.config.integrations.openai.model_filters);
  els.calendarLabel.value = state.config.integrations.calendar.label ?? "CALENDAR";
  els.calendarPath.value = state.config.integrations.calendar.path ?? "";
  els.calendarMaxEvents.value = state.config.integrations.calendar.max_events ?? 3;
  els.haBaseUrl.value = state.config.integrations.homeassistant.base_url ?? "";
  els.haEntities.value = entitiesToText(state.config.integrations.homeassistant.entities);
  els.githubLabel.value = state.config.integrations.github.label ?? "GITHUB / DEVOPS";
  els.githubRepositories.value = listToText(state.config.integrations.github.repositories);
}

function renderAll() {
  ensureConfigShape();
  renderProfiles();
  renderWidgets();
  renderSlots();
  renderPreview();
  renderFields();
}
function updateConfigFromFields() {
  state.config.location.lat = Number(els.locationLat.value);
  state.config.location.lon = Number(els.locationLon.value);
  state.config.integrations.bambu.ip = els.bambuIp.value.trim();
  state.config.integrations.bambu.serial = els.bambuSerial.value.trim();
  state.config.integrations.roborock.email = els.roborockEmail.value.trim();
  state.config.integrations.lastfm.username = els.lastfmUsername.value.trim();
  state.config.integrations.openai.label = els.openaiLabel.value.trim() || "OPENAI / CODEX";
  state.config.integrations.openai.project_ids = textToList(els.openaiProjectIds.value);
  state.config.integrations.openai.model_filters = textToList(els.openaiModelFilters.value);
  state.config.integrations.calendar.label = els.calendarLabel.value.trim() || "CALENDAR";
  state.config.integrations.calendar.path = els.calendarPath.value.trim();
  state.config.integrations.calendar.max_events = Number(els.calendarMaxEvents.value || 3);
  state.config.integrations.homeassistant.base_url = els.haBaseUrl.value.trim();
  state.config.integrations.homeassistant.entities = textToEntities(els.haEntities.value);
  state.config.integrations.github.label = els.githubLabel.value.trim() || "GITHUB / DEVOPS";
  state.config.integrations.github.repositories = textToList(els.githubRepositories.value);
}

async function loadConfig() {
  const response = await fetch("/api/config", { headers: { "Accept": "application/json" } });
  if (!response.ok) throw new Error(`Load failed: ${response.status}`);
  const payload = await response.json();
  state.config = payload.config;
  state.revision = payload.revision;
  state.defaults = payload.defaults;
  state.meta = payload.meta;
  resetPrivateInputs(payload.stored);
  els.configPath.textContent = payload.path;
  els.restartButton.disabled = !payload.meta.canRestart;
  els.restartButton.title = payload.meta.canRestart ? "Restart the systemd dashboard service" : "Start this server with --allow-restart to enable service restarts";
  loadActiveProfileSlots();
  renderAll();
  setDirty(false);
  setStatus("Config loaded", "is-saved");
}

async function saveConfig(event) {
  event.preventDefault();
  updateConfigFromFields();
  syncActiveProfileMirror();
  setStatus("Saving...", "");
  els.saveButton.disabled = true;
  const response = await fetch("/api/config", {
    method: "POST",
    headers: { "Content-Type": "application/json", "Accept": "application/json" },
    body: JSON.stringify(submission())
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.error || `Save failed: ${response.status}`);
  }
  const payload = await response.json();
  state.config = payload.config;
  state.revision = payload.revision;
  resetPrivateInputs(payload.stored);
  renderAll();
  setDirty(false);
  setStatus("Saved", "is-saved");
}

async function downloadDebugBundle() {
  setStatus("Building debug bundle...", "");
  const response = await fetch("/api/debug-bundle", {
    method: "POST",
    headers: { "Accept": "application/zip", "Content-Type": "application/json" },
    body: "{}"
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.error || `Debug bundle failed: ${response.status}`);
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "epaper-dashboard-debug.zip";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  setStatus("Debug bundle downloaded", "is-saved");
}

async function restartDashboard() {
  setStatus("Restarting service...", "");
  const response = await fetch("/api/restart", {
    method: "POST",
    headers: { "Accept": "application/json", "Content-Type": "application/json" },
    body: "{}"
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || `Restart failed: ${response.status}`);
  }
  setStatus("Dashboard restarted", "is-saved");
}

function moveSlotItem(slotId, index, direction) {
  const widgets = state.config.slots[slotId].widgets;
  const nextIndex = index + direction;
  if (nextIndex < 0 || nextIndex >= widgets.length) return;
  [widgets[index], widgets[nextIndex]] = [widgets[nextIndex], widgets[index]];
  syncActiveProfileMirror();
  renderSlots();
  renderPreview();
  setDirty();
}

function removeSlotItem(slotId, index) {
  state.config.slots[slotId].widgets.splice(index, 1);
  syncActiveProfileMirror();
  renderSlots();
  renderPreview();
  setDirty();
}

function addSlotItem(slotId) {
  const select = document.getElementById(`${slotId}-add`);
  if (!select || !select.value) return;
  state.config.slots[slotId].widgets.push(select.value);
  syncActiveProfileMirror();
  renderSlots();
  renderPreview();
  setDirty();
}

function handleSlotClick(event) {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const action = button.dataset.action;
  const slotId = button.dataset.slot;
  if (!slotId || !state.config.slots[slotId]) return;

  if (action === "up") moveSlotItem(slotId, Number(button.dataset.index), -1);
  if (action === "down") moveSlotItem(slotId, Number(button.dataset.index), 1);
  if (action === "remove") removeSlotItem(slotId, Number(button.dataset.index));
  if (action === "add") addSlotItem(slotId);
}

function handleSlotInput(event) {
  const target = event.target;
  const slotId = target.dataset.slot;
  if (!slotId || !state.config.slots[slotId]) return;

  if (target.dataset.action === "rotate") {
    state.config.slots[slotId].rotate = target.checked;
    syncActiveProfileMirror();
    renderPreview();
    setDirty();
  }
  if (target.dataset.action === "seconds") {
    state.config.slots[slotId].seconds = Number(target.value || 300);
    syncActiveProfileMirror();
    renderPreview();
    setDirty();
  }
}

function bindEvents() {
  els.settings.addEventListener("submit", (event) => {
    saveConfig(event).catch((error) => { setDirty(); setStatus(error.message, "is-error"); });
  });

  els.settings.addEventListener("input", (event) => {
    if (event.target.matches("[data-widget]")) {
      state.config.widgets[event.target.dataset.widget] = event.target.checked;
    } else if (event.target.matches("input, textarea")) {
      updateConfigFromFields();
    }
    setDirty();
    renderPreview();
  });

  els.slotEditors.addEventListener("click", handleSlotClick);
  els.slotEditors.addEventListener("input", handleSlotInput);

  els.screenPreview.addEventListener("click", (event) => {
    const slotButton = event.target.closest("button[data-slot]");
    if (!slotButton) return;
    const target = document.getElementById(`slot-editor-${slotButton.dataset.slot}`);
    target?.scrollIntoView({ behavior: "smooth", block: "center" });
    target?.querySelector("button, input, select")?.focus({ preventScroll: true });
  });

  els.resetButton.addEventListener("click", () => {
    const before = state.config.integrations;
    state.config = clone(state.defaults);
    // Resetting the layout must never send an existing key to a different host.
    for (const provider of ["homeassistant", "bambu"]) {
      if (state.stored?.includes(provider)) state.config.integrations[provider] = clone(before[provider]);
    }
    resetPrivateInputs(state.stored);
    loadActiveProfileSlots();
    renderAll();
    setDirty();
  });


  els.profileSelect.addEventListener("change", () => {
    updateConfigFromFields();
    syncActiveProfileMirror();
    state.config.active_profile = els.profileSelect.value;
    loadActiveProfileSlots();
    renderAll();
    setDirty();
  });

  els.duplicateProfileButton.addEventListener("click", () => {
    updateConfigFromFields();
    syncActiveProfileMirror();
    const current = activeProfile();
    const name = prompt("New profile name", `${current.label || state.config.active_profile} copy`);
    if (!name) return;
    const id = name.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || `profile-${Date.now()}`;
    state.config.profiles[id] = clone(current);
    state.config.profiles[id].label = name.trim();
    state.config.active_profile = id;
    loadActiveProfileSlots();
    renderAll();
    setDirty();
  });

  els.deleteProfileButton.addEventListener("click", () => {
    const ids = Object.keys(state.config.profiles || {});
    if (ids.length <= 1) return;
    const currentId = state.config.active_profile;
    if (!confirm(`Delete profile "${activeProfile().label || currentId}"?`)) return;
    delete state.config.profiles[currentId];
    state.config.active_profile = Object.keys(state.config.profiles)[0];
    loadActiveProfileSlots();
    renderAll();
    setDirty();
  });
  els.restartButton.addEventListener("click", () => {
    restartDashboard().catch((error) => setStatus(error.message, "is-error"));
  });

  els.debugBundleButton.addEventListener("click", () => {
    downloadDebugBundle().catch((error) => setStatus(error.message, "is-error"));
  });

  document.addEventListener("click", (event) => {
    const button = event.target.closest(".reveal-button");
    if (!button) return;
    const input = document.getElementById(button.dataset.target);
    if (!input) return;
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    button.setAttribute("aria-pressed", show ? "true" : "false");
    button.setAttribute("aria-label", `${show ? "Hide" : "Show"} ${input.id}`);
  });
}

function cacheElements() {
  for (const id of [
    "saveStatus", "configPath", "screenPreview", "restartButton", "debugBundleButton", "settings",
    "resetButton", "saveButton", "profileSelect", "duplicateProfileButton", "deleteProfileButton", "widgetToggles", "slotEditors",
    "locationLat", "locationLon", "bambuIp", "bambuSerial", "bambuAccessCode",
    "roborockEmail", "lastfmApiKey", "lastfmUsername", "openaiLabel",
    "openaiProjectIds", "openaiModelFilters", "calendarLabel", "calendarUrls", "calendarPath", "calendarMaxEvents",
    "haBaseUrl", "haToken", "haEntities", "githubLabel", "githubToken", "githubRepositories"
  ]) {
    els[id] = document.getElementById(id);
  }
}

cacheElements();
bindEvents();
loadConfig().catch((error) => setStatus(error.message, "is-error"));
"""


def json_response(handler, status, payload):
    body = json.dumps(payload).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Content-Length', str(len(body)))
    handler.send_header('Cache-Control', 'no-store')
    handler.end_headers()
    handler.wfile.write(body)


def text_response(handler, status, content_type, text):
    body = text.encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', content_type)
    handler.send_header('Content-Length', str(len(body)))
    handler.send_header('Cache-Control', 'no-store')
    handler.end_headers()
    handler.wfile.write(body)


def binary_response(handler, status, content_type, body, filename=None):
    handler.send_response(status)
    handler.send_header('Content-Type', content_type)
    handler.send_header('Content-Length', str(len(body)))
    handler.send_header('Cache-Control', 'no-store')
    if filename:
        handler.send_header('Content-Disposition', 'attachment; filename="%s"' % filename)
    handler.end_headers()
    handler.wfile.write(body)


def utc_now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def safe_repo_path(relative_path):
    path = os.path.realpath(os.path.join(BASE_DIR, relative_path))
    base = os.path.realpath(BASE_DIR)
    if path != base and not path.startswith(base + os.sep):
        raise ValueError('Path escapes repository')
    return path


def redact_text(text):
    """Show timing and severity only, including for logs from earlier releases.

    URLs, tracebacks and provider responses can contain arbitrary credentials.
    Pattern-matching a list of token names is insufficient.
    """
    event = re.compile(
        r'^\[?(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})'
        r'(?:[.,]\d{1,6})?[\]\[\s:-]{1,10}(DEBUG|INFO|WARNING|ERROR|CRITICAL)\b'
    )
    rows = []
    for line in text.splitlines():
        match = event.match(line)
        if match:
            rows.append(f'{match[1]} {match[2]}')
    rows.append('Message details are private. Read the original log on the Pi.')
    return '\n'.join(rows)


def file_status(relative_path):
    path = safe_repo_path(relative_path)
    if not os.path.exists(path):
        return {'exists': False}
    stat = os.stat(path)
    return {
        'exists': True,
        'size': stat.st_size,
        'modified_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(stat.st_mtime)),
    }


def tail_file(relative_path, lines=200, max_bytes=200000):
    path = safe_repo_path(relative_path)
    if not os.path.exists(path):
        return ''
    with open(path, 'rb') as log_file:
        log_file.seek(0, os.SEEK_END)
        size = log_file.tell()
        log_file.seek(max(0, size - max_bytes))
        data = log_file.read().decode('utf-8', errors='replace')
    return redact_text('\n'.join(data.splitlines()[-lines:]))


def service_status():
    status = {}
    for name, args in {
        'active': ['systemctl', 'is-active', 'epaper-dashboard'],
        'enabled': ['systemctl', 'is-enabled', 'epaper-dashboard'],
    }.items():
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=5)
            state = result.stdout.strip()
            status[name] = state if state in (
                'active', 'inactive', 'failed', 'activating', 'deactivating',
                'reloading', 'enabled', 'disabled', 'static', 'masked',
            ) else 'unknown'
        except (OSError, subprocess.TimeoutExpired):
            status[name] = 'unavailable'
    return status


def collect_diagnostics():
    config = dashboard_config.config_for_public_response(BASE_DIR, DEFAULTS)
    # Allowlist diagnostics. A URL, path, caption or log can carry personal data
    # even when none of the keys look like credentials.
    return {
        'generated_at': utc_now(),
        'python': sys.version.split()[0],
        'platform': platform.system(),
        'enabled_widgets': [key for key in dashboard_registry.WIDGET_REGISTRY
                            if config.get('widgets', {}).get(key)],
        'service': service_status(),
        'files': {name: file_status(relative_path) for name, relative_path in DEBUG_FILES.items()},
        'config_version': dashboard_config.CONFIG_VERSION,
        'profile_count': len(config.get('profiles', {})),
    }


def build_debug_bundle():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        bundle.writestr('diagnostics.json', json.dumps(collect_diagnostics(), indent=2))
    return buffer.getvalue()


def metadata(can_restart):
    return {
        'widgets': WIDGET_META,
        'slotWidgets': SLOT_WIDGET_META,
        'slots': SLOT_META,
        'registry': dashboard_registry.metadata(),
        'canRestart': can_restart
    }


class ConfigHandler(BaseHTTPRequestHandler):
    allow_restart = False

    def log_message(self, fmt, *args):
        # Even a request to a missing path may include a token in its URL.
        pass

    def send_error(self, code, message=None, explain=None):
        # BaseHTTPRequestHandler can echo parts of the request line in HTML.
        self.close_connection = True
        return json_response(self, code, {'error': 'Request not accepted.'})

    def end_headers(self):
        self.send_header('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; "
                         "base-uri 'none'; object-src 'none'; form-action 'none'")
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        super().end_headers()

    def allowed(self):
        # SSH port forwarding can use a different port on the workstation.
        hosts = self.headers.get_all('Host') or []
        if len(hosts) != 1:
            return False
        match = re.fullmatch(r'(localhost|127\.0\.0\.1|\[::1\])(?::([0-9]{1,5}))?', hosts[0], re.I)
        if not match or (match[2] and not 1 <= int(match[2]) <= 65535):
            return False
        if self.client_address[0] not in ('127.0.0.1', '::1'):
            return False
        site = self.headers.get('Sec-Fetch-Site')
        if site and site not in ('same-origin', 'none'):
            return False
        origins = self.headers.get_all('Origin') or []
        if self.command == 'POST' or origins:
            return origins == ['http://' + hosts[0]]
        return True

    def do_GET(self):
        if not self.allowed():
            return json_response(self, 403, {'error':'Open the local configurator through SSH.'})
        path = urllib.parse.urlparse(self.path).path
        if path in ('/', '/index.html'):
            return text_response(self, 200, 'text/html; charset=utf-8', HTML)
        if path == '/app.css':
            return text_response(self, 200, 'text/css; charset=utf-8', CSS)
        if path == '/app.js':
            return text_response(self, 200, 'application/javascript; charset=utf-8', JS)
        if path == '/api/config':
            try:
                result = _config_payload(_read_settings())
            except (OSError, TypeError, ValueError):
                return json_response(self, 500, {'error': 'Cannot read the settings. Check the file on the Pi.'})
            result.update(defaults=_public_settings(dashboard_config.default_config(DEFAULTS)),
                          meta=metadata(self.allow_restart))
            return json_response(self, 200, result)
        if path == '/api/diagnostics':
            return json_response(self, 200, collect_diagnostics())
        if path == '/api/logs':
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            source = query.get('source', ['dashboard'])[0]
            if source not in LOG_SOURCES:
                return json_response(self, 404, {'error': 'Unknown log source'})
            try:
                lines = max(10, min(1000, int(query.get('lines', ['200'])[0])))
            except ValueError:
                lines = 200
            return text_response(self, 200, 'text/plain; charset=utf-8', tail_file(LOG_SOURCES[source], lines=lines))
        return json_response(self, 404, {'error': 'Not found'})

    def do_POST(self):
        if not self.allowed():
            return json_response(self, 403, {'error':'Use the same local configurator tab.'})
        if 'Transfer-Encoding' in self.headers or self.headers.get_content_type() != 'application/json':
            return json_response(self, 415, {'error':'Submit JSON settings.'})
        try:
            incoming = self.read_json_body()
        except (ValueError, OSError):
            return json_response(self, 400, {'error': 'Check the request format and size.'})
        path = urllib.parse.urlparse(self.path).path
        if path == '/api/config':
            return self.save_config(incoming)
        if path == '/api/restart':
            return self.restart_dashboard()
        if path == '/api/debug-bundle':
            body = build_debug_bundle()
            return binary_response(self, 200, 'application/zip', body, 'epaper-dashboard-debug.zip')
        return json_response(self, 404, {'error': 'Not found'})

    def read_json_body(self):
        lengths = self.headers.get_all('Content-Length') or []
        if len(lengths) != 1 or not lengths[0].isdecimal():
            raise ValueError('Invalid request length')
        length = int(lengths[0])
        if not 0 < length <= 1024 * 128:
            raise ValueError('Invalid request size')
        data = json.loads(self.rfile.read(length).decode('utf-8'))
        if not isinstance(data, dict):
            raise ValueError('Expected settings')
        return data

    def save_config(self, incoming):
        try:
            with WRITE:
                old = _read_settings()
                if incoming.get('revision') != _revision(old):
                    return json_response(self, 409, {'error':'Settings changed. Reload and try again.'})
                new = _merge_private(incoming, old)
                saved = dashboard_config.save_config(BASE_DIR, new, DEFAULTS)
            return json_response(self, 200, _config_payload(saved))
        except InputError as exc:
            return json_response(self, 400, {'error': str(exc)})
        except (ValueError, OSError, TypeError):
            return json_response(self, 400, {'error':'Check the settings and file on the Pi.'})

    def restart_dashboard(self):
        if not self.allow_restart:
            return json_response(self, 403, {
                'error': 'Restart is disabled. Start config_server.py with --allow-restart.'
            })

        try:
            subprocess.run(
                ['sudo', 'systemctl', 'restart', 'epaper-dashboard'],
                check=True,
                timeout=20
            )
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            return json_response(self, 500, {'error': str(exc)})

        return json_response(self, 200, {'ok': True})


def parse_args():
    parser = argparse.ArgumentParser(description='Run the Waveshare dashboard configurator.')
    parser.add_argument('--host', default='127.0.0.1', choices=('127.0.0.1','localhost'),
                        help='Loopback only. Use SSH port forwarding from another computer.')
    parser.add_argument('--port', default=8080, type=int, help='TCP port to listen on.')
    parser.add_argument(
        '--allow-restart',
        action='store_true',
        help='Allow the web UI to restart the epaper-dashboard systemd service.'
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if os.path.isdir(os.path.join(BASE_DIR, '.rollback')) or os.path.isfile(os.path.join(BASE_DIR,'hub.json')):
        raise SystemExit('Open Paperboard and use Device & classic settings for a managed display.')
    ConfigHandler.allow_restart = args.allow_restart
    server = ThreadingHTTPServer(('127.0.0.1', args.port), ConfigHandler)
    print('Configurator listening on http://%s:%s' % (args.host, args.port))
    print('Editing %s' % dashboard_config.config_path(BASE_DIR))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopping configurator')
    finally:
        server.server_close()


if __name__ == '__main__':
    main()

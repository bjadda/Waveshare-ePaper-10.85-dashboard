"""Home Assistant browser sign-in for Paperboard.

Only the Pi exchanges codes and renews access. The existing write-only token
slot contains an opaque reference. The refresh token lives outside release
directories in the device's private keys folder. Access tokens stay in RAM.
See https://developers.home-assistant.io/docs/auth_api/
"""
import base64
import copy
import hashlib
import ipaddress
import json
import re
import secrets
import threading
import time
from urllib.parse import urlencode, urlsplit

import requests

from dashboard.access import AUTH, atomic


_PREFIX = "paperboard-ha-v1:"
_PENDING = {}
_TOKENS = {}
_LOCK = threading.Lock()
_REFRESH = threading.Lock()
_EXPIRED = "This sign-in expired. Return to Connections and try again."
_RECONNECT = "Reconnect Home Assistant in Connections."
_OFFLINE = "Could not reach Home Assistant. Check its address and certificate."
_ADDRESS = "Enter your Home Assistant address, for example http://homeassistant.local:8123."


class Reconnect(RuntimeError):
    """Refresh authorization has been lost or revoked."""


class _InputError(ValueError):
    """A sign-in message safe to show to the caller."""


def oauth(config):
    return config["integrations"]["homeassistant"]["token"].startswith(_PREFIX)


def _path(reference):
    if not re.fullmatch(_PREFIX + "[0-9a-f]{32}", reference):
        raise Reconnect(_RECONNECT)
    return AUTH / ("ha-" + reference[len(_PREFIX):] + ".json")


def _origin(value):
    """An explicit HA origin, or a bare hostname with sensible local defaults."""
    if not isinstance(value, str):
        raise _InputError(_ADDRESS)
    raw = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9.:\[\]/-]{1,320}", raw):
        raise _InputError(_ADDRESS)
    implicit = "://" not in raw
    try:
        parts = urlsplit("//" + raw if implicit else raw)
        name = parts.hostname
        port = parts.port
    except ValueError:
        raise _InputError(_ADDRESS) from None
    if (not name or port == 0 or parts.path not in ("", "/")
            or not re.fullmatch(r"(?:[a-z0-9.-]+|\[[0-9a-f:.]+\])(?::[0-9]{1,5})?", parts.netloc)):
        raise _InputError(_ADDRESS)
    try:
        ip = ipaddress.ip_address(name)
    except ValueError:
        labels = name.split(".")
        if (re.fullmatch(r"(?:[0-9]+|0x[0-9a-f]+)", labels[-1])
                or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                       for label in labels)):
            raise _InputError(_ADDRESS) from None
        local = "." not in name or name.endswith((".local", ".lan", ".home.arpa", ".internal"))
    else:
        if ip.is_unspecified or ip.is_multicast or ip.is_link_local:
            raise _InputError(_ADDRESS)
        local = ip.is_private
        name = f"[{ip}]" if ip.version == 6 else str(ip)
    scheme = parts.scheme or ("http" if local else "https")
    if scheme not in ("http", "https") or (scheme == "http" and not local):
        raise _InputError("Use HTTPS for a remote Home Assistant server.")
    if implicit and local and port is None:
        port = 8123
    return f"{scheme}://{name}" + (f":{port}" if port else "")


def _begin(address, client, session, revision):
    base = _origin(address)
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    now = time.monotonic()
    with _LOCK:
        for key in list(_PENDING):
            if _PENDING[key]["until"] <= now:
                _PENDING.pop(key)
        if len(_PENDING) >= 16:
            _PENDING.pop(next(iter(_PENDING)))
        _PENDING[state] = dict(base=base, verifier=verifier, client=client, session=session,
                               revision=revision, until=now + 600)
    return base + "/auth/authorize?" + urlencode(dict(
        client_id=client, redirect_uri=client + "ha-callback", state=state,
        code_challenge=challenge, code_challenge_method="S256", response_type="code"))


def _consume(state, client, session):
    if not isinstance(state, str) or len(state) != 43:
        raise _InputError(_EXPIRED)
    with _LOCK:
        pending = _PENDING.get(state)
        if (not pending or client != pending["client"] or session != pending["session"]
                or pending["until"] <= time.monotonic()):
            raise _InputError(_EXPIRED)
        return _PENDING.pop(state)


def _post(base, path, data):
    with requests.Session() as http:
        http.trust_env = False
        return http.post(base + path, data=data, allow_redirects=False, timeout=(4, 8))


def _exchange(base, client_id, **fields):
    try:
        reply = _post(base, "/auth/token", dict(client_id=client_id, **fields))
        if reply.status_code not in (200, 400, 401, 403):
            raise RuntimeError(_OFFLINE)
        data = reply.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError(_OFFLINE) from None
    if not isinstance(data, dict):
        raise RuntimeError(_OFFLINE)
    if reply.status_code != 200:
        if data.get("error") in ("invalid_grant", "access_denied"):
            raise Reconnect(_RECONNECT)
        raise RuntimeError(_OFFLINE)
    token, ttl = data.get("access_token"), data.get("expires_in")
    if (not isinstance(token, str) or not re.fullmatch(r"[!-~]{1,16384}", token)
            or type(ttl) not in (int, float) or not 0 < ttl <= 86400):
        raise RuntimeError(_OFFLINE)
    return token, time.monotonic() + ttl - min(60, ttl / 5), data.get("refresh_token")


def _remember(pending, code):
    if not isinstance(code, str) or not 1 <= len(code) <= 4096:
        raise _InputError("Home Assistant sign-in was cancelled.")
    base, client = pending["base"], pending["client"]
    token, until, refresh = _exchange(base, client, grant_type="authorization_code",
                                      code=code, code_verifier=pending["verifier"])
    if not isinstance(refresh, str) or not 0 < len(refresh) <= 16384:
        raise RuntimeError(_OFFLINE)
    ref = _PREFIX + secrets.token_hex(16)
    AUTH.mkdir(mode=0o700, parents=True, exist_ok=True)
    atomic(_path(ref), json.dumps(dict(base=base, client=client, refresh=refresh)))
    with _REFRESH:
        _TOKENS[ref] = token, until
    return ref


def _forget(reference):
    """Remove local access first. Report if the server could not confirm logout."""
    try:
        with _REFRESH:
            _TOKENS.pop(reference, None)
            path = _path(reference)
            if not path.exists():
                return True
            stored = json.loads(path.read_text())
            path.unlink()
        data = {"token": stored["refresh"]}
        reply = _post(stored["base"], "/auth/revoke", data)
        if reply.status_code in (404, 405):  # Older Home Assistant releases
            reply = _post(stored["base"], "/auth/token", dict(data, action="revoke"))
        return reply.status_code == 200
    except (KeyError, TypeError, ValueError, OSError, Reconnect, requests.RequestException):
        return False


def retire(old, new):
    """Call after saving a changed connection, including when clearing credentials."""
    prev = old["integrations"]["homeassistant"]["token"]
    if oauth(old) and prev != new["integrations"]["homeassistant"]["token"]:
        return _forget(prev)
    return True


class Home:
    """Read-only client used by the display, discovery and live previews."""

    def __init__(self, settings):
        self.url = settings["base_url"]
        self.reference = settings["token"]
        self.http = requests.Session()
        self.http.trust_env = False

    def _access(self, refused=None):
        ref = self.reference
        with _REFRESH:
            path = _path(ref)
            try:
                cred = json.loads(path.read_text())
                if cred["base"] != self.url:
                    raise Reconnect(_RECONNECT)
                client, refresh = cred["client"], cred["refresh"]
            except (KeyError, TypeError, OSError, ValueError):
                _TOKENS.pop(ref, None)
                raise Reconnect(_RECONNECT) from None
            # Multiple collectors in one process share a token. The web and
            # display processes each renew independently from the private key.
            token, until = _TOKENS.get(ref, (None, 0))
            if token != refused and until > time.monotonic():
                return token
            try:
                token, until, _ = _exchange(self.url, client, grant_type="refresh_token",
                                             refresh_token=refresh)
            except Reconnect:
                _TOKENS.pop(ref, None)
                path.unlink(missing_ok=True)
                raise
            _TOKENS[ref] = token, until
            return token

    def get(self, path):
        if not path.startswith("/api/"):
            raise ValueError("Invalid Home Assistant path.")
        token = None
        for _ in range(2):
            token = self._access(token)
            try:
                reply = self.http.get(self.url + path, timeout=(4, 10), allow_redirects=False,
                                      headers={"Authorization": "Bearer " + token})
                if reply.status_code == 200:
                    return reply.json()
                if reply.status_code == 404:
                    return None
                if reply.status_code != 401:
                    raise RuntimeError(_OFFLINE)
            except (requests.RequestException, ValueError):
                raise RuntimeError(_OFFLINE) from None
        raise Reconnect(_RECONNECT)


def handle(handler, route, data, access, write, config, revision, save, restart):
    """Dispatch after Studio's existing host, Origin and sign-in checks."""
    if route not in ("/api/hub/ha/start", "/api/hub/ha/finish"):
        return False
    client = ("http://" if handler.server.local else "https://") + handler.headers["Host"].lower() + "/"
    session = "loopback" if handler.server.local else access.key(handler.headers.get("Cookie", ""))
    conflict = "Settings changed in another tab. Reopen Connections and try again."
    try:
        if route.endswith("/start"):
            with write:
                version = revision(config())
                if data.get("revision") != version:
                    handler.response(409, dict(error=conflict))
                    return True
                url = _begin(data.get("base_url"), client, session, version)
            handler.response(200, dict(url=url))
            return True
        pending = _consume(data.get("state"), client, session)
        ref = _remember(pending, data.get("code"))
        committed = False
        try:
            with write:
                old = config()
                if pending["revision"] != revision(old):
                    handler.response(409, dict(error=conflict))
                    return True
                new = copy.deepcopy(old)
                new["house"]["paired"] = False
                new["integrations"]["homeassistant"].update(base_url=pending["base"], token=ref)
                save(new)
                committed = True
        finally:
            if not committed:
                _forget(ref)
        retired = retire(old, new)
        restart()
        handler.response(200, dict(ok=True, retired=retired))
    except _InputError as error:
        handler.response(400, dict(error=str(error)))
    except Reconnect:
        handler.response(422, dict(error="Home Assistant declined sign-in. Please try again."))
    except (OSError, RuntimeError, ValueError):
        handler.response(422, dict(error=_OFFLINE))
    return True


# The redirect from HA has no SameSite=Strict cookie. Serve only a static
# landing page and script. Its same-origin POST requires the signed-in session
# that created the state, without weakening the cookie for any other route.
_LANDING = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Home Assistant · Paperboard</title>
<style>
body{background:#eef3f0;color:#1a3834;font:18px/1.5 system-ui;margin:0;padding:8vw}
main{margin:8vh auto;background:white;border-radius:18px;padding:2rem;max-width:28rem}
small{color:#28776a;font-weight:700;letter-spacing:.15em}h1{font-size:1.4em}
a{display:inline-block;background:#145747;color:white;padding:.65rem 1rem;border-radius:9px;text-decoration:none}
a[hidden]{display:none}
</style>
<main><small>PAPERBOARD</small><h1>Home Assistant</h1>
<p id="status" role="status">Finishing sign-in on your display…</p>
<a hidden href="/editor#connections">Return to Connections</a></main>
<script src="/ha-callback.js"></script></html>"""

_SCRIPT = """'use strict';
(async () => {
  const params = new URLSearchParams(location.search);
  history.replaceState(null, '', location.pathname);
  const back = document.querySelector('a');
  try {
    const response = await fetch('/api/hub/ha/finish', {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({code:params.get('code'),state:params.get('state')})
    });
    const result = await response.json();
    if (response.ok && result.ok && result.retired) return location.replace(back.href);
    document.getElementById('status').textContent = result.ok
      ? 'Connected. Remove the previous Paperboard session in Home Assistant under Profile → Security.'
      : result.error || 'Sign-in did not finish. Please try again.';
  } catch {
    document.getElementById('status').textContent = 'Lost contact with your display. Check Connections.';
  }
  back.hidden = false;
})();"""


def serve_callback(handler, route):
    if route == "/ha-callback":
        handler.response(200, _LANDING, "text/html; charset=utf-8")
    elif route == "/ha-callback.js":
        handler.response(200, _SCRIPT, "text/javascript; charset=utf-8")
    else:
        return False
    return True

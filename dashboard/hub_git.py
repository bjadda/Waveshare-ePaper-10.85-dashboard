"""Optional GitHub App device flow. No app key, client secret or cloud broker.

The release operator supplies the public App client ID in keys/github-client-id
and enables device flow in GitHub. The server's device_code, access and refresh
tokens must never leave the Pi. The user_code is intended for the browser.
"""
from contextlib import contextmanager
import copy
import json
import math
import re
import secrets
import threading
import time

import requests

from dashboard.access import AUTH, atomic

try:
    import fcntl
except ImportError:  # Windows development, single process
    fcntl = None


_PREFIX = "paperboard-gh-v1:"
_VERIFY = "https://github.com/login/device"
_GRANT = "urn:ietf:params:oauth:grant-type:device_code"
_PENDING = {}
_POLLS = threading.Lock()
_FILES = threading.Lock()
_EXPIRED = "GitHub sign-in expired. Request a new code."
_RECONNECT = "Reconnect GitHub in Connections."
_OFFLINE = "Could not reach GitHub. Check connectivity or try again later."
_DISABLED = "GitHub App sign-in is unavailable. Use a public repository or a fine-grained token."
_CONFLICT = "Settings changed. Reopen Connections and try again."


class Reconnect(RuntimeError):
    """The user or the operator must restore authorization."""


def _client_id():
    try:
        value = (AUTH / "github-client-id").read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""
    return value if re.fullmatch(r"Iv[a-zA-Z0-9.]{10,62}", value) else ""


def enabled():
    return bool(_client_id())


def oauth(config):
    return config["integrations"]["github"]["token"].startswith(_PREFIX)


def _path(ref):
    if not re.fullmatch(_PREFIX + "[a-f0-9]{32}", ref):
        raise Reconnect(_RECONNECT)
    return AUTH / ("gh-" + ref[len(_PREFIX):] + ".json")


@contextmanager
def _locked():
    # GitHub rotates a refresh token on use. Both the web service and the
    # display collector must see the new token before attempting a renewal.
    with _FILES, (AUTH / ".github.lock").open("a") as lock:
        if fcntl is not None:
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _request(path, *, token=None, **form):
    try:
        with requests.Session() as http:
            http.trust_env = False
            http.headers.update({"User-Agent": "Paperboard", "Accept": "application/json"})
            if token is None:
                reply = http.post("https://github.com/login/" + path, data=form,
                                  timeout=(4, 8), allow_redirects=False)
            else:
                reply = http.get("https://api.github.com/" + path, params={"per_page": 100},
                                 headers={"Authorization": "Bearer " + token},
                                 timeout=(4, 8), allow_redirects=False)
                if reply.status_code == 401:
                    raise Reconnect(_RECONNECT)
            if reply.status_code != 200 and (token is not None or reply.status_code != 400):
                raise RuntimeError(_OFFLINE)
            data = reply.json()
            if not isinstance(data, dict) or (reply.status_code != 200 and "error" not in data):
                raise RuntimeError(_OFFLINE)
            return data
    except (requests.RequestException, ValueError):
        raise RuntimeError(_OFFLINE) from None


def _token(data, client):
    """GitHub App user tokens can be either expiring (default) or perpetual."""
    key = data.get("access_token")
    if not isinstance(key, str) or not re.fullmatch(r"ghu_[!-~]{1,4096}", key):
        raise Reconnect(_RECONNECT)
    record = dict(client=client, key=key)
    if "expires_in" in data or "refresh_token" in data:
        ttl, refresh = data.get("expires_in"), data.get("refresh_token")
        if (type(ttl) is not int or not 0 < ttl <= 86400
                or not isinstance(refresh, str) or not re.fullmatch(r"ghr_[!-~]{1,4096}", refresh)):
            raise Reconnect(_RECONNECT)
        record.update(expires=time.time() + ttl, refresh=refresh)
    return record


def resolve(config):
    """For trusted pollers only. Never persist or serialize the returned copy."""
    if not oauth(config):
        return config
    filename = _path(config["integrations"]["github"]["token"])
    try:
        with _locked():
            record = json.loads(filename.read_text())
            client = _client_id()
            if not client or record["client"] != client:
                raise Reconnect(_RECONNECT)
            if "expires" in record and record["expires"] <= time.time() + 60:
                data = _request("oauth/access_token", client_id=client,
                                grant_type="refresh_token", refresh_token=record["refresh"])
                if data.get("error") in ("bad_refresh_token", "expired_token", "invalid_grant"):
                    filename.unlink(missing_ok=True)
                    raise Reconnect(_RECONNECT)
                if data.get("error"):
                    raise RuntimeError(_OFFLINE)
                record = _token(data, client)
                atomic(filename, json.dumps(record))
            updated = copy.deepcopy(config)
            updated["integrations"]["github"]["token"] = record["key"]
            return updated
    except (OSError, KeyError, TypeError, ValueError):
        raise Reconnect(_RECONNECT) from None


def retire(old, new):
    """Forget local credentials. Revoking the app itself is done in GitHub."""
    prev = old["integrations"]["github"]["token"]
    if oauth(old) and prev != new["integrations"]["github"]["token"]:
        with _locked():
            _path(prev).unlink(missing_ok=True)


def _repos(config):
    if not oauth(config):
        raise Reconnect(_RECONNECT)
    key = resolve(config)["integrations"]["github"]["token"]
    listing = _request("user/installations", token=key)
    rows = listing["installations"][:5]
    more = listing["total_count"] > len(rows)
    repos = set()
    for row in rows:
        if type(row["id"]) is not int or row["id"] <= 0:
            continue
        page = _request(f"user/installations/{row['id']}/repositories", token=key)
        items = page["repositories"][:100]
        more = more or page["total_count"] > len(items)
        for item in items:
            name = item.get("full_name")
            if isinstance(name, str) and re.fullmatch(r"[\w-]{1,39}/[\w.-]{1,100}", name, re.ASCII):
                repos.add(name)
    return dict(repositories=sorted(repos, key=str.casefold), more=more)


def _start(client, session, version):
    data = _request("device/code", client_id=client)
    code, device = data.get("user_code"), data.get("device_code")
    interval, lifetime = data.get("interval", 5), data.get("expires_in")
    if data.get("error") in ("device_flow_disabled", "incorrect_client_credentials"):
        raise Reconnect(_DISABLED)
    if (data.get("verification_uri") != _VERIFY
            or not isinstance(code, str) or not re.fullmatch("[A-Z0-9-]{6,18}", code)
            or not isinstance(device, str) or not 1 <= len(device) <= 1024
            or type(interval) is not int or not 1 <= interval <= 120
            or type(lifetime) is not int or not 1 <= lifetime <= 1800):
        raise RuntimeError(_OFFLINE)
    flow, now = secrets.token_urlsafe(32), time.monotonic()
    with _POLLS:
        for ident, item in list(_PENDING.items()):
            if item["expires"] <= now or item["session"] == session:
                _PENDING.pop(ident)
        if len(_PENDING) >= 16:
            _PENDING.pop(next(iter(_PENDING)))
        _PENDING[flow] = dict(client=client, session=session, version=version, device=device,
                              interval=interval, expires=now+lifetime, ready=now+interval, busy=False)
    return dict(flow=flow, user_code=code, verification_uri=_VERIFY, expires_in=lifetime, interval=interval)


def _poll(flow, client, session, write, config, revision, save, restart):
    now = time.monotonic()
    with _POLLS:
        state = _PENDING.get(flow) if isinstance(flow, str) else None
        if (not state or state["client"] != client or state["session"] != session
                or now >= state["expires"]):
            raise Reconnect(_EXPIRED)
        if state["busy"] or now < state["ready"]:
            return dict(pending=True, interval=max(1, math.ceil(state["ready"] - now)))
        state["busy"] = True
    try:
        result = _request("oauth/access_token", client_id=client, device_code=state["device"],
                          grant_type=_GRANT)
    finally:
        with _POLLS:
            state["busy"] = False
            state["ready"] = time.monotonic() + state["interval"]
    with _POLLS:
        if _PENDING.get(flow) is not state or time.monotonic() >= state["expires"]:
            raise Reconnect(_EXPIRED)
        error = result.get("error")
        if error in ("authorization_pending", "slow_down"):
            if error == "slow_down":
                state["interval"] = max(state["interval"] + 5, int(result.get("interval", 0)))
                state["ready"] = time.monotonic() + state["interval"]
            return dict(pending=True, interval=state["interval"])
        _PENDING.pop(flow)
    if error == "access_denied":
        raise Reconnect("GitHub sign-in was cancelled.")
    if error:
        raise Reconnect(_EXPIRED)
    record = _token(result, client)
    with write:
        old = config()
        if revision(old) != state["version"] or client != _client_id():
            return dict(error=_CONFLICT)
        ref = _PREFIX + secrets.token_hex(16)
        updated = copy.deepcopy(old)
        updated["integrations"]["github"]["token"] = ref
        atomic(_path(ref), json.dumps(record))
        try:
            save(updated)
        except Exception:
            _path(ref).unlink(missing_ok=True)
            raise
    retire(old, updated)
    restart()
    return dict(ok=True, pending=False, revision=revision(updated))


def handle(handler, route, data, access, write, config, revision, save, restart):
    if route not in ("/api/hub/github/start", "/api/hub/github/poll", "/api/hub/github/repos"):
        return False
    client = _client_id()
    if not client:
        handler.response(422, dict(error=_DISABLED))
        return True
    session = (handler.headers["Host"].lower(), "loopback" if handler.server.local
               else access.key(handler.headers.get("Cookie", "")))
    try:
        if route.endswith("/poll"):
            result = _poll(data.get("flow"), client, session, write, config, revision, save, restart)
        else:
            with write:
                current = config()
                version = revision(current)
            if data.get("revision") != version:
                result = dict(error=_CONFLICT)
            elif route.endswith("/start"):
                result = _start(client, session, version)
            else:
                result = _repos(current)
        handler.response(409 if "error" in result else 200, result)
    except Reconnect as exc:
        handler.response(422, dict(error=str(exc)))
    except (RuntimeError, OSError, KeyError, TypeError, ValueError, AttributeError):
        handler.response(422, dict(error=_OFFLINE))
    return True

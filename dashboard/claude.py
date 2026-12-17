#!/usr/bin/env python3
# -*- coding:utf-8 -*-

import json
import sys
import os
import hashlib
import base64
import secrets
import time
import logging
import warnings
from pathlib import Path
from datetime import datetime, timezone
import requests
from getpass import GetPassWarning, getpass
from urllib.parse import parse_qs, urlencode, urlsplit

if __package__:
    from .private_store import private_file
else:
    from private_store import private_file

# --- Configuration ---
SCRIPT_DIR = Path(__file__).resolve().parent.parent
CREDENTIALS_FILE = SCRIPT_DIR / "claude_creds.json"
USAGE_FILE = SCRIPT_DIR / "usage.json"
LOG_FILE = SCRIPT_DIR / "claude_monitor.log"

CLIENT_ID = "9d1c250a-e61b-44d9-88ed-5944d1962f5e" # Public
AUTHORIZE_URL = "https://claude.ai/oauth/authorize"
TOKEN_URL = "https://platform.claude.com/v1/oauth/token"
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
REDIRECT_URI = "http://localhost:18924/callback"
SCOPES = "user:inference user:profile"
REFRESH_BUFFER_SEC = 600
USER_AGENT = "claude-code/2.0.32"

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout),
        ],
    )
log = logging.getLogger(__name__)


def generate_pkce():
    verifier = secrets.token_urlsafe(64)[:128]
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def generate_state():
    return secrets.token_urlsafe(32)


def load_credentials() -> dict | None:
    if CREDENTIALS_FILE.exists():
        try:
            return json.loads(CREDENTIALS_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None


def save_credentials(creds: dict):
    with private_file(CREDENTIALS_FILE) as stream:
        json.dump(creds, stream, indent=2)


def token_is_expired(creds: dict) -> bool:
    expires_at = creds.get("expiresAt", 0)
    now_ms = int(time.time() * 1000)
    return now_ms >= (expires_at - REFRESH_BUFFER_SEC * 1000)


def _callback_code(callback_url: str, state: str) -> str | None:
    """Only accept an unambiguous response for this local PKCE request."""
    if len(callback_url) > 8192 or not callback_url.startswith(REDIRECT_URI + "?"):
        return None
    try:
        parsed = urlsplit(callback_url)
        params = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=32)
    except ValueError:
        return None
    codes, states = params.get("code", []), params.get("state", [])
    if (parsed.fragment or "error" in params or len(codes) != 1 or not codes[0].strip()
            or len(states) != 1 or not states[0].isascii() or not secrets.compare_digest(states[0], state)):
        return None
    return codes[0]


def _exchange(payload: dict, previous: dict | None = None) -> dict | None:
    try:
        resp = requests.post(TOKEN_URL, json=payload, timeout=15, allow_redirects=False)
        if resp.status_code != 200:
            log.error("Claude token exchange failed: %s", resp.status_code)
            return None
        data = resp.json()
        access = data.get("access_token") if isinstance(data, dict) else None
        if not isinstance(access, str) or not access.strip():
            log.error("Claude returned an invalid token response.")
            return None
        creds = dict(previous or {})
        creds["accessToken"] = access
        creds["expiresAt"] = int(time.time() * 1000) + int(data.get("expires_in", 28800)) * 1000
        if previous is None:
            creds["scopes"] = (data.get("scope") or SCOPES).split()
        if data.get("refresh_token") or previous is None:
            creds["refreshToken"] = data.get("refresh_token")
        save_credentials(creds)
        return creds
    except (requests.RequestException, OSError, ValueError, TypeError, AttributeError):
        log.error("Unable to retrieve or store Claude credentials.")
        return None


def interactive_auth() -> bool:
    """Interactive authorization flow for the main script setup."""
    if load_credentials():
        return True
    if not (sys.stdin and sys.stdin.isatty() and sys.stderr and sys.stderr.isatty()):
        return False

    verifier, challenge = generate_pkce()
    state = generate_state()

    params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    auth_url = AUTHORIZE_URL + "?" + urlencode(params)
    # Keep the one-time URL off stdout and never fall back to echoing a callback.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            callback_url = getpass(
                f"Open this URL in your browser and sign in to Claude.\n\n{auth_url}\n\n"
                "Copy the entire localhost callback URL, even if the page fails to load.\n"
                "Paste it here (hidden) or press Enter to cancel: "
            ).strip()
    except (GetPassWarning, EOFError, OSError):
        return False

    if not callback_url:
        print("Authorization cancelled. Claude widget is disabled.\n")
        return False

    code = _callback_code(callback_url, state)
    if not code:
        print("Invalid or expired Claude callback. Start sign-in again.")
        return False

    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "code_verifier": verifier,
        "state": state,
    }

    if not _exchange(payload):
        return False
    print("Claude Authorization Successful!\n")
    return True


def refresh_access_token(creds: dict) -> dict | None:
    refresh_token = creds.get("refreshToken") or creds.get("refresh_token")
    if not refresh_token:
        log.error("No refresh token found in credentials.")
        return None

    payload = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": CLIENT_ID,
    }
    return _exchange(payload, previous=creds)


def fetch_usage(access_token: str) -> dict | None:
    if not access_token:
        return None

    headers = {
        "Authorization": f"Bearer {access_token}",
        "anthropic-beta": "oauth-2025-04-20",
        "User-Agent": USER_AGENT,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    try:
        resp = requests.get(USAGE_URL, headers=headers, timeout=15, allow_redirects=False)
        if resp.status_code in [401, 429]:
            log.warning(f"Usage request returned {resp.status_code}")
            return None
        if resp.status_code != 200:
            log.error(f"Usage request failed: {resp.status_code}")
            return None
        return resp.json()
    except requests.RequestException as e:
        log.error(f"Network error fetching usage: {type(e).__name__}")
        return None


def save_usage(raw: dict):
    five = raw.get("five_hour")
    seven = raw.get("seven_day")
    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "five_hour": {
            "utilization": five.get("utilization", 0) if five else 0,
            "resets_at": five.get("resets_at") if five else None,
        },
        "seven_day": {
            "utilization": seven.get("utilization", 0) if seven else 0,
            "resets_at": seven.get("resets_at") if seven else None,
        },
    }
    USAGE_FILE.write_text(json.dumps(output, indent=2))


def main():
    creds = load_credentials()
    if not creds:
        log.error("No credentials. Run main script to authenticate first.")
        sys.exit(1)

    if token_is_expired(creds):
        creds = refresh_access_token(creds)
        if not creds:
            USAGE_FILE.write_text(json.dumps({"error": "token_refresh_failed"}, indent=2))
            sys.exit(1)

    raw = fetch_usage(creds.get("accessToken"))
    if raw is None:
        creds = refresh_access_token(creds)
        if creds:
            raw = fetch_usage(creds.get("accessToken"))

    if raw:
        save_usage(raw)
    else:
        USAGE_FILE.write_text(json.dumps({"error": "fetch_failed"}, indent=2))


if __name__ == "__main__":
    main()

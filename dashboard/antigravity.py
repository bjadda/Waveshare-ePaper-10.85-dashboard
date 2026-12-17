import os
import sys
import json
import time
import base64
import hashlib
import secrets
import warnings
from urllib.parse import parse_qs, urlencode, urlsplit
import requests
from getpass import GetPassWarning, getpass

if __package__:
    from .private_store import private_file
else:
    from private_store import private_file
import logging
import datetime
from pathlib import Path

# Setup logging (file and console)
SCRIPT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = SCRIPT_DIR / "limits.log"
TOKEN_FILE = SCRIPT_DIR / "antigravity_creds.json"
LIMITS_FILE = SCRIPT_DIR / "limits.json"
REDIRECT_URI = "http://127.0.0.1:8080/callback"

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(LOG_FILE),
            logging.StreamHandler(sys.stdout)
        ]
    )

# Optional OAuth credentials live only in the device environment.
OAUTH_CONFIG = {
    'authUrl': 'https://accounts.google.com/o/oauth2/v2/auth',
    'tokenUrl': 'https://oauth2.googleapis.com/token',
    'scopes': [
        'https://www.googleapis.com/auth/cloud-platform',
        'https://www.googleapis.com/auth/userinfo.email'
    ]
}

CLOUDCODE_CONFIG = {
    'baseUrl': 'https://cloudcode-pa.googleapis.com',
    'userAgent': 'antigravity',
    'metadata': {
        'ideType': 'ANTIGRAVITY',
        'platform': 'PLATFORM_UNSPECIFIED',
        'pluginType': 'GEMINI'
    }
}


def client_credentials():
    client_id = os.environ.get("PAPERBOARD_ANTIGRAVITY_CLIENT_ID", "").strip()
    secret = os.environ.get("PAPERBOARD_ANTIGRAVITY_CLIENT_SECRET", "").strip()
    if not client_id or not secret:
        return None
    return {"client_id": client_id, "client_secret": secret}


def generate_state():
    return secrets.token_urlsafe(32)


def _callback_code(callback_url, state):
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


def save_tokens(token_data):
    tokens = {
        'access_token': token_data.get('access_token'),
        'refresh_token': token_data.get('refresh_token'),
        'expires_at': time.time() + token_data.get('expires_in', 3600),
    }
    if not tokens['refresh_token']:
        old_tokens = load_tokens()
        if old_tokens and 'refresh_token' in old_tokens:
            tokens['refresh_token'] = old_tokens['refresh_token']
            
    with private_file(TOKEN_FILE) as stream:
        json.dump(tokens, stream, indent=2)

def load_tokens():
    if not TOKEN_FILE.exists():
        return None
    try:
        return json.loads(TOKEN_FILE.read_text())
    except Exception:
        return None

def _exchange(data):
    try:
        resp = requests.post(OAUTH_CONFIG['tokenUrl'], data=data, timeout=60, allow_redirects=False)
        if resp.status_code != 200:
            logging.error("Token exchange failed: %s", resp.status_code)
            return None
        result = resp.json()
        access = result.get('access_token') if isinstance(result, dict) else None
        if not isinstance(access, str) or not access.strip():
            logging.error("Antigravity returned an invalid token response.")
            return None
        save_tokens(result)
        return access
    except (requests.RequestException, OSError, ValueError, TypeError):
        logging.error("Unable to retrieve or store Antigravity credentials.")
        return None


def refresh_access_token(refresh_token):
    client = client_credentials()
    if not client or not refresh_token:
        return None
    logging.info("Refreshing access token...")
    return _exchange({
        'refresh_token': refresh_token,
        **client,
        'grant_type': 'refresh_token'
    })

def get_valid_access_token():
    if not client_credentials():
        return None
    tokens = load_tokens()
    if not tokens:
        return None
        
    if time.time() >= tokens.get('expires_at', 0) - 60:
        return refresh_access_token(tokens.get('refresh_token'))
            
    return tokens['access_token']

def interactive_auth() -> bool:
    client = client_credentials()
    if not client:
        print("Antigravity requires your own OAuth client. See docs/legacy-privacy.md.")
        return False
    if load_tokens():
        return True

    if not (sys.stdin and sys.stdin.isatty() and sys.stderr and sys.stderr.isatty()):
        return False
    state = generate_state()
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode('ascii')).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b'=').decode('ascii')
    
    params = {
        'client_id': client['client_id'],
        'redirect_uri': REDIRECT_URI,
        'response_type': 'code',
        'scope': ' '.join(OAUTH_CONFIG['scopes']),
        'access_type': 'offline',
        'prompt': 'consent',
        'state': state,
        'code_challenge': challenge,
        'code_challenge_method': 'S256'
    }

    # Only show the one-time authorization URL at the interactive terminal.
    auth_url = f"{OAUTH_CONFIG['authUrl']}?{urlencode(params)}"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            pasted_url = getpass(
                f"Open this URL in your browser and sign in to Google.\n\n{auth_url}\n\n"
                "Copy the entire localhost callback URL, even if the page fails to load.\n"
                "Paste it here (hidden) or press Enter to cancel: "
            ).strip()
    except (GetPassWarning, EOFError, OSError):
        return False
    if not pasted_url:
        print("Authorization cancelled. Antigravity widget is disabled.\n")
        return False
        
    code = _callback_code(pasted_url, state)
    if not code:
        print("Invalid or expired Antigravity callback. Start sign-in again.")
        return False
    if not _exchange({
        'code': code,
        'code_verifier': verifier,
        **client,
        'redirect_uri': REDIRECT_URI,
        'grant_type': 'authorization_code'
    }):
        return False
    print("Antigravity Authorization Successful!\n")
    return True

def make_api_request(endpoint, body=None):
    if not endpoint.startswith('/') or endpoint.startswith('//'):
        return None
    access_token = get_valid_access_token()
    if not access_token:
        return None
        
    url = f"{CLOUDCODE_CONFIG['baseUrl']}{endpoint}"
    headers = {
        'Authorization': f"Bearer {access_token}",
        'Content-Type': 'application/json',
        'User-Agent': CLOUDCODE_CONFIG['userAgent']
    }
    
    resp = requests.post(url, headers=headers, json=body or {}, timeout=15, allow_redirects=False)
    if resp.status_code != 200:
        logging.error(f"API request failed: {resp.status_code}")
        return None
        
    return resp.json()

def fetch_and_save_quota():
    try:
        assist_data = make_api_request('/v1internal:loadCodeAssist', { 'metadata': CLOUDCODE_CONFIG['metadata'] })
        if not assist_data:
            logging.error("Failed to fetch Code Assist data")
            return
            
        project_field = assist_data.get('cloudaicompanionProject')
        project_id = None
        if isinstance(project_field, str):
            project_id = project_field
        elif isinstance(project_field, dict):
            project_id = project_field.get('id')
            
        plan_info = assist_data.get('planInfo', {})
        monthly_credits = plan_info.get('monthlyPromptCredits', 0)
        available_credits = assist_data.get('availablePromptCredits', 0)
        used_credits = monthly_credits - available_credits if monthly_credits is not None and available_credits is not None else 0
        
        body = {}
        if project_id:
            body['project'] = project_id
            
        models_data = make_api_request('/v1internal:fetchAvailableModels', body)
        if not models_data:
            logging.error("Failed to fetch available models data")
            return
            
        models = models_data.get('models', {})
        sorted_models = sorted(models.items(), key=lambda item: item[1].get('label', item[1].get('displayName', item[0])))
        
        output_data = {
            "timestamp": datetime.datetime.now().isoformat(),
            "promptCredits": {
                "used": used_credits,
                "limit": monthly_credits,
                "remaining": available_credits
            },
            "models": []
        }
        
        for model_id, model_info in sorted_models:
            label = model_info.get('label') or model_info.get('displayName') or model_id
            
            # Internal models filter
            if model_id.startswith('chat_') or model_id.startswith('tab_') or 'image' in model_id or model_id.startswith('rev') or 'mquery' in model_id or 'lite' in model_id:
                continue
                
            quota_info = model_info.get('quotaInfo')
            if not quota_info:
                continue
                
            remaining_fraction = quota_info.get('remainingFraction', 1.0)
            used_percentage = round((1 - remaining_fraction) * 100, 1)
            remaining_percentage = round(remaining_fraction * 100, 1)
            
            reset_time = quota_info.get('resetTime', 'N/A')
            
            output_data["models"].append({
                "modelId": model_id,
                "label": label,
                "usedPercentage": used_percentage,
                "remainingPercentage": remaining_percentage,
                "resetDate": reset_time
            })
            
        LIMITS_FILE.write_text(json.dumps(output_data, ensure_ascii=False, indent=2), encoding='utf-8')
        logging.info("Quota data fetched successfully")
        
    except Exception as e:
        logging.error(f"Error fetching quota data: {type(e).__name__}")
        LIMITS_FILE.write_text(json.dumps({"error": "fetch_failed"}, indent=2))

def main():
    if not client_credentials() or not load_tokens():
        logging.error("No credentials. Run interactive auth setup first.")
        sys.exit(1)
        
    fetch_and_save_quota()

if __name__ == '__main__':
    main()

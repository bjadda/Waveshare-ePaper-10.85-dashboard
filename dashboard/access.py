"""Device-local sign-in. Pairing codes appear only on the physical panel."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time
from collections import deque
from http.cookies import SimpleCookie, CookieError
from dashboard.private_store import private_file

AUTH = Path(os.environ.get('PAPERBOARD_KEYS', str(Path.home()/'paperboard'/'keys')))
PAIR_DIR = Path(os.environ.get('PAPERBOARD_PAIR','/run/paperboard-web'))
COOKIE='__Host-paperboard'
DAYS=30
PAIR_SECONDS=15*60
CAMERA_SECONDS=5*60

class InputError(ValueError):
    """Fixed validation text that can safely be sent to the editor."""

def atomic(path, content):
    with private_file(path) as out:
        out.write(content)

def password_hash(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def code_for_screen():
    try:
        entry=json.loads((PAIR_DIR/'pair.json').read_text())
        until=entry['until']
        code=entry['code']
        if (type(until) in (float,int) and 0 < until-time.time() <= 300
                and isinstance(code,str) and re.fullmatch('[0-9]{8}',code)):
            return code
    except (OSError,ValueError,KeyError,TypeError,OverflowError):
        pass
    return None

class Access:
    def __init__(self, directory=AUTH):
        self.dir=directory
        self.directory_lock=threading.RLock()
        self.trials=deque()
        self.secret=directory/'password.json'
        self.sessions=directory/'sessions.json'
        self.camera_until={}
        self.last_pair=-1e6

    def has_password(self):
        return self.secret.exists()

    def request_code(self):
        with self.directory_lock:
            if self.has_password():
                raise InputError('Sign in with your password or reset it through the local launcher.')
            if code_for_screen():
                return
            if time.monotonic()-self.last_pair<300:
                raise InputError('Please wait five minutes before requesting a new code.')
            self.last_pair=time.monotonic()
            atomic(PAIR_DIR/'pair.json',json.dumps(dict(code=f'{secrets.randbelow(10**8):08}',until=time.time()+300)))

    def change(self,password):
        if not isinstance(password,str) or not password.strip() or not 12<=len(password)<=128:
            raise InputError('Choose a password of 12 to 128 characters.')
        with self.directory_lock:
            salt=secrets.token_hex(16)
            credential=json.dumps(dict(salt=salt,hash=password_hash(password,salt)))
            # Revoke every session before replacing the password. A failed
            # revocation must never leave old sessions valid under a new key.
            self.sessions.unlink(missing_ok=True)
            (PAIR_DIR/'pair.json').unlink(missing_ok=True)
            self.camera_until.clear()
            atomic(self.secret,credential)
            self.trials.clear()

    def tokens(self):
        try:
            saved=json.loads(self.sessions.read_text())
        except (ValueError,OSError):
            return {}
        if not isinstance(saved,dict):
            return {}
        now=time.time()
        # A long-lived cookie from an older, still unpaired device must not
        # bypass the shorter setup window after upgrading.
        lifetime=DAYS*86400 if self.has_password() else PAIR_SECONDS
        return {k:v for k,v in saved.items() if re.fullmatch('[0-9a-f]{64}',k)
                and type(v) in (int,float) and now<v<=now+lifetime}

    def issue(self,previous=''):
        raw=secrets.token_urlsafe(32)
        with self.directory_lock:
            sessions=self.tokens()
            sessions.pop(self.key(previous),None)
            if len(sessions)>=20:
                del sessions[min(sessions,key=sessions.get)]
            lifetime=DAYS*86400 if self.has_password() else PAIR_SECONDS
            sessions[self._session_digest(raw)]=time.time()+lifetime
            atomic(self.sessions,json.dumps(sessions))
            self.camera_until={k:v for k,v in self.camera_until.items() if k in sessions}
        return f'{COOKIE}={raw}; Max-Age={lifetime}; HttpOnly; Secure; SameSite=Strict; Path=/'

    def sign_in(self,password,previous=''):
        """Do not allow a concurrent password reset between login and issuance."""
        with self.directory_lock:
            return self.issue(previous) if self.login(password) else None

    def confirm_camera(self,header,password=None):
        """Short-lived camera permission is scoped to this signed-in browser."""
        with self.directory_lock:
            key=self.key(header)
            if not key or key not in self.tokens():
                return 'expired'
            if not self.has_password():
                return 'setup'
            if time.monotonic()<self.camera_until.get(key,0):
                return 'ok'
            if password is None:
                return 'password'
            try:
                if not self.login(password):
                    return 'retry'
            except ValueError:
                return 'limited'
            self.camera_until[key]=time.monotonic()+CAMERA_SECONDS
            return 'ok'

    def _session_digest(self,raw):
        # Separate setup tokens from password logins, including cookies issued
        # before short pairing sessions were introduced.
        prefix=b'' if self.has_password() else b'pairing-v2:'
        return hashlib.sha256(prefix+raw.encode()).hexdigest()

    def key(self,header):
        if (not isinstance(header,str) or not 0<len(header)<=8192
                or len(re.findall(r'(?:^|;)\s*'+re.escape(COOKIE)+r'\s*=',header))!=1):
            return ''
        try:
            value=SimpleCookie(header)[COOKIE].value
        except (CookieError,KeyError,TypeError):
            return ''
        return self._session_digest(value) if re.fullmatch(r'[A-Za-z0-9_-]{43}',value) else ''

    def valid(self,header):
        key=self.key(header)
        return bool(key) and key in self.tokens()

    def logout(self,header):
        with self.directory_lock:
            sessions=self.tokens()
            key=self.key(header)
            sessions.pop(key,None)
            self.camera_until.pop(key,None)
            atomic(self.sessions,json.dumps(sessions))

    def login(self,password):
        if not isinstance(password,str) or not password or len(password)>128:
            return False
        with self.directory_lock:
            now=time.monotonic()
            while self.trials and self.trials[0]<now-300:
                self.trials.popleft()
            if len(self.trials)>=8:
                raise InputError('Too many attempts. Wait five minutes and try again.')
            self.trials.append(now)
            if self.has_password():
                try:
                    data=json.loads(self.secret.read_text())
                    ok=(bool(re.fullmatch(r'[0-9a-f]{32}',data['salt']))
                        and hmac.compare_digest(data['hash'],password_hash(password,data['salt'])))
                except (OSError,ValueError,TypeError,KeyError):
                    ok=False
            else:
                code=code_for_screen()
                ok=bool(code) and hmac.compare_digest(code.encode(),password.strip().encode())
                if ok:
                    (PAIR_DIR/'pair.json').unlink(missing_ok=True)
            if ok:
                self.trials.clear()
            return ok

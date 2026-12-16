"""Device-local sign-in. Pairing codes appear only on the physical panel."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import threading
import time
from collections import deque
from http.cookies import SimpleCookie, CookieError

AUTH = Path(os.environ.get('PAPERBOARD_KEYS', str(Path.home()/'paperboard'/'keys')))
PAIR_DIR = Path(os.environ.get('PAPERBOARD_PAIR','/run/paperboard-web'))
COOKIE='__Host-paperboard'
DAYS=30

def atomic(path, content):
    tmp=path.with_name('.'+path.name+'-'+secrets.token_hex(6))
    try:
        with open(tmp,'x',opener=lambda f,flags:os.open(f,flags,0o600)) as out:
            out.write(content)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def password_hash(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def code_for_screen():
    try:
        entry=json.loads((PAIR_DIR/'pair.json').read_text())
        if time.time() < entry['until']:
            return entry['code']
    except (OSError,ValueError,KeyError):
        pass
    return None

class Access:
    def __init__(self, directory=AUTH):
        self.dir=directory
        self.directory_lock=threading.RLock()
        self.trials=deque()
        self.secret=directory/'password.json'
        self.sessions=directory/'sessions.json'
        self.last_pair=-1e6

    def has_password(self):
        return self.secret.exists()

    def request_code(self):
        with self.directory_lock:
            if self.has_password():
                raise ValueError('Sign in with your password or reset it through the local launcher.')
            if code_for_screen():
                return
            if time.monotonic()-self.last_pair<300:
                raise ValueError('Please wait five minutes before requesting a new code.')
            self.last_pair=time.monotonic()
            atomic(PAIR_DIR/'pair.json',json.dumps(dict(code=f'{secrets.randbelow(10**8):08}',until=time.time()+300)))

    def change(self,password):
        if not isinstance(password,str) or not 12<=len(password)<=128:
            raise ValueError('Choose a password of 12 to 128 characters.')
        with self.directory_lock:
            salt=secrets.token_hex(16)
            atomic(self.secret,json.dumps(dict(salt=salt,hash=password_hash(password,salt))))
            self.sessions.unlink(missing_ok=True)
            (PAIR_DIR/'pair.json').unlink(missing_ok=True)

    def tokens(self):
        try:
            saved=json.loads(self.sessions.read_text())
        except (ValueError,OSError):
            return {}
        return {k:v for k,v in saved.items() if v>time.time()}

    def issue(self):
        raw=secrets.token_urlsafe(32)
        with self.directory_lock:
            sessions=self.tokens()
            if len(sessions)>=20:
                del sessions[min(sessions,key=sessions.get)]
            sessions[hashlib.sha256(raw.encode()).hexdigest()]=time.time()+DAYS*86400
            atomic(self.sessions,json.dumps(sessions))
        return f'{COOKIE}={raw}; Max-Age={DAYS*86400}; HttpOnly; Secure; SameSite=Strict; Path=/'

    def key(self,header):
        try:
            value=SimpleCookie(header)[COOKIE].value
        except (CookieError,KeyError,TypeError):
            return ''
        return hashlib.sha256(value.encode()).hexdigest()

    def valid(self,header):
        return self.key(header) in self.tokens()

    def logout(self,header):
        with self.directory_lock:
            sessions=self.tokens()
            sessions.pop(self.key(header),None)
            atomic(self.sessions,json.dumps(sessions))

    def login(self,password):
        if not isinstance(password,str) or not password or len(password)>128:
            return False
        with self.directory_lock:
            now=time.monotonic()
            while self.trials and self.trials[0]<now-300:
                self.trials.popleft()
            if len(self.trials)>=8:
                raise ValueError('Too many attempts. Wait five minutes and try again.')
            self.trials.append(now)
            if self.has_password():
                data=json.loads(self.secret.read_text())
                ok=hmac.compare_digest(data['hash'],password_hash(password,data['salt']))
            else:
                code=code_for_screen()
                ok=bool(code) and hmac.compare_digest(code.encode(),password.strip().encode())
                if ok:
                    (PAIR_DIR/'pair.json').unlink(missing_ok=True)
            if ok:
                self.trials.clear()
            return ok

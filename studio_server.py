"""Paperboard. HTTPS with device pairing, plus a loopback-only SSH entrance."""
import argparse
import base64
import copy
import hashlib
import http.server
import io
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import socket
import ssl
import sys
import threading
import time
from urllib.parse import urlsplit

import config_server as legacy
import paperboard
from dashboard import dashboard_config as cfg, dashboard_defaults, house_readings
from dashboard.access import Access, AUTH, PAIR_DIR, COOKIE
from dashboard import board_config, board_icons, boards
from dashboard import hub, hub_auth, hub_git, panel_sleep

ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('PAPERBOARD_DATA',str(ROOT)))
CONTROL=Path(os.environ.get('PAPERBOARD_CONTROL',str(Path.home()/'paperboard')))
DEFAULTS=dashboard_defaults.dashboard_config_defaults()
ACCESS=Access()
WRITE=threading.Lock()
RENDER=threading.Lock()
CHECK=threading.Lock()
SECRETS=(('homeassistant','token'),('github','token'),('lastfm','api_key'),('bambu','access_code'),('calendar','urls'))
DEVICE={'name':socket.gethostname().split('.')[0].lower(),'ips':[],'fingerprint':''}

def config():
    path=DATA/'dashboard_config.json'
    if path.exists():
        return cfg.merge_config(json.loads(path.read_text(encoding='utf-8-sig')),DEFAULTS)
    return cfg.default_config(DEFAULTS)

def revision(c):
    return hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()[:20]

def public(c):
    out=copy.deepcopy(c)
    for provider,k in SECRETS:
        out['integrations'][provider][k]=[] if k=='urls' else ''
    return out

def info(c,local):
    return dict(config=public(c),defaults=cfg.default_config(DEFAULTS),meta=legacy.metadata(True),revision=revision(c),
                templates=boards.TEMPLATES,widgets=boards.WIDGETS,icons=board_icons.ICONS,
                paired=paperboard.paired(),sensorKeys=sorted(house_readings._KEYS),device=DEVICE,local=local,
                password=ACCESS.has_password(),path='On this Pi',frame=paperboard.cached('last.json'),
                stored=[k for k,f in SECRETS if c['integrations'][k][f]])

def prepare(data,old,clear=()):
    if not isinstance(data,dict) or not all(isinstance(data.get(k),dict) for k in ('profiles','integrations','location','display','house')):
        raise ValueError('Invalid dashboard configuration.')
    if data.get('active_profile') not in data['profiles']:
        raise ValueError('Choose an existing profile.')
    display=data['display']
    if display.get('rotation') and len(set(display.get('order',[])).intersection(data['profiles']))<2:
        raise ValueError('Choose at least two profiles to rotate.')
    if not isinstance(display.get('interval'),int) or not 1<=display['interval']<=1440:
        raise ValueError('Choose a whole number of minutes from 1 to 1440.')
    if display.get('font') not in ('original','aldrich','classic','barlow') or display.get('mode') not in ('paper','ink') or display.get('orientation') not in (0,180):
        raise ValueError('Unknown display option.')
    for key,limit in [('lat',90),('lon',180)]:
        value=data['location'].get(key)
        if type(value) not in (int,float) or not -limit<=value<=limit:
            raise ValueError('Enter valid weather coordinates.')
    if len(data['profiles'])>24 or any(not re.fullmatch('[a-z0-9][a-z0-9_-]{0,63}',k) or k in ('constructor','prototype') for k in data['profiles']):
        raise ValueError('Invalid profile name or too many profiles.')
    board_config.validate(data)
    new=cfg.merge_config(data,DEFAULTS)
    for provider,k in SECRETS:
        target=new['integrations'][provider]
        previous=old['integrations'][provider]
        if provider in clear:
            target[k]=[] if k=='urls' else ''
        elif not target[k] and previous[k]:
            if provider=='homeassistant' and target['base_url']!=previous['base_url']:
                raise ValueError('Enter a new Home Assistant token when changing its server address.')
            if provider=='bambu' and target['ip']!=previous['ip']:
                raise ValueError('Enter a new access code when changing the printer address.')
            target[k]=previous[k]
    ha=new['integrations']['homeassistant']
    if ha['base_url']:
        u=urlsplit(ha['base_url'])
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError('Enter a Home Assistant base URL without credentials.')
    if new['house']['paired'] and not paperboard.paired():
        raise ValueError('This Pi has no existing Home Assistant sign-in.')
    if any(k not in house_readings._KEYS or not re.fullmatch(r'(?:sensor|binary_sensor)\.[a-z0-9_]+',v)
           for k,v in new['house']['sensors'].items()):
        raise ValueError('Select valid sensor or binary_sensor IDs for the House profile.')
    if any(not re.fullmatch(r'[a-z][a-z0-9_]*\.[a-z0-9_]+',e.get('entity_id','')) for e in ha['entities']):
        raise ValueError('Use one valid Home Assistant entity ID per line.')
    before=old['display']
    changed=any(new['display'][k]!=before[k] for k in ('rotation','order','interval'))
    new['display']['start']=int(time.time()) if changed or not before.get('start') else before['start']
    return new

def restart():
    if os.environ.get('PAPERBOARD_TEST')!='1':
        (CONTROL/'restart.request').touch()

def get_sensors(c):
    client=paperboard.home_client(c)
    raw=client.get('/api/states')
    if not isinstance(raw,list): raise RuntimeError()
    sensors=[]
    for it in raw:
        key=it.get('entity_id','')
        if board_config.ENTITY.fullmatch(key):
            sensors.append([key,str((it.get('attributes') or {}).get('friendly_name',key))[:90]])
    return sorted(sensors)

class Handler(http.server.BaseHTTPRequestHandler):
    server_version='Paperboard'
    sys_version=''
    def log_message(self,*args): pass
    def response(self,status,body,mime='application/json',cookie=None,location=None,encoded=False):
        if isinstance(body,(dict,list)):
            body=json.dumps(body,allow_nan=False).encode()
        if isinstance(body,str):body=body.encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        if encoded:self.send_header('Content-Encoding','gzip')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; font-src 'self' data:; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if cookie:self.send_header('Set-Cookie',cookie)
        if location:self.send_header('Location',location)
        self.end_headers()
        if self.command!='HEAD':
            self.wfile.write(body)
    def trusted(self):
        return self.server.local or ACCESS.valid(self.headers.get('Cookie',''))
    def guard(self):
        host=self.headers.get('Host','').lower()
        name=host.split(':')[0]
        valid={'127.0.0.1','localhost'} if self.server.local else set(DEVICE['ips']+[DEVICE['name'],DEVICE['name']+'.local',self.connection.getsockname()[0]])
        if name not in valid or host not in (name, name+':'+str(self.server.server_port)):
            self.response(403,{'error':'Open the device address directly.'})
            return False
        if self.command=='POST':
            origin=self.headers.get('Origin','')
            expected=('http://' if self.server.local else 'https://')+host
            if origin!=expected or self.headers.get('Sec-Fetch-Site','same-origin')!='same-origin':
                self.response(403,{'error':'Reopen the configurator to continue.'})
                return False
        return True
    def do_HEAD(self): self.do_GET()
    def do_GET(self):
        if not self.guard():return
        route=urlsplit(self.path).path
        assets={'/':('index.html','text/html; charset=utf-8'),'/studio.css':('studio.css','text/css'),
                '/studio.js':('studio.js','text/javascript'),'/font.ttf':('../fnt/Barlow-Medium.ttf','font/ttf'),
                '/boards.js':('boards.js','text/javascript'),'/boards.css':('boards.css','text/css'),
                '/bold.ttf':('../fnt/Barlow-SemiBold.ttf','font/ttf')}
        if route in assets:
            name,mime=assets[route]
            return self.response(200,(ROOT/'studio'/name).read_bytes(),mime)
        if route=='/api/session':
            return self.response(200,dict(signedIn=self.trusted(),password=ACCESS.has_password(),local=self.server.local))
        if hub_auth.serve_callback(self,route):return
        if not self.trusted():
            if route=='/editor':return self.response(302,b'',location='/')
            return self.response(401,dict(error='Sign in first.'))
        if route in ('/editor','/editor.js'):
            name,mime=('index.html','text/html; charset=utf-8') if route=='/editor' else ('editor.js','text/javascript; charset=utf-8')
            path=ROOT/'studio'/'editor'/name
            precompressed=path.with_name(name+'.gz')
            if 'gzip' in self.headers.get('Accept-Encoding','') and precompressed.exists():
                return self.response(200,precompressed.read_bytes(),mime,encoded=True)
            return self.response(200,path.read_bytes(),mime)
        if route in ('/api/hub','/api/hub/readings'):
            with WRITE:
                data=hub.load(DATA)
                result=hub.view if route=='/api/hub' else hub.readings
                return self.response(200,result(sys.modules[__name__],config(),data))
        if route=='/api/config':
            return self.response(200,info(config(),self.server.local))
        if route=='/api/status':
            return self.response(200,paperboard.cached('last.json'))
        if route=='/api/frame':
            try:return self.response(200,(paperboard.RAM/'last.png').read_bytes(),'image/png')
            except OSError:return self.response(404,{})
        if route=='/advanced':
            return self.response(200,legacy.HTML,'text/html; charset=utf-8')
        if route=='/app.js':
            return self.response(200,legacy.JS,'text/javascript')
        if route=='/app.css':
            return self.response(200,legacy.CSS,'text/css')
        return self.response(404,{})
    def do_POST(self):
        if not self.guard():return
        try:
            length=int(self.headers.get('Content-Length',0))
            limit=3145728 if urlsplit(self.path).path in ('/api/hub/preview','/api/hub/apply','/api/hub/import') else 524288
            if length<0 or length>limit:
                return self.response(413,dict(error='Request too large.'))
            if length and self.headers.get_content_type()!='application/json':
                return self.response(415,{})
            j=json.loads(self.rfile.read(length)) if length else {}
            if not isinstance(j,dict): return self.response(400,{})
            route=urlsplit(self.path).path
            if route=='/api/code':
                if panel_sleep.scheduled(hub.load(DATA), time.time()):
                    return self.response(423,dict(error='Display asleep. Use an existing sign-in or the local SSH launcher, or request a code after wake-up.'))
                ACCESS.request_code()
                return self.response(200,dict(ok=True))
            if route=='/api/login':
                if not ACCESS.login(j.get('password')):
                    return self.response(401,dict(error='Check the password or current display code.'))
                return self.response(200,dict(ok=True),cookie=ACCESS.issue())
            if not self.trusted(): return self.response(401,dict(error='Sign in first.'))
            if route.startswith('/api/hub/'):
                return hub.post(sys.modules[__name__],self,route,j)
            if route=='/api/password':
                if not self.server.local and ACCESS.has_password() and not ACCESS.login(j.get('old')):
                    return self.response(403,dict(error='Check the current password.'))
                ACCESS.change(j.get('password'))
                return self.response(200,dict(ok=True),cookie=None if self.server.local else ACCESS.issue())
            if route=='/api/logout':
                ACCESS.logout(self.headers.get('Cookie',''))
                return self.response(200,{},cookie=COOKIE+'=; Max-Age=0; Secure; HttpOnly; SameSite=Strict; Path=/')
            if route=='/api/restart':
                restart()
                return self.response(200,{'ok':True})
            if route=='/api/debug-bundle':
                # Export only non-personal diagnostics. Integration fields and logs can contain private URLs.
                import zipfile
                buf=io.BytesIO()
                with zipfile.ZipFile(buf,'w') as z:
                    z.writestr('status.json',json.dumps({'service':legacy.service_status(),'frame':paperboard.cached('last.json')},indent=2))
                return self.response(200,buf.getvalue(),'application/zip')
            if route in ('/api/config','/api/apply','/api/preview','/api/sensors'):
                with WRITE:
                    old=config()
                    if j.get('revision')!=revision(old):
                        return self.response(409,dict(error='Settings changed in another tab. Reload before applying.'))
                    draft=j if route=='/api/config' else j['config']
                    if route=='/api/sensors':
                        # Discovery must work while a sensor field is half-typed.
                        connection=copy.deepcopy(old)
                        connection['house']['paired']=draft['house'].get('paired',False)
                        ha=connection['integrations']['homeassistant']
                        submitted=draft['integrations']['homeassistant']
                        for key in ('base_url','token'):
                            ha[key]=submitted.get(key,'')
                        draft=connection
                    new=prepare(draft,old,j.get('clear',[]))
                    if route in ('/api/apply','/api/config'):
                        needs_restart=any(new[k]!=old[k] for k in ('widgets','location','integrations','sources'))
                        needs_restart=needs_restart or new['house']!=old['house']
                        needs_restart=needs_restart or ('house' in old['profiles'])!=('house' in new['profiles'])
                        needs_restart=needs_restart or new['display']['setup']!=old['display']['setup']
                        if needs_restart:
                            (CONTROL/'restart.request').parent.mkdir(parents=True,exist_ok=True)
                        cfg.save_config(DATA,new,DEFAULTS)
                        hub_auth.retire(old,new)
                        hub_git.retire(old,new)
                        if needs_restart: restart()
                        result=info(new,self.server.local)
                        result['restarting']=needs_restart
                        return self.response(200,result)
                if route=='/api/sensors':
                    if not CHECK.acquire(blocking=False):return self.response(429,dict(error='Already checking sensors.'))
                    try:
                        return self.response(200,dict(sensors=get_sensors(new)))
                    except Exception:
                        return self.response(422,dict(error='Could not read Home Assistant. Check its URL, certificate, token and account permissions.'))
                    finally: CHECK.release()
                if not RENDER.acquire(blocking=False):
                    return self.response(429,dict(error='Preview busy. Try again shortly.'))
                try:
                    profile=j.get('profile')
                    if profile not in new['profiles']:raise ValueError('Choose a profile.')
                    image=paperboard.preview(new,profile)
                    buf=io.BytesIO()
                    image.save(buf,format='PNG')
                    return self.response(200,buf.getvalue(),'image/png')
                finally: RENDER.release()
            return self.response(404,{})
        except (ValueError,TypeError,KeyError,OverflowError) as exc:
            msg=str(exc) if type(exc)==ValueError and str(exc).endswith('.') else 'Check the submitted settings.'
            self.response(400,dict(error=msg))
        except Exception:
            self.response(500,dict(error='The Pi could not complete that request. Please retry.'))

class Redirect(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        name=self.headers.get('Host','').split(':')[0].lower()
        if name not in DEVICE['ips']+[self.connection.getsockname()[0],DEVICE['name']+'.local']:
            name=DEVICE['name']+'.local'
        self.send_response(302)
        self.send_header('Location','https://'+name+'/')
        self.end_headers()
    do_HEAD=do_GET

class Server(http.server.ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    def __init__(self,addr,handler,local=False,context=None):
        self.local=local
        self.context=context
        self.slots=threading.BoundedSemaphore(10)
        super().__init__(addr,handler)
    def verify_request(self,request,addr):
        return ipaddress.ip_address(addr[0]).is_private
    def process_request(self,request,addr):
        if not self.slots.acquire(blocking=False):
            return self.shutdown_request(request)
        super().process_request(request,addr)
    def process_request_thread(self,request,addr):
        try:
            request.settimeout(12)
            if self.context:
                request=self.context.wrap_socket(request,server_side=True)
            super().process_request_thread(request,addr)
        except OSError:
            request.close()
        finally:self.slots.release()
    def handle_error(self,request,addr):
        # Never write request bodies, pairing codes or headers to the journal.
        pass

def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('--local-only',action='store_true')
    parser.add_argument('--port',type=int,default=10885)
    args=parser.parse_args()
    servers=[]
    if not args.local_only:
        DEVICE.update(json.loads((AUTH/'device.json').read_text()))
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(AUTH/'device.pem',AUTH/'device.key')
        servers=[Server(('',443),Handler,context=context),Server(('',80),Redirect)]
    local=Server(('127.0.0.1',args.port),Handler,local=True)
    for server in servers:
        threading.Thread(target=server.serve_forever,daemon=True).start()
    print('Paperboard ready',flush=True)
    local.serve_forever()

if __name__=='__main__':
    main()

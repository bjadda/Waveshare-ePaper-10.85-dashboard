"""Prepare device-local files as the display owner. No account data in the installer."""
import ast
import copy
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dashboard import dashboard_config as cfg, dashboard_defaults
from dashboard.access import AUTH, atomic
from dashboard.private_store import check_owner, private_file
from paperboard import PAIR, paired

# No directory copies. These are the only files transferred between releases.
PRIVATE_FILES = ('dashboard_config.json', 'hub.json', 'config.env', 'credentials.json',
                 'token.json', 'strava_token.json', 'roborock_session.pkl',
                 'roborock_stats.json', 'antigravity_creds.json', 'claude_creds.json',
                 'openai_creds.json')
KEY_FILES = ('device.pem', 'device.key', 'device.json', 'password.json',
             'sessions.json', 'github-client-id', '.github.lock')


def _owned_directory(path, tighten=True):
    # Never chmod through a link, including a link to a different owner.
    check_owner(path.lstat(), directory=True)
    if hasattr(os, 'O_DIRECTORY'):
        fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        try:
            info = os.fstat(fd)
            check_owner(info, directory=True)
            if tighten and (info.st_mode & 0o7777) != 0o700:
                os.fchmod(fd, 0o700)
        finally:
            os.close(fd)


def _protect(path, *, destination=None, tighten=True):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    check_owner(info)
    flags = getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with open(path, 'rb', opener=lambda name, mode: os.open(name, mode | flags)) as source:
        info = os.fstat(source.fileno())
        check_owner(info)
        if tighten and os.name == 'posix' and (info.st_mode & 0o7777) != 0o600:
            os.fchmod(source.fileno(), 0o600)
        if destination is not None:
            with private_file(destination, binary=True) as output:
                shutil.copyfileobj(source, output)


def stage_settings(old):
    """Harden known managed files. Do not change the legacy installation."""
    home = Path.home()
    base = home / 'paperboard'
    releases = base / 'releases'
    if ROOT.parent != releases or ROOT.resolve(strict=True) != ROOT:
        raise ValueError('Install from a staged Paperboard release.')
    legacy = old == home / 'dashboard'
    if not legacy and (old.parent != releases or old == ROOT or old.resolve(strict=True) != old):
        raise ValueError('The previous release is outside the managed releases directory.')
    for directory in (base, releases, ROOT):
        _owned_directory(directory)

    # Never follow unrelated entries, modify archived contents or copy older
    # credentials over a newer account. Harden retained rollback copies in place.
    for directory in releases.iterdir():
        if (directory not in (old, ROOT)
                and re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-zA-Z0-9]{8}', directory.name)
                and not directory.is_symlink() and directory.is_dir()):
            _owned_directory(directory)
            for name in PRIVATE_FILES:
                _protect(directory / name)
    if legacy and not old.exists() and not old.is_symlink():
        return
    _owned_directory(old, tighten=not legacy)
    for name in PRIVATE_FILES:
        _protect(old / name, destination=ROOT / name, tighten=not legacy)


def secure_keys():
    AUTH.mkdir(mode=0o700, parents=True, exist_ok=True)
    _owned_directory(AUTH)
    for path in AUTH.iterdir():
        if path.name in KEY_FILES or re.fullmatch(r'(ha|gh)-[0-9a-f]{32}\.json', path.name):
            _protect(path)


def network():
    hostname=socket.gethostname().split('.')[0].lower()
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,62}',hostname):
        raise ValueError('Set a valid hostname before setup.')
    result=subprocess.run(['hostname','-I'],check=True,capture_output=True,text=True)
    ips=[]
    for value in result.stdout.split():
        address=ipaddress.ip_address(value)
        if address.version==4 and address.is_private and not address.is_loopback:
            ips.append(str(address))
    return hostname,ips

def certificate():
    secure_keys()
    hostname,ips=network()
    full=hostname+'.local'
    cert,key=AUTH/'device.pem', AUTH/'device.key'
    if not cert.exists() or not key.exists() or subprocess.call(
        ['openssl','x509','-in',str(cert),'-noout','-checkend','864000','-checkhost',full],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL):
        names=','.join(['DNS:'+full,'DNS:'+hostname]+['IP:'+ip for ip in ips])
        with tempfile.TemporaryDirectory(dir=AUTH) as scratch:
            new_cert,new_key = Path(scratch)/'device.pem', Path(scratch)/'device.key'
            subprocess.run(['openssl','req','-new','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                            '-nodes','-days','365','-sha256','-subj','/CN='+full,'-addext','subjectAltName='+names,
                            '-addext','basicConstraints=critical,CA:FALSE','-addext','extendedKeyUsage=serverAuth',
                            '-out',str(new_cert),'-keyout',str(new_key)],check=True)
            ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(new_cert,new_key)
            _protect(new_key, destination=key)
            _protect(new_cert, destination=cert)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert,key)
    digest=hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest().upper()
    atomic(AUTH/'device.json',json.dumps(dict(name=hostname,ips=ips,fingerprint=digest)))
    print('Dashboard address https://'+full)
    print('Certificate SHA-256 '+digest)

def old_labels(path):
    # Read legacy literal captions without executing device-specific display code.
    result={}
    if path.exists():
        for node in ast.walk(ast.parse(path.read_text(encoding='utf8'))):
            if isinstance(node,ast.Call) and getattr(node.func,'attr','')=='printer' and len(node.args)>=3:
                k,v=node.args[1:3]
                if isinstance(k,ast.Constant) and isinstance(v,ast.Constant) and k.value in ('p3c','a1'):
                    result[k.value]=str(v.value)
            if isinstance(node,ast.FunctionDef) and node.name=='enyaq':
                for val in ast.walk(node):
                    if isinstance(val,ast.Constant) and isinstance(val.value,str) and val.value.isupper() and val.value.isalpha() and len(val.value)>=3:
                        result['ev']=val.value
                        break
    return result

def migrate():
    defaults=dashboard_defaults.dashboard_config_defaults()
    path=ROOT/'dashboard_config.json'
    raw=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
    if not isinstance(raw,dict):
        raise ValueError('Cannot migrate this dashboard configuration')
    data=cfg.merge_config(raw,defaults)
    if not raw:
        data['integrations']['bambu']['ip']=''
        data['integrations']['roborock']['email']=''
        data['display']['setup']=True
        data['location']={'lat':0,'lon':0}
        data['profiles']['home']['slots']['left_middle']['widgets']=['time_progress']
        data['profiles']['home']['slots']['right_middle']['widgets']=['crypto']
        data['slots']=copy.deepcopy(data['profiles']['home']['slots'])
    if 'house' not in raw and paired() and (PAIR/'entities.json').exists():
        data['house']['paired']=True
        data['house']['sensors']=json.loads((PAIR/'entities.json').read_text())
        data['house']['labels'].update(old_labels(PAIR/'panel.py'))
    data['profiles'].setdefault('house',{'label':'House','description':'Power, rooms, weather, vehicle and two printers.',
                                     'slots':copy.deepcopy(data['profiles']['home']['slots'])})
    if 'display' not in raw:
        data['display']['order']=[data['active_profile']]+[k for k in data['profiles'] if k!=data['active_profile']]
    cfg.save_config(ROOT,data,defaults)
    print('Preserved existing dashboard configuration' if raw else 'Created starter profiles')

if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == '--from':
        stage_settings(Path(sys.argv[2]))
    elif len(sys.argv) != 1:
        raise SystemExit('Usage: prepare.py [--from OLD_RELEASE]')
    migrate()
    certificate()

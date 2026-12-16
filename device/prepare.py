"""Prepare device-local files as the display owner. No account data in the installer."""
import ast
import copy
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dashboard import dashboard_config as cfg, dashboard_defaults
from dashboard.access import AUTH, atomic
from paperboard import PAIR, paired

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
    AUTH.mkdir(mode=0o700,parents=True,exist_ok=True)
    AUTH.chmod(0o700)
    hostname,ips=network()
    full=hostname+'.local'
    cert,key=AUTH/'device.pem', AUTH/'device.key'
    if not cert.exists() or not key.exists() or subprocess.call(
        ['openssl','x509','-in',str(cert),'-noout','-checkend','864000','-checkhost',full],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL):
        names=','.join(['DNS:'+full,'DNS:'+hostname]+['IP:'+ip for ip in ips])
        subprocess.run(['openssl','req','-new','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                        '-nodes','-days','365','-sha256','-subj','/CN='+full,'-addext','subjectAltName='+names,
                        '-addext','basicConstraints=critical,CA:FALSE','-addext','extendedKeyUsage=serverAuth',
                        '-out',str(cert)+'.new','-keyout',str(key)+'.new'],check=True)
        os.replace(str(key)+'.new',key)
        os.replace(str(cert)+'.new',cert)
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
    migrate()
    certificate()

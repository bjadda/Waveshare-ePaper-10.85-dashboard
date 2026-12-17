"""Device entry point. Keep sampling independent from the one-minute display loop."""
from pathlib import Path
import importlib.util
import json
import logging
import os
import sys
import time
import threading
import requests

from dashboard import board_sources, house_forecast, house_panel, house_readings

ROOT = Path(__file__).resolve().parent
RAM = Path(os.environ.get("PAPERBOARD_RAM", "/run/epaper-house"))
PAIR = Path.home() / 'eink'

def paired():
    return all((PAIR / name).is_file() for name in ('connect.py','ha.session','ha-ca.pem'))

class TokenHome:
    def __init__(self, settings):
        self.url = settings['base_url'].rstrip('/')
        self.http = requests.Session()
        self.http.trust_env = False
        self.http.headers['Authorization'] = 'Bearer ' + settings['token']
    def get(self,path):
        if not self.url or not self.http.headers['Authorization'].strip().split()[1:]:
            raise ValueError('Missing Home Assistant URL or token')
        r = self.http.get(self.url+path,timeout=(4,10),allow_redirects=False)
        if r.status_code == 404:
            return None
        if r.status_code in (401,403):
            from dashboard.hub_auth import Reconnect
            raise Reconnect('Sign in to Home Assistant again.')
        if r.status_code != 200:
            raise RuntimeError('Home Assistant refused the request')
        return r.json()

def home_client(config):
    if config['house']['paired'] and paired():
        # A pre-existing sign-in helper alone knows the private HA host and CA.
        spec = importlib.util.spec_from_file_location('paired_home', PAIR / 'connect.py')
        helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(helper)
        return helper.Home()
    from dashboard import hub_auth
    if hub_auth.oauth(config):
        return hub_auth.Home(config['integrations']['homeassistant'])
    return TokenHome(config['integrations']['homeassistant'])

def dump(name, value):
    tmp=RAM / ('new-'+name)
    tmp.write_text(json.dumps(value, allow_nan=False))
    tmp.replace(RAM/name)

def cached(name):
    try:
        return json.loads((RAM/name).read_text())
    except (OSError,ValueError):
        return {}

def preview(config, profile):
    # This runs only in the configurator process under its preview lock.
    import main as app
    now=time.time()
    sample=cached('snapshot.json')
    app.board_sample=sample
    app.house_outlook=sample.get('weather',{})
    app.house_renderer=lambda epd,fonts: house_panel.draw(sample.get('home',{}),sample.get('weather',{}),
            now,config['display']['font'],config['house']['labels'])
    return app.render_preview(config,state=sample.get('stock',{}),profile=profile,now=now)

def run():
    os.umask(0o077)
    os.environ['PAPERBOARD_SERVICE']='1'
    import main as app
    from dashboard import dashboard_config, dashboard_defaults, hub, hub_auth, hub_git, hub_sources, hub_trial, panel_sleep
    config=dashboard_config.load_config(ROOT,dashboard_defaults.dashboard_config_defaults())
    sensors=config['house']['sensors']
    home=home_client(config)
    def wants_house():
        return 'house' in config['profiles'] and bool(sensors)
    samples={'home':{},'weather':{},'extras':{}}
    def poll(key,get,interval,delay_until,offset=0):
        last=None
        time.sleep(max(0,delay_until-time.time()))
        while True:
            start=time.time()
            try:
                samples[key]=get()
                if last is not False:
                    logging.info('Updated %s',key)
                last=False
                wait=interval
            except Exception as exc:
                if last!=type(exc).__name__:
                    logging.warning('%s unavailable (%s)',key,type(exc).__name__)
                last=type(exc).__name__
                wait=min(interval,180)
            target=((int(start)-offset)//wait+1)*wait+offset
            time.sleep(min(wait,max(5,target-time.time())))
    def weather():
        return house_forecast.fetch(app.LOCATION_LAT,app.LOCATION_LON)
    def read():
        return house_readings.fetch(home,sensors)
    extra_client=home_client(config)
    def read_extras():
        # Read live layout selections so changing a custom sensor requires no restart.
        try:
            settings=hub_git.resolve(app._runtime_config)
        except RuntimeError:
            settings={**app._runtime_config,'widgets':{**app._runtime_config['widgets'],'github':False}}
        return board_sources.fetch(extra_client,settings,
                                   app.snapshot_data_store() or {},samples['extras'],
                                   shared_github=hub_sources.modular_github)
    def poll_hub():
        # Single sampler for every editor session and every dashboard. Only the
        # display process talks to providers during normal operation.
        refresh = Path(os.environ.get('PAPERBOARD_CONTROL',str(Path.home()/'paperboard'))) / 'hub-refresh.request'
        last = {}
        while True:
            try:
                refresh.unlink(missing_ok=True)
                doc = hub.load(ROOT)
                batch = dict(samples, stock=app.snapshot_data_store() or {})
                last = hub.collect(app._runtime_config, doc, batch, last)
                dump('hub-live.json', last)
            except Exception as exc:
                logging.warning('Integration Hub update failed (%s)', type(exc).__name__)
            target = (int(time.time())//60+1)*60+5
            while time.time() < target and not refresh.exists():
                time.sleep(2)
    def render_house(epd,fonts):
        return house_panel.draw(samples['home'],samples['weather'],time.time(),app.DISPLAY.get('font'),app._runtime_config['house']['labels'])
    def stock():
        # A House-only setup should not start unrelated polling services.
        while True:
            c=app._runtime_config
            if c['display'].get('setup'):
                time.sleep(2)
                continue
            order=c['display']['order'] if c['display']['rotation'] else [c['active_profile']]
            legacy=any(k!='house' and not c['profiles'][k].get('tiles') for k in order)
            if legacy or any(c['widgets'][key] for key in ('calendar','openai','bambu','roborock')):
                return stock_worker()
            time.sleep(2)
    def stock_ha():
        if not config['house']['paired'] and not hub_auth.oauth(config):
            return original_ha()
        results=[]
        for e in config['integrations']['homeassistant']['entities'][:3]:
            state=stock_client.get('/api/states/'+e['entity_id'])
            if state:
                a=state.get('attributes',{})
                raw=state['state']
                try: raw=str(round(float(raw),1))
                except ValueError: pass
                results.append(dict(label=e['label'],state=raw,unit=e['unit'] or a.get('unit_of_measurement','')))
        return {'entities':results,'error':not results,'connected':bool(results)}
    pending=None
    last_display=None
    last_good={'enabled':False}
    def load_display():
        nonlocal last_good
        try:
            last_good=hub.load(ROOT)
        except (OSError,ValueError) as exc:
            logging.warning('Cannot load visual dashboard (%s)', type(exc).__name__)
        return last_good
    clock=hub_trial.PanelClock(ROOT/'hub.json', load_display)
    def sleep_due():
        return panel_sleep.scheduled(load_display(),time.time())
    def render(epd,fonts=None):
        nonlocal pending
        doc=load_display()
        visual=doc['enabled'] and not config['display'].get('setup')
        offset=time.time()%60
        starting=last_display is None and doc.get('started',0)<=time.time()
        if (not visual or starting) and offset>=45:
            time.sleep(60-offset)
        if visual and starting:
            # Preserve a rotation anchored just after the minute (including
            # the return from a quick test) without delaying the clock.
            phase=doc.get('started',0)%60
            if phase<=5:
                time.sleep(max(0,phase-time.time()%60))
        if not visual and wants_house():
            end=time.monotonic()+3
            while samples['home'].get('ts',0)//60 < int(time.time())//60 and time.monotonic()<end:
                time.sleep(0.1)
        ts=int(time.time())
        interval=panel_sleep.window(doc, ts)
        if interval:
            # Never render a dashboard or a pairing code while asleep. The
            # white preview is published only after Clear and sleep succeed.
            from PIL import Image
            clock.begin({},ts)
            white=Image.new('1',(epd.width,epd.height),1)
            pending=(white,dict(rendered=ts,visual=False,profile=None,sleeping=True,
                               interval=interval,trialStep=None))
            return white
        app.house_outlook=samples['weather']
        app.board_sample=samples.copy()
        profile=None
        try:
            board=clock.begin(doc if visual else {},ts)
            if visual:
                app._live_layout(ts)
                live=hub.fresh(cached('hub-live.json'),hub.signature(app._runtime_config,doc))
                profile,img=hub.render(doc,live,ts,board=board)
                if app.DISPLAY.get('orientation') == 180:
                    img=img.rotate(180)
        except Exception as exc:
            logging.warning('Unable to render visual dashboard (%s)',type(exc).__name__)
            profile=None
        if profile is None:
            img=original_render(epd,fonts)
        # Pairing is explicit, expires automatically and never enters the web preview.
        saved=img
        from dashboard.access import code_for_screen
        code=code_for_screen()
        if code:
            from PIL import ImageDraw, ImageFont
            img=img.copy()
            if app.DISPLAY.get('orientation') == 180:
                img=img.rotate(180)
            draw=ImageDraw.Draw(img)
            draw.rounded_rectangle((294,110,1066,370),22,fill=1,outline=0,width=6)
            for y,text,size in [(160,'Paperboard sign-in code',40),(242,code[:4]+' '+code[4:],94),
                                (327,'Use only on your dashboard sign-in page',29)]:
                draw.text((680,y),text,font=ImageFont.truetype(str(ROOT/'fnt/Barlow-Bold.ttf'),size),anchor='mm',fill=0)
            if app.DISPLAY.get('orientation') == 180:
                img=img.rotate(180)
        current=samples['home']
        pending=(saved,dict(rendered=ts,sleeping=False,profile=profile or app.ACTIVE_PROFILE,visual=profile is not None,home=current.get('ts'),weather=samples['weather'].get('ts'),
                           trialStep=clock.step,valid=sum(current.get(k) is not None for k in sensors),sensors=len(sensors)))
        return img
    def transfer(epd,buf,counter):
        nonlocal pending,last_display
        frame,meta=pending
        current=(meta['visual'],meta['profile'])
        try:
            if meta['sleeping']:
                # An edit to the wake time must not re-energize a sleeping panel.
                if clock.sleep_window is None:
                    app.clear_display(epd,deep=True)
                    clock.asleep_since=int(time.time())
                clock.sleep_window=meta.pop('interval')
                meta.update(refreshKind='white',partials=0,sleepAt=clock.asleep_since,
                            wakeAt=clock.sleep_window[1])
                result=app.MAX_PARTIALS
            else:
                if clock.sleep_window or clock.failures or clock.needs_full(last_display,current):
                    counter=app.MAX_PARTIALS
                result=original_transfer(epd,buf,counter)
                clock.sleep_window=None
                meta.update(refreshKind='partial' if result else 'full', partials=result,
                            standbyAt=int(time.time()))
                trigger = getattr(epd, 'last_trigger', None)
                if trigger in ('synchronized', 'separate'):
                    meta['refreshTrigger'] = trigger
        except Exception:
            clock.failures+=1
            clock.sleep_window=None
            dump('last.json',dict(fault=True,failedAt=int(time.time()),failures=clock.failures))
            raise
        clock.failures=0
        last_display=current
        pending=None
        try:
            frame.save(RAM/'new.png')
            (RAM/'new.png').replace(RAM/'last.png')
            dump('last.json',meta)
            state=app.snapshot_data_store() or {}
            keep=('weather','aqi','ping','sysload','gmail_unread','gmail_connected','homeassistant','github','printer','calendar','crypto')
            stock_data={}
            for k in keep:
                if k not in state: continue
                try: json.dumps(state[k],allow_nan=False)
                except (ValueError,TypeError): continue
                stock_data[k]=state[k]
            dump('snapshot.json', dict(**samples,stock=stock_data))
        except (OSError,TypeError,ValueError) as e:
            logging.warning('Could not cache preview (%s)',type(e).__name__)
        return result
    original_render,original_transfer=app.render_screen,app.refresh_display
    stock_worker,original_ha=app.update_data_thread,app.fetch_homeassistant_data
    stock_client=home_client(config)
    app.house_renderer=render_house
    app.render_screen,app.refresh_display=render,transfer
    app.update_data_thread,app.fetch_homeassistant_data=stock,stock_ha
    if any(config['location'].values()):
        threading.Thread(target=poll,args=('weather',weather,900,0),daemon=True).start()
    threading.Thread(target=poll_hub,daemon=True).start()
    first=(int(time.time()+13)//60+1)*60
    time.sleep(max(0,first-13-time.time()))
    if not config['display'].get('setup'):
        # Offset the secondary readings from the House poll. The panel refresh
        # must never wait for calendars, price history or repository activity.
        threading.Thread(target=poll,args=('extras',read_extras,60,0,30),daemon=True).start()
        if sensors:
            threading.Thread(target=poll,args=('home',read,60,first),daemon=True).start()
    app.main(wait_for_refresh=clock.wait, sleep_due=sleep_due)

if __name__=='__main__':
    run()

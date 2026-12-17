"""Integration Hub. Persistent layout, device-only settings and ephemeral readings."""
import copy
import hashlib
import io
import json
import re
import time

from dashboard import hub_auth, hub_camera, hub_git, hub_sources, hub_trial, ink_render, house_forecast, news, panel_sleep
from dashboard.access import atomic, InputError

def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()[:24]


def load(root):
    try:
        data = json.loads((root / 'hub.json').read_text(encoding='utf8'))
        if data.get('version') != 1:
            raise InputError('Unsupported Integration Hub version.')
        return data
    except FileNotFoundError:
        return dict(version=1, enabled=False, started=0, project=None, bindings={}, direct=False)


def save(root, doc):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    atomic(root / 'hub.json', json.dumps(doc, separators=(',', ':'), allow_nan=False))


def signature(config, doc):
    return digest([config[k] for k in ('house', 'location', 'integrations', 'sources', 'widgets')]
                  + [doc['bindings'], doc['direct'], doc.get('news')])


def fresh(cache, expected):
    """Expire even a previously good sample if the collector has stopped."""
    if cache.get('signature') != expected:
        return dict(ts=0, fields={}, providers={}, series={})
    if time.time() - cache.get('ts', 0) > 180:
        cache = copy.deepcopy(cache)
        for item in [*cache['fields'].values(), *cache['providers'].values()]:
            if item.get('state') == 'live':
                item['state'] = 'stale'
                if 'value' in item:
                    item['value'] = None
        cache['series'] = {}
    return cache


def collect(config, doc, samples, previous):
    key = signature(config, doc)
    try:
        configured = copy.deepcopy(hub_git.resolve(config))
        failed = False
    except Exception:
        configured = copy.deepcopy(config)
        configured['widgets']['github'] = False
        configured['integrations']['github'].update(token='', repositories=[])
        failed = True
    configured['hub_bambu'] = doc['direct'] and not config['widgets']['bambu']
    result = hub_sources.fetch(configured, doc['bindings'], samples=samples,
                               previous=fresh(previous, key))
    if failed:
        result['providers']['github'] = dict(state='reconnect', count=0, ts=0)
    # Subscription URLs stay outside the portable project. Only the display
    # collector schedules network reads. Rendering and previews use snapshots.
    result['series'].update(news.cache.sample(doc.get('news', news.DEFAULT), int(time.time())))
    result['signature'] = key
    return result


def render(doc, data, now, board=None):
    name = board or ink_render.select_board(doc['project'], now=now, start=doc['started'])
    img = ink_render.render(doc['project'], data['fields'], now=now, start=doc['started'],
                            board=name, series=data.get('series', {}))
    return name, img


def update_project(doc, raw):
    project = ink_render.validate(raw)
    # Keep playback phase through edits, mapping changes and reconnections.
    def plan(state):
        if state:
            p = next(p for p in state['sets'] if p['id'] == state['activeSet'])
            return (p['id'], p['order'], p['minutes'], p.get('durations', {}))
    if not doc['enabled'] or plan(project) != plan(doc['project']):
        doc['started'] = int(time.time())
    doc.update(enabled=True, project=project)


def view(app, config, doc):
    links = config['integrations']
    ha, gh = links['homeassistant'], links['github']
    try:
        ha_url = hub_auth._origin(ha['base_url']) if ha['base_url'] else ''
    except ValueError:
        # Never echo credentials or query strings from older configurations.
        ha_url = ''
    live = readings(app, config, doc)
    return dict(revision=app.revision(config), version=digest(doc), project=doc['project'],
                trialAt=doc.get('trialAt', 0),
                bindings=doc['bindings'], enabled=doc['enabled'], started=doc['started'],
                catalog=hub_sources.catalog(), setup=config['display']['setup'],
                ha=dict(available=app.paperboard.paired(), active=config['house']['paired'] or bool(ha['token']),
                        paired=config['house']['paired'], oauth=hub_auth.oauth(config), url=ha_url),
                github=dict(repo=next(iter(gh['repositories']), ''), signed=bool(gh['token']),
                            enabled=config['widgets']['github'], app=hub_git.enabled(), oauth=hub_git.oauth(config)),
                labels=config['house']['labels'], location=config['location'],
                direct=doc['direct'] or config['widgets']['bambu'],
                news=dict(**doc.get('news', news.DEFAULT), **live['series']['newsStatus'],
                          count=len(live['series']['news'])),
                readings=live)


def readings(app, config, doc):
    data = fresh(app.paperboard.cached('hub-live.json'), signature(config, doc))
    status = 'pending' if doc.get('news', {}).get('feeds') else 'disconnected'
    series = data.get('series', {})
    # Use the panel clock, even when the last sensor sample was delayed.
    local = time.localtime(time.time())
    return dict(ts=data['ts'], fields=data['fields'], providers=data['providers'],
                series=dict(news=series.get('news', []),
                            newsStatus=series.get('newsStatus', dict(state=status, ts=0))),
                panelTime=time.strftime('%H:%M', local), panelZone=time.strftime('%Z', local),
                frame=app.paperboard.cached('last.json'))


def _connection(app, old, doc, req):
    provider = req['provider']
    disconnect = req.get('disconnect') is True
    updated = copy.deepcopy(old)
    links = updated['integrations']
    widgets = updated['widgets']
    if provider == 'homeassistant':
        link = links['homeassistant']
        use_pair = not disconnect and req.get('paired') is True
        if use_pair and not app.paperboard.paired():
            raise InputError('This device has no existing Home Assistant sign-in.')
        updated['house']['paired'] = use_pair
        if disconnect or use_pair:
            link.update(base_url='', token='')
        else:
            url = hub_auth._origin(req['url'])
            token = req['token'].strip()
            if not re.fullmatch(r'[\w.-]{16,4096}', token):
                raise InputError('Use a dedicated long-lived access token.')
            link.update(base_url=url, token=token)
        if not disconnect:
            try:
                if not isinstance(app.paperboard.home_client(updated).get('/api/'), dict):
                    raise RuntimeError()
            except Exception:
                raise InputError('Could not verify Home Assistant. Check its address and sign-in.') from None
        else:
            widgets['homeassistant'] = False
    elif provider == 'github':
        gh = links['github']
        repo = re.sub(r'^https://github\.com/', '', req.get('repo','').strip()).rstrip('/').removesuffix('.git')
        if disconnect:
            gh.update(repositories=[], token='')
        else:
            if not re.fullmatch(r'[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}', repo) or repo.split('/')[1] in ('.', '..'):
                raise InputError('Enter a GitHub repository URL or owner/repository.')
            if not req.get('keep'):
                token = req.get('token','').strip()
                if token and not re.fullmatch('[A-Za-z0-9_]{16,512}', token):
                    raise InputError('Check your GitHub token.')
                gh['token'] = token
            try:
                live = hub_sources.test_github(repo, hub_git.resolve(updated)['integrations']['github']['token'])
            except Exception:
                raise InputError('Could not read the repository. Check its name, read permissions and GitHub rate limit.') from None
            if not live:
                raise InputError('No repository readings returned. Check access and retry.')
            gh['repositories'] = [repo] + [r for r in gh['repositories'][1:] if r != repo]
        widgets['github'] = not disconnect
    elif provider == 'bambu':
        if disconnect:
            links['bambu'].update(ip='', serial='', access_code='')
            widgets['bambu'] = False
        else:
            ip, serial, code = (req[k].strip() for k in ('ip', 'serial', 'access_code'))
            hub_sources.test_bambu(ip, serial, code)
            links['bambu'].update(ip=ip, serial=serial, access_code=code)
            widgets['bambu'] = False
        doc['direct'] = not disconnect
    elif provider == 'weather':
        lat, lon = req['lat'], req['lon']
        if any(type(x) not in (float, int) for x in (lat, lon)) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise InputError('Choose valid coordinates.')
        try:
            house_forecast.fetch(lat, lon)
        except Exception:
            raise InputError('Forecast unavailable. Check the location and retry.') from None
        updated['location'] = dict(lat=lat, lon=lon)
    else:
        raise InputError('Unknown integration.')
    return updated


def post(app, handler, route, req):
    def save_settings(c):
        app.cfg.save_config(app.DATA, c, app.DEFAULTS)
    args = handler, route, req, app.ACCESS, app.WRITE, app.config, app.revision, save_settings, app.restart
    if hub_auth.handle(*args) or hub_git.handle(*args):
        return
    action = route.removeprefix('/api/hub/')
    old = app.config()
    doc = load(app.DATA)
    original = digest(doc)
    def conflict():
        return handler.response(409, dict(error='Another window changed this device. Reload to see its settings.'))
    if action == 'preview':
        if not app.RENDER.acquire(timeout=4):
            return handler.response(429, dict(error='Display preview is busy. Retry in a moment.'))
        try:
            doc['project'] = ink_render.validate(req['project'])
            board = req['board']
            if board not in doc['project']['layouts']:
                raise InputError('Choose a dashboard.')
            snap = fresh(app.paperboard.cached('hub-live.json'), signature(old,doc))
            at=req.get('at')
            now=time.time()
            if type(at) is int and 0 <= at < 1440:
                from datetime import datetime
                now=datetime.fromtimestamp(now).replace(hour=at//60,minute=at%60).timestamp()
            _, image = render(doc, snap, now, board)
            buf = io.BytesIO()
            image.save(buf, format='PNG')
            return handler.response(200, buf.getvalue(), 'image/png')
        finally:
            app.RENDER.release()
    if req.get('revision') != app.revision(old) or req.get('version') != original:
        return conflict()
    if action in ('cameras', 'camera'):
        status, payload, mime = hub_camera.request(app, handler, old, action, req)
        # A still may take seconds. Reject it if the user signed out or the
        # connection changed while the request was in flight.
        if not handler.trusted():
            return handler.response(401, dict(error='Sign in first.'))
        if app.revision(app.config()) != req['revision'] or digest(load(app.DATA)) != original:
            return conflict()
        return handler.response(status, payload, mime)
    if action=='location':
        try:
            coords=app.paperboard.home_client(old).get('/api/config')
            return handler.response(200,{k:round(float(coords[name]),2) for k,name in
                                         (('lat','latitude'),('lon','longitude'))})
        except Exception:
            return handler.response(422,dict(error='Location unavailable. Choose your town or use your phone’s location.'))
    updated = old
    if action in ('discover', 'connect'):
        if not app.CHECK.acquire(blocking=False):
            return handler.response(429, dict(error='Wait for the previous connection check to finish.'))
        try:
            if action == 'discover':
                try:
                    results = hub_sources.discover(old)
                except Exception:
                    return handler.response(422, dict(error='No Home Assistant response. Reconnect the account or check its permissions.'))
                return handler.response(200, dict(sensors=results))
            updated = _connection(app, old, doc, req)
        finally:
            app.CHECK.release()
    elif action == 'news':
        subscription = news.validate(req.get('feeds'), req.get('topic', ''))
        if subscription['feeds']:
            doc['news'] = subscription
        else:
            doc.pop('news', None)
    elif action == 'bindings':
        doc['bindings'] = hub_sources.validate(req['bindings'])
        labels = req.get('labels', {})
        updated = copy.deepcopy(old)
        for key in ('p3c','a1','ev'):
            if key in labels:
                label = labels[key].strip()
                if not 1 <= len(label) <= 18 or not label.isprintable():
                    raise InputError('Use 1–18 characters for each device name.')
                updated['house']['labels'][key] = label
    elif action == 'apply':
        update_project(doc, req['project'])
        trial = req.get('trial') is True
        if trial and old['display']['setup']:
            raise InputError('Finish setup before starting a rotation test.')
        now = time.time()
        if trial and panel_sleep.scheduled(doc, now):
            raise InputError('The panel is scheduled to sleep. Change the sleep hours or wait until it wakes to test the rotation.')
        hub_trial.schedule(doc, trial, now)
        if old['display']['setup']:
            updated = copy.deepcopy(old)
            updated['display']['setup'] = False
    elif action == 'import':
        return handler.response(200, dict(project=ink_render.validate(req['project'])))
    elif action == 'classic':
        doc.pop('trialAt', None)
        doc['enabled'] = False
    else:
        return handler.response(404, {})
    with app.WRITE:
        if app.revision(app.config()) != req['revision'] or digest(load(app.DATA)) != original:
            return conflict()
        if original != digest(doc):
            save(app.DATA, doc)
        if updated != old:
            save_settings(updated)
            app.restart()
        elif action in ('bindings','connect','news'):
            app.CONTROL.mkdir(parents=True,exist_ok=True)
            (app.CONTROL / 'hub-refresh.request').touch()
        updated=app.config()
        doc=load(app.DATA)
    retired = hub_auth.retire(old, updated)
    hub_git.retire(old, updated)
    return handler.response(200, dict(**view(app, updated, doc), retired=retired))

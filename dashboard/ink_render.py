"""The visual editor's 24 × 8 grid, rendered locally on an ARMv6 Pi.

No browser or live account is needed to draw. Only the supplied sanitized hub
snapshot and the device clock can contribute values. The bundled asset archive
contains text-free artwork and icons from the visual editor.
"""
import base64
import calendar
import io
import json
import math
import re
import time
import zipfile
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from . import board_art

ASSETS = Path(__file__).resolve().parents[1] / "ink_assets"
CATALOG = json.loads((ASSETS / "catalog.json").read_text(encoding='utf8'))
_SLEEP_DEFAULTS = dict(sleepEnabled=False, sleepStart='23:00', sleepEnd='07:00')
_HHMM = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]')
THEMES = CATALOG['themes']
TEMPLATES = CATALOG['templates']
WIDTH, HEIGHT = 1360, 480
EMPTY = '—'
_BAD_NAMES = {'constructor', 'prototype', '__proto__'}
_COLORS = [255 * int(i > 135) for i in range(256)]
_HUB_ICONS = {
    'robotStatus':'vacuum','robotBattery':'battery','robotArea':'area','robotTime':'timer',
    'robotProgress':'gauge','robotFilter':'air-flow','robotBrush':'brush','robotError':'alert',
    'piCPU':'cpu','piRAM':'memory','piTemp':'thermometer','piUptime':'clock',
    'chargeState':'charger','commit':'commit','export':'solar',
}


def _check(ok, message="Check dashboard settings."):
    if not ok:
        raise ValueError(message)


def _number(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def _str(value, limit=64):
    return isinstance(value, str) and len(value) <= limit


def _id(value):
    return _str(value) and re.fullmatch('[a-zA-Z0-9_-]+',value) and value not in _BAD_NAMES


def _keep(obj, keys):
    return {k: obj[k] for k in keys if k in obj}


def _inspect(obj, depth=0):
    _check(depth <= 12)
    if isinstance(obj, dict):
        for key, item in obj.items():
            _check(_str(key, 100) and key not in _BAD_NAMES)
            _inspect(item, depth+1)
    elif isinstance(obj, list):
        for item in obj:
            _inspect(item, depth+1)
    elif isinstance(obj, str):
        _check(len(obj) <= 2_000_000 and not re.search(r'[\x00-\x1f\ud800-\udfff<>]', obj))
    elif obj is not None and type(obj) is not bool:
        _check(type(obj) in (float, int) and -1e12 <= obj <= 1e12)


def _photo(data):
    _check(_str(data, 2_000_000) and data.startswith('data:image/png;base64,'))
    try:
        img = Image.open(io.BytesIO(base64.b64decode(data.split(',', 1)[1], validate=True)),
                         formats=['PNG'])
        _check(img.width <= 1080 and img.height <= 640)
        return img.convert('1', dither=0)
    except (OSError, ValueError, Image.DecompressionBombError, OverflowError, SyntaxError):
        raise ValueError('Replace the invalid dashboard picture.') from None


def _photo_library(items, dt):
    """Resolve the opt-in album once per frame using the local calendar date."""
    library = {p['id']: p for p in items}
    daily = [p for p in items if p.get('album') is True]
    if daily:
        day = (dt.date() - datetime(1970, 1, 1).date()).days
        library['daily-album'] = daily[day % len(daily)]
    return library


def _style(style):
    _check(isinstance(style, dict))
    for k, hi in [('font', 6), ('body', 6), ('label', 6), ('weight', 900),
                  ('scale', 200), ('inset', 30), ('stroke', 10)]:
        if k in style:
            _check(_number(style[k], 0, hi))
    for key in ('horizontal', 'vertical', 'internal', 'border', 'mode', 'progress',
                'icons', 'headers', 'preset'):
        _check(_str(style.get(key, '')) and re.fullmatch('[A-Za-z0-9_-]*',style.get(key, '')))
    for key in ('custom','caps'):
        _check(type(style.get(key, False)) is bool)
    return _keep(style, (*THEMES['studio'], 'custom'))


def _tile(t, used):
    _check(isinstance(t, dict) and _str(t.get('kind')) and t['kind'] in CATALOG['widgets'],
           'Choose a supported widget.')
    _check(all(_number(t.get(k), lo, hi) for k, lo, hi in (
        ('x', 0, 21), ('y', 0, 6), ('w', 3, 24), ('h', 2, 8))))
    right, bottom = t['x']+t['w'], t['y']+t['h']
    _check(right <= 24 and bottom <= 8, 'Keep tiles inside the display.')
    area = {(x,y) for x in range(t['x'],right) for y in range(t['y'],bottom)}
    _check(not area.intersection(used), 'Move overlapping tiles before saving.')
    used.update(area)
    _check(_str(t.get('title',''), 40))
    clean = _keep(t, ('kind','x','y','w','h','title','icon','asset','cover','keepTile'))
    for key in ('icon','asset'):
        _check(t.get(key) in (None,'') or _id(t[key]))
    _check(all(type(t.get(k,False)) is bool for k in ('cover','keepTile')))
    r = t.get('readout')
    if r is None:
        return clean
    _check(isinstance(r, dict) and r.get('format') in ('grid', 'focus', 'list'))
    _check(isinstance(r.get('items'), list) and 1 <= len(r['items']) <= 8,
           'Choose one to eight readings per tile.')
    _check(_number(r.get('scale', 100), 25, 200) and _number(r.get('share', 35), 20, 60))
    _check(r.get('picture') in (None,'') or _id(r['picture']))
    _check(type(r.get('captions', True)) is bool)
    _check(r.get('art','smart') in ('smart','off','large') and
           r.get('position','before') in ('before','after','off'))
    for m in r['items']:
        _check(isinstance(m, dict) and _str(m.get('key')) and
               re.fullmatch('[a-zA-Z][a-zA-Z_0-9]{0,63}', m['key']) and m['key'] not in _BAD_NAMES)
        _check(_number(m.get('size', 100), 20, 250) and _str(m.get('label', '')))
        _check(m.get('icon') in (None,'') or _id(m['icon']))
    clean['readout'] = _keep(r, ('art','scale','share','format','captions','picture','position'))
    clean['readout']['items'] = [_keep(m, ('key','label','icon','size')) for m in r['items']]
    return clean


def validate(state):
    """Validate a complete editor document before storing it or rendering a draft."""
    _check(isinstance(state, dict))
    allowed = ('layouts', 'sets', 'activeSet', 'copies', 'appearances', 'boardLabels',
               'order', 'minutes', 'durations', 'displayAll', 'lastProfile', 'lastIndex',
               'favourites', 'photos', 'names', 'examples', 'folders')
    state = {k: state[k] for k in allowed if k in state}
    _inspect(state)
    layouts, profiles = state.get('layouts'), state.get('sets')
    # The editor restores every stock template, even for legacy projects at
    # the old 256-layout ceiling. Preserve space for all 237 user copies.
    _check(isinstance(layouts, dict) and 1 <= len(layouts) <= 237 + len(TEMPLATES) and
           isinstance(profiles, list) and 1 <= len(profiles) <= 64,
           'Save at least one dashboard in a profile.')
    _check(all(isinstance(state.get(k, {}), dict) for k in
               ('copies', 'appearances', 'displayAll', 'boardLabels', 'durations')))
    _check(all(_str(v) for v in state.get('boardLabels', {}).values()))
    _check(all(k in layouts for k in state.get('boardLabels',{})))
    state['layouts'] = {}
    for key, tiles in layouts.items():
        _check(re.fullmatch('[a-z0-9][a-z0-9_-]{0,63}', key))
        _check(isinstance(tiles, list) and 1 <= len(tiles) <= 32)
        used = set()
        state['layouts'][key] = [_tile(t, used) for t in tiles]
    for key, copy in state.get('copies', {}).items():
        _check(key in layouts and re.fullmatch('copy-[0-9]+-[0-9]+',key) and
               isinstance(copy, dict) and _str(copy.get('label')) and
               _str(copy.get('origin')) and copy['origin'] in TEMPLATES)
    state['copies'] = {k:_keep(copy,('origin','label')) for k,copy in state.get('copies',{}).items()}
    appearances = {}
    for key, sheet in state.get('appearances', {}).items():
        _check(_id(key) and isinstance(sheet, dict) and isinstance(sheet.get('parts', {}), dict))
        parts = sheet.get('parts', {})
        _check(all(re.fullmatch('[0-9]{1,2}',k) for k in parts))
        appearances[key] = dict(base=_style(sheet.get('base', {})),
                                parts={i:_style(part) for i,part in parts.items()})
        if 'independent' in sheet:
            _check(type(sheet['independent']) is bool)
            if sheet['independent']:
                appearances[key]['independent'] = True
    state['appearances'] = appearances
    ids, seen = set(), set()
    state['sets'] = []
    for p in profiles:
        _check(isinstance(p, dict) and _id(p.get('id')) and p['id'] not in ids
               and _str(p.get('label', '')))
        ids.add(p['id'])
        boards, order = p.get('boards'), p.get('order')
        _check(isinstance(boards, list) and isinstance(order, list) and order
               and all(_str(b) and b in layouts for b in boards+order)
               and len(set(boards)) == len(boards) and not seen.intersection(boards)
               and set(order).issubset(boards) and len(set(order)) == len(order),
               'Choose dashboards belonging to this profile for its rotation.')
        seen.update(boards)
        durations = p.get('durations', {})
        _check(isinstance(durations, dict) and _number(p.get('minutes'), 1, 1440) and
               all(_id(k) and _number(n, 1, 1440) for k,n in durations.items()),
               'Choose whole minutes from 1 to 1440.')
        clean = _keep(p, ('boards','id','label','durations','order','minutes'))
        if 'profileStyle' in p:
            clean['profileStyle'] = _style(p['profileStyle'])
        clean['lastKey'] = p.get('lastKey') if p.get('lastKey') in boards else order[0]
        clean['lastIndex'] = p.get('lastIndex') if _number(p.get('lastIndex'),0,31) else 0
        state['sets'].append(clean)
    _check(_str(state.get('activeSet')) and state['activeSet'] in ids,
           'Choose an active profile.')
    active = next(p for p in state['sets'] if p['id'] == state['activeSet'])
    state.update(order=active['order'], minutes=active['minutes'], durations=active.get('durations',{}),
                 lastProfile=active['lastKey'], lastIndex=active['lastIndex'])
    _check(isinstance(state.get('favourites', []), list))
    favourites = []
    for fav in state.get('favourites', []):
        _check(isinstance(fav,dict) and _str(fav.get('id')) and re.fullmatch('style-[0-9]+',fav['id'])
               and _str(fav.get('name')) and _id(fav.get('example')))
        favourites.append(dict(id=fav['id'], name=fav['name'], example=fav['example'],
                               style=_style(fav.get('style'))))
    state['favourites'] = favourites
    _check(isinstance(state.get('examples', []), list))
    examples = []
    for example in state.get('examples', []):
        _check(isinstance(example,dict) and isinstance(example.get('tile'),dict)
               and _str(example.get('label')) and _str(example.get('key'))
               and re.fullmatch('[a-z0-9_-]+',example['key']))
        tile = _tile({**example['tile'],'x':0,'y':0,'w':8,'h':4}, set())
        for key in ('x','y','w','h'):
            tile.pop(key)
        examples.append(dict(tile=tile,appearance=_style(example.get('appearance', {})),
                             key=example['key'],label=example['label'],group='Mine',user=True))
    state['examples'] = examples
    _check(isinstance(state.get('names',[]),list) and all(_str(v,40) for v in state.get('names',[])))
    _check(isinstance(state.get('folders',{}),dict))
    folders = {}
    for k,groups in state.get('folders',{}).items():
        _check(k in ('replace','picture','icon','label','example') and isinstance(groups,list))
        folders[k] = []
        for group in groups:
            _check(isinstance(group,dict) and _str(group.get('name')) and
                   isinstance(group.get('keys'),list) and all(_str(key) for key in group['keys']))
            folders[k].append(_keep(group,('keys','name')))
    state['folders'] = folders
    photos = []
    ids = set()
    _check(isinstance(state.get('photos', []), list) and len(state.get('photos', [])) <= 100)
    for photo in state.get('photos', []):
        _check(isinstance(photo, dict) and _str(photo.get('id')) and
               re.fullmatch('mine-[a-f0-9]+', photo['id']) and _str(photo.get('name','')))
        _check(photo['id'] not in ids, 'Duplicate photo identifier.')
        ids.add(photo['id'])
        _check(all(type(photo.get(k, False)) is bool for k in ('positive', 'album')),
               'Check the album and dark mode options for your photos.')
        _photo(photo.get('src'))
        photos.append(dict(id=photo['id'],src=photo['src'],group='Mine',
                           name=photo.get('name') or 'Picture',
                           **_keep(photo, ('positive', 'album'))))
    state['photos'] = photos
    defaults = {**_SLEEP_DEFAULTS, **CATALOG['display']}
    d = {**defaults, **state.get('displayAll', {})}
    _check(d['mode'] in ('paper', 'theme', 'night', 'schedule') and d['day'] in ('paper', 'theme'))
    _check(all(_str(d[k]) and _HHMM.fullmatch(d[k])
               for k in ('start', 'end')) and (d['mode'] != 'schedule' or d['start'] != d['end']))
    _check(type(d['sleepEnabled']) is bool, 'Choose whether the panel should sleep.')
    _check(all(_str(d[k]) and _HHMM.fullmatch(d[k]) for k in ('sleepStart','sleepEnd'))
           and d['sleepStart'] != d['sleepEnd'],
           'Choose different sleep and wake times using the 24-hour clock.')
    _check(all(_number(d[k], 30, 160) for k in ('values','labels','details','icons','art','meters')))
    _check(isinstance(d['content'], dict))
    _check(all(type(d[k]) is bool for k in ('localTime','showHints','autoPlay')))
    for key,choices in [('density','saved auto 2 4 6'),('layout','saved grid list focus'),
                        ('labels','saved show hide'), ('marks','saved smart large off'),
                        ('family','auto classic illustrated none'),('pair','saved before after off'),
                        ('share','saved 25 35 45 55')]:
        if key in d['content']:
            _check(str(d['content'][key]) in choices.split())
    state['displayAll'] = _keep(d,defaults)
    state['displayAll']['content'] = _keep(d['content'],CATALOG['display']['content'])
    return state


def select_board(state, now=None, start=0):
    """Minute-based cycle independent of the refresh interval of any provider."""
    profile = next(p for p in state['sets'] if p['id'] == state['activeSet'])
    durations = profile.get('durations', {})
    cycle = [(key, durations.get(key, profile['minutes'])) for key in profile['order']]
    elapsed = max(0, ((time.time() if now is None else now)-start)//60) % sum(n for _,n in cycle)
    for key, duration in cycle:
        if elapsed < duration:
            return key
        elapsed -= duration
    return cycle[0][0]


def _mode(display, dt):
    if display['mode'] != 'schedule':
        return display['mode']
    start, end, clock = display['start'], display['end'], dt.strftime('%H:%M')
    night = (clock >= start or clock < end) if start > end else start <= clock < end
    return 'night' if night else display['day']


def _dark(mode, idx):
    return mode == 'night' or (mode == 'lead' and not idx) or (mode == 'alternate' and idx % 2 == 1)


def _px(x):
    return round(x*WIDTH/24)


@lru_cache(maxsize=48)
def _font(face, weight, size):
    weight = 400 if weight < 550 else 600 if weight < 700 and face != 6 else 700
    if face:
        path = ASSETS / f'face-{face}-{weight}.ttf'
    else:
        path = ASSETS.parent / 'fnt' / ('Barlow-'+{400:'Medium',600:'SemiBold',700:'Bold'}[weight]+'.ttf')
    # Skip complex shaping for short numeric labels on the original Zero W.
    return ImageFont.truetype(str(path), size, layout_engine=0)


@lru_cache(maxsize=1)
def _archive():
    return zipfile.ZipFile(io.BytesIO((ASSETS/'art.zip').read_bytes()))


@lru_cache(maxsize=24)
def _art(name):
    try:
        im = Image.open(io.BytesIO(_archive().read(name+'.png')))
        im.load()
        return im
    except KeyError:
        return None


def _paste(image, img, x, y, w, h, fit='contain', pixel=False):
    if img is None or w <= 1 or h <= 1:
        return
    size = (round(w), round(h))
    filt = 0 if pixel else 2
    if not pixel:
        img = img.convert('L')
    if fit == 'cover':
        result = ImageOps.fit(img, size, method=filt)
    elif fit == 'stretch':
        result = img.resize(size, filt)
    else:
        scale = min(w/img.width,h/img.height)
        result = img.resize((max(1,round(img.width*scale)),max(1,round(img.height*scale))),filt)
    image.paste(result, (round(x+(w-result.width)/2), round(y+(h-result.height)/2)))


def _line(d, start, end, style, stroke=2, color=0):
    if style == 'none':
        return
    x,y = start
    length = round(max(end[0]-x, end[1]-y))
    if length < 3:
        return
    def pt(t, offset=0):
        return (round(x+t), round(y+offset)) if y == end[1] else (round(x+offset), round(y+t))
    def seg(a,b,z=0):
        d.line((pt(a,z),pt(b,z)), color, max(stroke,1))
    if style in ('diamond','branch','stars') and length >= 70:
        k = length/2
        if style == 'branch':
            seg(0,length)
            for i in range(-3,4):
                a = i*11+k
                d.polygon([pt(a-4),pt(a-2,-5),pt(a+7,-8),pt(a+3,-3)],color)
                d.polygon([pt(a+1),pt(a-3,5),pt(a-10,8),pt(a-7,3)],color)
        else:
            seg(0,k-12)
            seg(k+12,length)
            d.polygon([pt(k-7),pt(k,-8),pt(k+7),pt(k,8)],color)
            if style == 'stars':
                for a in (k-19,k+19):
                    d.line([pt(a,-4),pt(a,4)],color,stroke)
    elif style == 'double':
        seg(0,length,-stroke-1)
        seg(0,length,stroke+1)
    elif style == 'wave':
        d.line([pt(i,(stroke+2)*math.sin(i*math.pi/12)) for i in range(0,length,2)],color,stroke)
    elif style == 'slash':
        for a in range(5,length-5,stroke*2+6):
            d.line((pt(a-4,4),pt(a+4,-4)),color,stroke)
    elif style in ('dash','dots','dashdot'):
        step = 9 if style == 'dots' else 29 if style == 'dashdot' else 20
        for a in range(0,length,step):
            seg(a,min(a+(stroke if style=='dots' else 12),length))
            if style == 'dashdot' and a+20 < length:
                seg(a+18,a+20)
    else:
        seg(0,length)
        if style == 'ticks':
            for a in range(0,length,13):
                r = 5 if a%65==0 else 2
                d.line([pt(a,-r),pt(a,r)],color,stroke)


def _clock(dt):
    minute = dt.hour*60+dt.minute
    return {'time':dt.strftime('%H:%M'), 'date':f"{dt:%a} {dt.day} {dt:%b}",
            'dayPct':f'{minute*100//1440}%', 'untilMidnight':_duration(1440-minute),
            'week':dt.isocalendar()[1], 'year':dt.year, 'month':dt.strftime('%B'),
            'weekday':dt.strftime('%A'), 'dayCount':dt.timetuple().tm_yday}


def _duration(value):
    minutes = max(0,round(value))
    return f'{minutes//60}h {minutes%60:02d}m' if minutes>=60 else f'{minutes} min'


def _num(value):
    if type(value) in (int,float) and -1e12 < value < 1e12:
        return value
    return None


def _value(fields, key):
    item = fields.get(key, {})
    if item.get('state') != 'live':
        return None
    return item.get('value')


def _fmt(fields, key):
    v = _value(fields, key)
    if v is None or v == '':
        return EMPTY
    unit = fields[key].get('unit') or ''
    if isinstance(v, bool):
        names = ('Yes','No')
        if key in ('p1online','p2online'):
            names = ('Online','Offline')
        elif key in ('p1error','p2error'):
            names = ('Fault','None')
        elif key in ('motionUp','motionDown'):
            names = ('Motion','Clear')
        elif key == 'cable':
            names = ('Plugged in','Unplugged')
        elif key == 'door':
            names = ('Open','Closed')
        return names[not v]
    if _num(v) is not None:
        if key in ('sunrise','sunset'):
            return f'{int(v)//60:02d}:{int(v)%60:02d}'
        if unit=='min' or key in ('p1left','p2left','daylight','sunLeft','untilMidnight'):
            return _duration(v)
        if key in ('p1layer','p2layer'):
            total = _value(fields, key[:2]+'total')
            return str(int(v))+(f' / {int(total)}' if _num(total) is not None else '')
        if key in ('rate','grid','solar','peak','todayCost','hourCost','tvToday','serverToday'):
            v = f'{v:.2f}'
        elif key in ('living','bedroom','outside','workshop','gap','feels','meanTemp','daily',
                     'hottest','coldest','roomSpan','hourEstimate','hourGoal','rateRoom'):
            v = f'{v:.1f}'
        else:
            v = f'{v:.2f}'.rstrip('0').rstrip('.')
    if not unit:
        return str(v)
    return f'{v}{"" if unit.startswith(("%","°")) else " "}{unit}'


def _cells(w,h,n,layout):
    if n == 1:
        return [(0,0,w,h,False)]
    if layout == 'focus':
        side = w/h>1.38
        a,b = (w*.43,h) if side else (w,h*(.32 if n>5 else .415))
        x,y = (a,0) if side else (0,b)
        rest = _cells(w-x,h-y,n-1,'list' if n<=4 and side else 'grid')
        if all(k >= (22 if row else 33) and j>=49 for _,_,j,k,row in rest):
            return [(0,0,a,b,False)] + [(i+x,r+y,j,k,row) for i,r,j,k,row in rest]
        layout = 'grid'
    def score(cols):
        rows = math.ceil(n/cols)
        ratio = w*rows/(h*cols)
        target = 4.45 if layout == 'list' else 1.55
        return -abs(math.log(ratio/target)) - (cols*rows-n)*.43 - (cols-1)*(.42 if layout=='list' else 0)
    cols = max(range(1,n+1), key=score)
    height = h/math.ceil(n/cols)
    rects = []
    for i in range(n):
        width = w/min(cols,n-i//cols*cols)
        rects.append((i%cols*width,i//cols*height,width,height,layout=='list' and width/height>1.6))
    return rects


class _Tile:
    def __init__(self, spec, style, pref, data, dt, series, photos, width, height):
        self.t, self.s, self.pref = spec, style, pref
        self.k = spec['kind']
        self.data, self.dt, self.series, self.photos = data, dt, series, photos
        self.dark = False
        self.w, self.h = width,height
        self.im = Image.new('L', (width,height), 255)
        self.d = ImageDraw.Draw(self.im)
        self.alt = {} if spec.get('keepTile') else pref.get('content', {})
        self.icons = style['icons'] != 'off' and self.alt.get('family') != 'none'
        self.title = spec.get('title') or ''
        self.sun = self.n('sunrise'), self.n('sunset')
        minute = dt.hour*60+dt.minute
        rise, night = self.sun
        if rise is not None and night is not None and night != rise:
            day_span = (night-rise)%1440
            self.lit = (minute-rise)%1440 < day_span
            portion = (minute-rise)%1440/day_span if self.lit else (minute-night)%1440/(1440-day_span)
            self.sun_stage = max(0,min(6,round(6*portion)))
        else:
            self.lit = 6 <= dt.hour < 18
            self.sun_stage = round(((dt.hour-6)%12)/2)
        self.sky_icon = 'sun' if self.lit else 'moon'

    def v(self, key):
        return _fmt(self.data, key)

    def n(self, key):
        return _num(_value(self.data,key))

    def label(self, key):
        return self.data.get(key, {}).get('label') or CATALOG['labels'].get(key,[key])[0]

    def device(self, key):
        prefix = {'p1':'Printer 1','p2':'Printer 2','ev':'Vehicle'}[key]
        car = ('charge','range','cable','chargeState','chargePower','target','toTarget','fullRange')
        for field, item in self.data.items():
            if ((field in car if key=='ev' else field.startswith(key)) and item.get('device')
                    and item.get('provider') != 'derived'):
                return item['device']
        return prefix

    def note(self, *keys):
        return '  ·  '.join(x for x in map(self.v,keys) if x != EMPTY) or EMPTY

    def text(self, value, x, y, width, height, role='value', align='c', color=0, scale=1):
        """Fit by the actual ink bounds. Positions are fractions of this tile."""
        if value is None or value == '' or width <= .001 or height <= .001:
            return
        value = ' '.join(str(value).replace('₂','2').replace('−','-').split())[:110]
        if not value:
            return
        label = role in ('label','header')
        if label and self.s.get('caps'):
            value = value.upper()
        face = self.s['label' if label else 'body' if role=='body' else 'font']
        weight = 700 if role=='header' else 600 if label else 400 if role=='body' else self.s['weight']
        factor = self.pref['labels' if label else 'details' if role=='body' else 'values']/100
        if role == 'value':
            factor *= self.s['scale']/100
        width = max(1, round(width*self.w))
        height = max(1, round(height*self.h))
        font_size = max(6, min(520, round(height*1.16*scale*factor)))
        # Only measure a bounded size first, even for long device names in huge tiles.
        fs = min(85,font_size)
        for _ in range(4):
            font = _font(face, weight, fs)
            a,b,r,k = font.getbbox(value)
            w,h = r-a,k-b
            ideal = max(6,min(font_size,math.floor(fs*min(width/max(w,1),height/max(h,1)))))
            if fs == ideal or (fs <= ideal <= fs+2 and w<=width and h<=height):
                break
            fs = ideal
        if w>width+1:
            n = max(0, int((len(value)-1)*width/w)-1)
            value = value[:n]+'…'
            a,b,r,k = font.getbbox(value)
            w,h = r-a,k-b
        left = x*self.w-a - (0 if align=='l' else w if align=='r' else w/2)
        self.d.text((round(left),round(y*self.h-h/2-b)),value,fill=color,font=font)

    def pixel(self, value, x, y, width, height, color=0):
        letters = CATALOG['letters']
        value = str(value).upper()
        if not all(c in letters or c==' ' for c in value):
            self.text(value,x,y,width,height,color=color)
            return
        rows = Image.new('1',(max(1,len(value)*6-1),7),0)
        for i,c in enumerate(value):
            for j,mask in enumerate(letters.get(c, [])):
                for k in range(5):
                    if mask & (16>>k):
                        rows.putpixel((i*6+k,j),1)
        z = min(self.w*width/rows.width,self.h*height/7*self.pref['values']/100)
        out = rows.resize((max(1,round(rows.width*z)),max(1,round(min(z*8.5,self.h*height)))),0)
        pos = (round(self.w*x-out.width/2),round(self.h*y-out.height/2))
        self.im.paste(color, pos+(pos[0]+out.width,pos[1]+out.height), out)

    def icon(self, mark, x, y, width, height, color=0, forced=False):
        if (not forced and not self.icons) or not mark or mark=='none':
            return
        size = max(1, round(min(width*self.w,height*self.h)*min(1.20,self.pref['icons']/100)))
        if mark in ('vacuum','area','brush'):
            # Crisp, single-color pictograms for the cleaning-station dashboard.
            cx,cy = x*self.w,y*self.h
            pen = max(1,round(size*.068))
            def box(a,b,c,d):
                return (cx+size*a,cy+size*b,cx+size*c,cy+size*d)
            if mark=='vacuum':
                self.d.ellipse(box(-.422,-.422,.422,.422),outline=color,width=pen)
                self.d.ellipse(box(-.135,-.278,.135,-.008),outline=color,width=pen)
                self.d.line(box(-.245,.144,.245,.144),color,pen)
                self.d.line(box(.321,.284,.426,.385),color,pen)
                self.d.line(box(-.321,.284,-.426,.385),color,pen)
            elif mark=='area':
                self.d.rectangle(box(-.412,-.412,.412,.412),outline=color,width=pen)
                self.d.line(box(-.233,.236,.233,-.236),color,pen)
                self.d.line(box(-.233,.236,-.233,.042),color,pen)
                self.d.line(box(-.233,.236,-.040,.236),color,pen)
                self.d.line(box(.233,-.236,.233,-.042),color,pen)
                self.d.line(box(.233,-.236,.040,-.236),color,pen)
            else:
                self.d.rectangle(box(-.367,-.228,.367,.228),outline=color,width=pen)
                self.d.line(box(-.47,0,-.367,0),color,pen)
                self.d.line(box(.367,0,.47,0),color,pen)
                for z in (-.19,0,.19):
                    self.d.line(box(z-.096,.219,z+.096,-.219),color,pen)
            return
        if mark.startswith('ink-') and self.alt.get('family')=='classic':
            mark = mark[4:]
        aliases = {'temperature':'thermometer','power':'bolt','humidity':'droplet','air':'air-flow',
                   'link':'network','cost':'tag','filament':'spool','chip':'cpu','vacuum':'home'}
        img = _art('icon-'+mark) or _art('icon-'+aliases.get(mark,''))
        if img is None:
            return
        alpha = img.convert('L').resize((size,size), 2).point(lambda i:255-i)
        l,r = round(self.w*x-size/2),round(self.h*y-size/2)
        self.im.paste(color,(l,r,l+size,r+size),alpha)

    def strip(self, title, icon, note='', end=.18):
        s = self.s
        tag = self.s['headers']=='tag'
        if tag:
            self.d.rectangle((self.w*.025,self.h*.018,self.w*.975,self.h*(end-.018)),0)
        color = 255 if tag else 0
        size = min(end*.65*self.h,self.w*.123)
        chosen = self.t.get('icon') or icon
        want = chosen and chosen!='none' and self.icons
        if want:
            self.icon(chosen,.05+size/2/self.w,end*.5,size/self.w,end*.7,color)
        left = .052+(size+6)/self.w if want else .049
        self.text(self.title or title, left,end*.49,(.65 if note else .955)-left,end*.54,
                  'header','l',color)
        if note:
            self.text(note,.95,end*.50,.28,end*.46,'body','r',color)
        if not tag:
            self.rule(end,style='solid' if s['headers']=='underline' else s['internal'])

    def rule(self, y, x=.04, end=.96, style=None):
        _line(self.d,(self.w*x,self.h*y),(self.w*end,self.h*y),
              style or self.s['internal'],min(3,self.s['stroke']))

    def meter(self, value, x, y, width, height, design=None):
        if value is None:
            return
        pct = min(100,max(0,value))/100
        x,w = round(x*self.w),max(8,round(width*self.w))
        h = max(4,round(height*self.h*self.pref['meters']/100))
        y = round(y*self.h-h/2)
        design = design or self.s['progress']
        if design in ('dots','blocks'):
            count = max(2,min(25,w//10))
            for i in range(count):
                a,b = round(x+w*i/count), round(x+w*(i+1)/count)-2
                fill = 0 if i+.5<=pct*count else 255
                r = min((b-a)//2, h//2)
                if design=='blocks':
                    self.d.rectangle((a,y,b,y+h),fill,0,2)
                else:
                    cx,cy = (a+b)//2,y+h//2
                    self.d.ellipse((cx-r,cy-r,cx+r,cy+r),fill,0,2)
            return
        p = round(w*pct)
        if design == 'line':
            cy = y+h//2
            self.d.line((x,cy,x+w,cy),0,2)
            self.d.line((x,cy,x+p,cy),0,max(4,h//2))
            self.d.ellipse((x+p-5,cy-5,x+p+5,cy+5),0)
            return
        radius = h//2 if design=='capsule' else 0
        self.d.rounded_rectangle((x,y,x+w,y+h), radius, 255, 0, 2)
        if design == 'hatch':
            for j in range(0,p,6):
                self.d.line((x+j,y+h,x+min(p,j+h),y+max(0,j+h-p)),0,3)
        elif p:
            self.d.rounded_rectangle((x,y,x+p,y+h), radius, 0)

    def render_readings(self, spec):
        q = dict(spec)
        for key,name in [('layout','format'),('marks','art'),('pair','position'),('share','share')]:
            if self.alt.get(key,'saved')!='saved':
                q[name] = self.alt[key]
        captions = q.get('captions',True)
        if self.alt.get('labels','saved')!='saved':
            captions = self.alt['labels']=='show'
        w,h = self.w,self.h
        gap = max(3,round(min(w,h)*.036))
        left,top,rw,rh = 0,0,w,h
        picture = q.get('picture',self.t.get('asset'))
        if picture and q.get('position')!='off':
            side = w/h>=1.22
            share = max(20,min(60,int(q.get('share',35))))/100
            first = q.get('position')!='after'
            aw,ah = (round(w*share),h) if side else (w,round(h*share))
            self.picture(picture,0 if first else w-aw,0 if first else h-ah,aw,ah)
            if side:
                x = aw if first else w-aw
                _line(self.d,(x,gap),(x,h-gap),self.s['vertical'],self.s['stroke'])
                left,rw = (aw if first else 0),w-aw
            else:
                y = ah if first else h-ah
                _line(self.d,(gap,y),(w-gap,y),self.s['horizontal'],self.s['stroke'])
                top,rh = (ah if first else 0),h-ah
        items = q['items']
        keys = [m['key'] for m in items]
        header = self.title
        if not header:
            if all(k.startswith('p1') for k in keys):
                header = self.device('p1')
            elif all(k.startswith('p2') for k in keys):
                header = self.device('p2')
            elif all(k in ('range','charge','target','toTarget','cable','chargePower','fullRange') for k in keys):
                header = self.device('ev')
        left += gap
        top += gap
        rw,rh = rw-2*gap,rh-2*gap
        if header or (self.t.get('icon') and self.t['icon']!='none'):
            cap = min(rh*.21,max(20,min(53,rw*.15,rh*.16)))
            mark = self.t.get('icon')
            offset = cap*.86 if mark and mark!='none' and self.icons else 0
            if offset:
                self.icon(mark,(left+offset*.45)/w,(top+cap*.46)/h,offset*.8/w,cap*.8/h)
            self.text(header,(left+offset+4)/w,(top+cap*.48)/h,
                      (rw-offset-9)/w,cap*.62/h,'header','l')
            top += cap
            rh -= cap
            _line(self.d,(left,top),(left+rw,top),'solid',self.s['stroke'])
        layout = q.get('format','grid')
        for i,(x,y,a,b,row) in enumerate(_cells(rw,rh,len(items),layout)):
            m = items[i]
            key = m['key']
            label = m.get('label') or self.label(key)
            if key.startswith(('p1','p2')) and not m.get('label') and not header and len(items)>1:
                label = self.device(key[:2])+' · '+label
            mark = m.get('icon') or _HUB_ICONS.get(key) or CATALOG['labels'].get(key, ['','','activity'])[2]
            show = q.get('art')!='off' and self.icons and a>=101 and b>=40 and self.t.get('icon')!='none' and mark!='none'
            large = q.get('art')=='large' or len(items)==1 or (layout=='focus' and not i)
            multiplier = m.get('size',100)*q.get('scale',100)/10000
            l,t = left+x, top+y
            separator = self.s['internal']
            if x:
                _line(self.d,(l,t+3),(l,t+b-3),separator,self.s['stroke'])
            if y:
                _line(self.d,(l+3,t),(l+a-3,t),separator,self.s['stroke'])
            pad = min(19,a*.064,b*.09)
            l,t = l+pad,t+pad
            a,b = a-2*pad,b-2*pad
            if row:
                glyph = min(a*.10,b*.76) if show else 0
                if show:
                    self.icon(mark,(l+glyph/2)/w,(t+b/2)/h,glyph/w,glyph/h)
                if captions:
                    self.text(label,(l+glyph+3)/w,(t+b/2)/h,(a*.47-glyph-4)/w,b*.65/h,'label','l')
                self.text(self.v(key),(l+a)/w,(t+b/2)/h,(a*.5 if captions else a-glyph-3)/w,
                          b*.78/h,align='r',scale=multiplier)
            else:
                center = show and large
                if center:
                    side = a/b>1.35
                    size = min(a*(.27 if side else .68),b*(.74 if side else .42),158)
                    self.icon(mark,(l+(size if side else a)/2)/w,(t+(b if side else size)/2)/h,
                              size/w,size/h)
                    if side:
                        l,a = l+size+pad,a-size-pad
                    else:
                        t,b = t+size+pad*.4,b-size-pad*.4
                glyph = min(a*.20,b*.32,45) if show and not center else 0
                if glyph:
                    self.icon(mark,(l+glyph/2)/w,(t+b*.21)/h,glyph/w,glyph/h)
                align = 'c' if center else 'l'
                pos = (l+(a*.5 if center else 0))/w
                offset = glyph+min(8,a*.04) if glyph else 0
                if captions:
                    self.text(label,pos+offset/w,(t+b*.205)/h,(a-offset)/w,min(38,b*.30)/h,'label',align)
                self.text(self.v(key),pos,(t+b*(.68 if captions or glyph else .50))/h,a/w,
                          min(150,b*(.56 if captions or glyph else .85))/h,align=align,scale=multiplier)

    def photo_image(self, key):
        """Compensate only the photo for the theme inversion applied after drawing."""
        photo = self.photos.get(key)
        if not photo:
            return None
        img = _photo(photo['src'])
        return ImageOps.invert(img) if self.dark and photo.get('positive') else img

    def picture(self, key, x, y, w, h):
        img = self.photo_image(key)
        if img is None and key == 'daily-album':
            self.text('Add photos to Daily album', (x+w/2)/self.w, (y+h/2)/self.h,
                      .91*w/self.w, .13*h/self.h, 'label')
            return
        if img is None:
            img = _art('scene-'+str(key))
        factor = min(1,self.pref['art']/100)
        pad = min(w*.04,h*.05,16)
        a,b = (w-2*pad)*factor,(h-2*pad)*factor
        _paste(self.im,img,x+(w-a)/2,y+(h-b)/2,a,b,'cover' if self.t.get('cover') else 'contain')

    def illustration(self):
        mark = self.t.get('icon')
        caption = bool(self.title or (mark and mark!='none'))
        if self.k == 'picture':
            self.picture(self.t.get('asset'),0,0,self.w,self.h*(.79 if caption else 1))
            if caption:
                if mark:
                    self.icon(mark,.10 if self.title else .5,.87,.12,.13)
                self.text(self.title,.565 if mark else .5,.87,.78 if mark else .92,.14,'header')
        elif self.k == 'symbol' or (mark and mark!='none'):
            self.icon(mark or 'star',.5,.36 if self.title else .50,.85,.56 if self.title else .85,
                      forced=True)
            self.text(self.title,.5,.815,.91,.215,'header')
        else:
            self.text(self.title or 'Name',.5,.50,.9,.72)

    def clock(self):
        w,h,t,v = self.w,self.h,self.text,self.v
        day = f'{self.dt:%A} {self.dt.day} {self.dt:%B}'
        tm = v('time')
        if self.k == 'date':
            t(self.title or day,.03,.5,.68,.58,'header','l')
            t(tm,.97,.5,.22,.50,align='r')
        elif self.k == 'night':
            t(self.title or day,.045,.12,.91,.103,'header','l')
            t(tm,.5,.48,.89,.46)
            self.rule(.79)
            t(self.label('bedroom'),.045,.90,.47,.10,'label','l')
            t(v('bedroom'),.955,.90,.41,.11,align='r')
        elif self.k == 'calendar-month' and w>=230 and h>=235:
            self.strip(self.dt.strftime('%B'),'calendar',v('year'),.15)
            weeks = calendar.Calendar().monthdayscalendar(self.dt.year,self.dt.month)
            for i,label in enumerate('MTWTFSS'):
                t(label,(i+.5)/7,.21,.12,.069,'label')
                for j,week in enumerate(weeks):
                    day = week[i]
                    if not day:
                        continue
                    cx,cy = (i+.5)/7, .28+.70*(j+.5)/len(weeks)
                    if day == self.dt.day:
                        r = min(w/15,h*.346/len(weeks))
                        self.d.ellipse((w*cx-r,h*cy-r,w*cx+r,h*cy+r),0)
                    t(day,cx,cy,.104,.41/len(weeks),'label',color=255 if day==self.dt.day else 0)
        elif self.k == 'day-progress':
            self.strip('Today',self.sky_icon,v('date'),.28)
            t(tm,.05,.54,.43,.34,align='l')
            t(v('dayPct')+' of day',.95,.54,.458,.17,'body','r')
            self.meter((self.dt.hour*60+self.dt.minute)/14.4,.05,.833,.9,.10)
        elif self.k == 'clock' and h>=230:
            r = min(w*.403,h*.304)
            cx,cy = w/2,h*.333
            def pt(turn,radius):
                return (cx+math.sin(turn*math.tau)*radius,cy-math.cos(turn*math.tau)*radius)
            for i in range(60):
                self.d.line((pt(i/60,r),pt(i/60,r*(.82 if i%5==0 else .92))),
                            0, max(1, round(r*(.027 if i%5==0 else .013))))
            for theta,length,stroke in [((self.dt.hour+self.dt.minute/60)/12,.52,.07),
                                        (self.dt.minute/60,.79,.044)]:
                self.d.line(((cx,cy),pt(theta,r*length)),0,max(2,round(r*stroke)))
            self.d.ellipse((cx-r*.045,cy-r*.045,cx+r*.045,cy+r*.045),255,0,3)
            # Keep the sun or moon between hour and minute hands at all times.
            turns = ((self.dt.hour+self.dt.minute/60)/12,self.dt.minute/60)
            def clearance(turn):
                return min(abs((turn-a+.5)%1-.5) for a in turns)
            angle = next(a for a in (.5,0,.25,.75) if clearance(a)>.085)
            ix,iy = pt(angle,.53*r)
            self.icon(self.t.get('icon') or self.sky_icon,ix/w,iy/h,r*.38/w,r*.38/h)
            t(tm,.5,.766,.89,.20)
            t(self.title or v('date'),.5,.927,.87,.078,'label')
        else:
            t(tm,.5,.385,.91,.54)
            t(self.title or v('date'),.5,.808,.90,.185,'label')

    def climate(self):
        t,v,k,w,h = self.text,self.v,self.k,self.w,self.h
        if k=='grove' and 1.14<=w/h<=2.9 and h>=180:
            keys = ('living','bedroom','outside','workshop')
            for i,key in enumerate(keys):
                value = self.n(key)
                level = 0 if value is None else sum(value>=a for a in (7,16,25))
                x,y = i%2*400,i//2*240
                pic = _art('grove-'+str(level)).crop((x,y,x+400,y+240))
                l,r = i%2*round(w/2),i//2*round(h/2)
                _paste(self.im,pic,l,r,w/2,h/2,'stretch')
                cx,cy = (.148 if i%2==0 else .851), (.158 if i<2 else .715)
                t(self.label(key),cx,cy-.065,.259,.064,'label')
                t(v(key),cx,cy+.035,.266,.113)
        elif k=='grove':
            self.read('living bedroom outside workshop')
        elif k in ('lounge','sleep','studio-room'):
            key,aux = {'lounge':('living','indoorRH'),'sleep':('bedroom','bedRH'),
                       'studio-room':('workshop','living')}[k]
            if h>185 and w/h<1.4:
                _paste(self.im,_art(k),0,0,w,h,'stretch')
                t(self.title or self.label(key),.5,.31,.89,.09,'label')
                t(v(key),.5,.46,.91,.155)
                msg = EMPTY
                if key == 'workshop':
                    if self.n(key) is not None and self.n(aux) is not None:
                        msg = f"{self.n(key)-self.n(aux):+.1f}° vs. living"
                elif v(aux)!=EMPTY:
                    msg = v(aux)+' humidity'
                t(msg,.5,.59,.91,.075,'body')
            else:
                self.read(key+' '+aux)
        elif k=='climate-air':
            for i,(key,title,mark) in enumerate([('co2','Indoor CO2','air-flow'),
                                                 ('outside','Outside','thermometer'),
                                                 ('gap','Living vs. outside','home')]):
                y = (i+.5)/3
                side = self.icons and w>240 and h>210
                if side:
                    self.icon(mark,.185,y,.26,.19)
                x = .647 if side else .5
                t(title,x,y-.052,.60 if side else .90,.070,'label')
                t(v(key),x,y+.045,.64 if side else .91,.113)
                if i<2:
                    self.rule((i+1)/3)
        elif k.startswith('leaf-'):
            gap = self.n('gap')
            if k=='leaf-time':
                title,val,note = ('Daylight' if self.lit else 'Night'),v('time'),v('date')
            elif k=='leaf-air':
                title,val,note = 'Indoor CO2',v('co2'),v('indoorRH')
                if note!=EMPTY:
                    note += ' humidity'
            elif k=='leaf-grid':
                title,val,note = 'Grid import',v('grid'),v('daily')
                if note!=EMPTY:
                    note += ' today'
            else:
                title,val = 'Living vs. outside', v('gap')
                note = EMPTY if gap is None else 'Same temperature' if abs(gap)<.05 else (
                    'Warmer inside' if gap>0 else 'Cooler inside')
            if self.icons and self.t.get('icon')!='none':
                if k=='leaf-time' or self.t.get('icon'):
                    self.icon(self.t.get('icon') or self.sky_icon,.50,.145,.18,.18)
                else:
                    _paste(self.im,_art(k),0,0,w,h*.246)
            t(self.title or title,.5,.315,.92,.131,'label')
            t(val,.5,.565,.91,.25)
            if note!=EMPTY:
                t(note,.5,.837,.92,.14,'body')
        else:
            key = {'room':'living','sensor':'workshop','grid':'grid','air':'co2',
                   'temperature-gap':'gap','range':'range'}[k]
            self.strip(self.label(key),CATALOG['widgets'][k]['icon'],end=.324)
            t(v(key),.05,.647,.90,.41,align='l')

    def sky(self):
        t,v,w,h = self.text,self.v,self.w,self.h
        landscape = _art(f'sky-{int(not self.lit)}-{self.sun_stage}')
        if None in self.sun:
            # A local clock is useful even before the weather account is set up.
            t(v('time'),.5,.24,.856,.293)
            t(self.title or f'{self.dt:%A} {self.dt.day} {self.dt:%B}',.5,.468,.88,.099,'label')
            _paste(self.im,landscape,0,h*.555,w,h*.41)
            return
        if w<404 and h>=240:
            t(v('time'),.5,.139,.85,.205)
            t(self.title or v('date'),.50,.289,.76,.086,'body')
            _paste(self.im,landscape,0,h*.337,w,h*.393)
            for x,key in ((.252,'sunrise'),(.748,'sunset')):
                self.icon(key,x-.142,.806,.116,.085)
                t(v(key),x+.062,.806,.281,.091)
            if v('sunLeft') != EMPTY:
                t(('Sunset' if self.lit else 'Sunrise')+' in '+v('sunLeft'),.5,.925,.88,.067,'label')
            return
        _paste(self.im,landscape,0,h*.312,w,h*.54,'stretch')
        t(v('time'),.50,.129,.43,.185)
        t(self.title or v('date'),.50,.262,.43,.089,'body')
        for x,key in ((.14,'sunrise'),(.86,'sunset')):
            self.icon(key,x,.083,.16,.115)
            t(self.label(key),x,.177,.215,.077,'label')
            t(v(key),x,.264,.214,.093)
        left = v('sunLeft')
        duration = v('daylight')
        if duration!=EMPTY:
            t('Daylight '+duration,.055,.914,.371,.076,'body','l')
        if left!=EMPTY:
            t(('Sunset' if self.lit else 'Sunrise')+' in '+left,.945,.914,.458,.076,'label','r')

    def orbit(self):
        t,v,w,h = self.text,self.v,self.w,self.h
        if w>=388 and h>=215 and 1.07<=w/h<=2.44:
            u = min(w/810,h/472)
            x0,y0 = (w-u*810)*.15,h/2-236*u
            _paste(self.im,_art('orbit-'+str(int(not self.lit))),x0,y0,520*u,472*u,'stretch')
            for i,(key,a,b,y1,y2) in enumerate([('charge',232,209,-148,190),
                                                 ('p1pct',148,129,0,43),
                                                 ('p2pct',190,169,148,-103)]):
                value = self.n(key)
                if value is None:
                    continue
                start = math.asin(y1/b)
                advance = (math.asin(y2/b)-start+(-math.tau if i!=2 else math.tau))*min(1,max(0,value/100))
                path = [(x0+u*(256+a*math.cos(start+advance*j/96)),
                         y0+u*(236+b*math.sin(start+advance*j/96))) for j in range(97)]
                self.d.line(path,0,max(1,round(u*4)))
                cx,cy = path[-1]
                r = 17*u
                self.d.ellipse((cx-r,cy-r,cx+r,cy+r),255,0,max(1,round(u*2)))
                self.icon('car' if i==0 else 'printer',cx/w,cy/h,r*1.52/w,r*1.52/h)
            x = (x0+531*u)/w
        else:
            x = .045
        for i,group in enumerate(['ev','p1','p2']):
            cy,room = .5+(i-1)*.312,.97-x
            pct = group+'pct' if i else 'charge'
            main = v(group+'left') if i else v('range')
            if i and (main == EMPTY or self.n(pct)==100):
                main = v(group+'status')
            note = self.note(group+'layer',group+'bed') if i else self.note('cable','target')
            t(self.device(group),x,cy-.091,room*.66,.064,'header','l')
            t(v(pct),.97,cy-.091,room*.30,.069,align='r')
            t(main,x,cy,room,.10,align='l')
            if note!=EMPTY:
                t(note,x,cy+.09,room,.058,'body','l')
            if i<2:
                self.rule(cy+.155,x,.97,'solid')

    def arcade(self):
        t,v,h,w = self.text,self.v,self.h,self.w
        for i,key in enumerate(('p1','p2')):
            pct = self.n(key+'pct')
            y = i*.5
            wide = w>=470 and h>=200
            self.pixel(self.device(key),.18 if wide else .29,y+.095,.315 if wide else .51,.111)
            self.pixel(v(key+'pct'),.886 if wide else .788,y+.095,.211 if wide else .34,.137)
            if wide:
                for j,(tag,field) in enumerate([('Layer','layer'),('Bed','bed'),('Finish','finish')]):
                    x = .414+.145*j
                    t(tag,x,y+.057,.135,.042,'header')
                    t(v(key+field),x,y+.124,.137,.057,'label')
            track = _art('course-'+str(i)).copy()
            if pct is not None:
                px = 12+round(278*min(1,max(0,pct/100)))
                d = ImageDraw.Draw(track)
                if px>12:
                    d.rectangle((12,45,px,49),255)
                bot = CATALOG['sprites'][2 if i and pct>=100 else i]
                for halo in (True,False):
                    for row,line in enumerate(bot):
                        for col,c in enumerate(line):
                            if c=='.':
                                continue
                            x,z = px+col-len(line)//2,40-len(bot)+row
                            if halo:
                                d.rectangle((x-2,z-2,x+2,z+2),0 if i else 255)
                            else:
                                d.point((x,z),255 if (c=='#')==bool(i) else 0)
            _paste(self.im,track,w*.018,h*(y+.176),w*.964,h*.302,'stretch',True)
        self.rule(.50,.018,.982,'solid')

    def game(self):
        t,v,k,w,h = self.text,self.v,self.k,self.w,self.h
        if k=='pixel-village':
            wet = (self.n('rain') or 0)>=70
            pic = _art(f'town-{int(not self.lit)}-{self.sun_stage}-{int(wet)}')
            _paste(self.im,pic,w*.014,h*.025,w*.972,h*.677,'stretch',True)
            self.pixel('RH '+v('indoorRH'),.16,.103,.142,.060,255)
            for i,key in enumerate(('outside','living','bedroom','workshop')):
                x = .125+i*.25
                t(self.label(key),x,.778,.225,.080,'label')
                self.pixel(v(key),x,.903,.212,.122)
                if i:
                    self.d.line((w*i/4,h*.73,w*i/4,h*.968),0,2)
            return
        title,mark,value,detail = {
            'game-car':(self.device('ev'),'pixel-heart','charge',v('range')),
            'game-clock':('Local time','clock','time',self.label('workshop')+'  '+v('workshop')),
            'game-weather':(v('weather'),self.weather_mark(),'time',self.note('rain','wind')),
            'game-power':('Grid import','bolt','grid',v('hourCost'))
        }[k]
        self.icon(self.t.get('icon') or mark,.12,.212,.147,.22)
        self.pixel(self.title or title,.548,.212,.66,.165)
        self.pixel(v(value),.5,.534,.85,.34)
        if k=='game-car':
            self.meter(self.n('charge'),.105,.766,.79,.049)
        t(detail,.5,.883,.915,.123,'body')

    def weather_mark(self):
        text = self.v('weather').lower()
        if 'snow' in text:
            return 'snow'
        if any(s in text for s in ('rain','drizzle','shower')):
            return 'rain'
        if 'cloud' in text or 'overcast' in text or text == EMPTY:
            return 'cloud'
        return self.sky_icon

    def weather(self):
        t,v = self.text,self.v
        if all(v(k)==EMPTY for k in ('outside','weather','wind')):
            self.strip('Weather','cloud',end=.27)
            t('No forecast',.50,.608,.86,.18,'label')
            return
        if self.w < self.h*1.14:
            self.strip('Local forecast' if self.k=='weather' else 'Before leaving','',end=.18)
            self.icon(self.t.get('icon') or self.weather_mark(),.5,.357,.61,.31)
            t(v('outside'),.5,.615,.89,.184)
            t(v('weather'),.5,.79,.90,.096,'label')
            t(v('wind' if self.k=='weather' else 'range'),.5,.911,.86,.092,'body')
        else:
            self.icon(self.t.get('icon') or self.weather_mark(),.20,.493,.327,.68)
            detail = self.title or self.note('weather','wind')
            t(v('outside'),.666,.367 if detail!=EMPTY else .51,.545,.411)
            if detail!=EMPTY:
                t(detail,.655,.778,.589,.17,'body')

    def device_panel(self):
        t,v,k = self.text,self.v,self.k
        printer = k in ('printer1','printer2')
        group = 'p'+k[-1] if printer else 'ev'
        key = group+'pct' if printer else 'charge'
        pct = self.n(key)
        big = printer and self.w>=460 and self.h>=264
        value = v(key)
        if printer and (value==EMPTY or pct==100) and v(group+'status')!=EMPTY:
            value = v(group+'status')
        name = self.device(group)
        if big:
            art = board_art.Sketch(self.d,(self.w*.036,self.h*.075,self.w*.266,self.h*.53),(172,190))
            board_art.drawprinter(art,0,0,int(group[1])-1)
            t(self.title or name,.345,.153,.59,.118,'header','l')
            t(value,.343,.395,.349,.269,align='l')
            if v(group+'left')!=EMPTY and pct!=100:
                t(v(group+'left'),.958,.40,.231,.120,align='r')
            self.meter(pct,.345,.63,.611,.069)
            details = [(field.title(),v(group+field)) for field in ('layer','bed','finish','nozzle','online')
                       if v(group+field)!=EMPTY][:3]
            if details:
                self.rule(.736)
            for j,(field,reading) in enumerate(details):
                x = .048+j*.945/len(details)
                t(field,x,.82,.278,.059,'label','l')
                t(reading,x,.917,.279,.084,align='l')
        else:
            self.strip(name,'printer' if printer else 'car',end=.245)
            if printer:
                detail = self.note(group+'layer',group+'bed') if pct==100 else self.note(group+'left',group+'bed')
            else:
                detail = self.note('range','cable')
            if value==EMPTY and detail!=EMPTY:
                value,detail = detail,EMPTY
            t(value,.05,.453 if pct is not None or detail!=EMPTY else .6,.905,.269,align='l')
            self.meter(pct,.05,.69 if detail!=EMPTY else .793,.90,.084)
            if detail!=EMPTY:
                t(detail,.05,.875,.89,.104,'body','l')

    def vehicle(self):
        t,v,k = self.text,self.v,self.k
        if k=='car':
            self.strip(self.device('ev'),'',end=.194)
            board_art.vehicle(board_art.Sketch(self.d,(self.w*.045,self.h*.23,self.w*.91,self.h*.48),
                                               (525,210)),0,0)
            self.rule(.754)
            t(v('cable'),.056,.882,.52,.103,'label','l')
            t(v('chargePower'),.945,.882,.371,.099,'body','r')
        elif k in ('charge-ring','grid-dial'):
            key = 'charge' if k=='charge-ring' else 'grid'
            self.strip(self.label(key),'car' if key=='charge' else 'bolt')
            r = min(self.w*.408,self.h*.395)
            x,y = self.w/2,self.h*.591
            box = (x-r,y-r,x+r,y+r)
            self.d.arc(box,145,395,0,2)
            pct = self.n(key)
            if pct is not None and key=='grid':
                ceiling = self.n('peak') or self.n('hourGoal')
                pct = pct/ceiling*100 if ceiling and ceiling>0 else None
            if pct is not None and pct>0:
                self.d.arc(box,145,145+min(100,pct)*2.5,0,max(2,round(r*.102)))
            t(v(key),.5,.585,.643,.175)
            t(v('peak' if key=='grid' else 'range'),.5,.812,.553,.078,'body')
        else:
            self.strip('Charge','battery',v('time'),.266)
            t(v('charge'),.044,.499,.478,.367,align='l')
            t(v('range'),.956,.424,.386,.235,align='r')
            t('Estimated range',.956,.651,.39,.098,'label','r')
            self.meter(self.n('charge'),.045,.844,.907,.149)

    def read(self, keys, fmt='grid'):
        self.render_readings({'items':[{'key':k} for k in keys.split()], 'format':fmt})

    def ledger(self):
        title,keys = {
            'lights':('At home','lightsOn door luxUp luxDown'),
            'appliances':('Appliances','fridgeGoal freezerGoal washLast deskPrinter'),
            'plug-bank':('Smart plugs','tvNow serverNow tvToday serverToday'),
            'meter-card':('Power budget','daily todayCost monthEnergy monthCost'),
            'code':('Development','prs issues shortUse weeklyUse'),
            'network':('Network','internet dns ha router'),
            'rooms':('Room temperatures','living bedroom outside workshop'),
        }[self.k]
        self.strip(title,CATALOG['widgets'][self.k]['icon'],end=.17)
        for j,key in enumerate(keys.split()):
            y = .17+j*.203
            self.text(self.label(key),.05,y+.060,.9,.065,'label','l')
            self.text(self.v(key),.05,y+.146,.9,.092,align='l')
            if j<3:
                self.rule(y+.205)

    def power(self):
        t,v = self.text,self.v
        if self.k=='energy':
            self.strip('Grid import','bolt',v('time'),end=.20)
            t(v('grid'),.5,.395,.87,.235)
            self.rule(.565)
            for i,key in enumerate(('daily','rate')):
                y = .666+i*.191
                t(self.label(key),.05,y,.45,.074,'label','l')
                t(v(key),.95,y,.43,.081,align='r')
            self.rule(.769)
        else:
            self.strip('This hour','',self.dt.strftime('%H:00')+' - '+
                       (self.dt+timedelta(hours=1)).strftime('%H:00'),.207)
            t('Forecast',.05,.356,.219,.086,'label','l')
            t(v('hourEstimate'),.5,.358,.428,.165)
            t(v('targetPct'),.95,.356,.203,.101,align='r')
            pct = self.n('targetPct')
            if pct is not None:
                scale = max(120,pct)
                self.meter(100*pct/scale,.05,.61,.9,.143,'solid')
                x = .05+.9*100/scale
                self.d.line((x*self.w,self.h*.499,x*self.w,self.h*.711),0,4)
            t('Target  '+v('hourGoal'),.95,.755,.831,.066,'body','r')
            t('Forecast margin',.05,.897,.531,.094,'label','l')
            t(v('rateRoom'),.95,.897,.358,.108,align='r')

    def chart(self):
        prices = self.k=='prices'
        t,v,w,h = self.text,self.v,self.w,self.h
        n = 12 if prices else 8
        data = self.series.get('prices' if prices else 'hourly',[])
        rows = [r for r in data if _num(r.get('ts')) is not None and
                r['ts']>=self.dt.timestamp()-3600 and
                _num(r.get('value' if prices else 'temp')) is not None][:n]
        title = 'Hourly price' if prices else ('Hourly forecast' if not rows else f'Next {len(rows)} hours')
        self.strip(title,'chart' if prices else '',(self.data.get('rate',{}).get('unit') or '') if prices else v('time'))
        if not rows:
            t('Waiting for prices' if prices else 'Waiting for forecast',.5,.46,.82,.116,'label')
            t(v('rate' if prices else 'outside'),.5,.72,.78,.18)
            return
        if w < 530:
            rows = rows[:max(3,int(w/62))]
        values = [r['value' if prices else 'temp'] for r in rows]
        lo,hi = min(values),max(values)
        cell = .92/len(rows)
        xy = []
        for i,(row,value) in enumerate(zip(rows,values)):
            x = .04+cell*(i+.5)
            ts = datetime.fromtimestamp(row['ts'])
            if prices:
                floor,span = min(0,lo),max(0,hi)-min(0,lo) or 1
                y,zero = .686-(value-floor)/span*.363,.686+floor/span*.363
                l,r = (x-cell*.36)*w,(x+cell*.36)*w
                self.d.rectangle((l,min(y,zero)*h,r,max(y,zero)*h),
                                 0 if value==lo else 255,0,2)
                t(f'{value:.2f}',x,y-.058 if value>=0 else y+.043,cell*.96,.061,'body')
                t(f'{ts:%H}',x,.788,cell*.94,.066,'label')
            else:
                y = .413-(value-lo)/(hi-lo or 1)*.12
                xy.append((x*w,y*h))
                t(f'{value:.1f}°',x,y-.064,cell*.91,.061,'label')
                code = row.get('code') or 0
                icon = 'storm' if code>=95 else 'snow' if 71<=code<=77 else 'rain' if code>=51 else (
                    'cloud' if code>=2 else 'sun' if 6<=ts.hour<18 else 'moon')
                self.icon(icon,x,.583,cell*.76,.151)
                t(f'{ts:%H:%M}',x,.737,cell*.88,.061,'label')
                rain = _num(row.get('rain'))
                self.meter(rain,x-cell*.325,.849,cell*.65,.033,'solid')
                t(EMPTY if rain is None else f'{rain:g}%',x,.932,cell*.93,.051,'body')
        if prices:
            self.rule(.85)
            low = datetime.fromtimestamp(rows[values.index(lo)]['ts'])
            t(f'Lowest shown   {low:%a %H:%M}',.05,.926,.575,.071,'label','l')
            t(f"{lo:.2f} {self.data.get('rate',{}).get('unit','')}",.95,.926,.322,.077,align='r')
        elif len(xy)>1:
            self.d.line(xy,0,3)
            for x,y in xy:
                self.d.ellipse((x-5,y-5,x+5,y+5),255,0,2)

    def queue(self):
        t,v = self.text,self.v
        self.strip('Open work','branch',v('branch'),.23)
        for i,(label,key) in enumerate([('Open PRs','prs'),('Reviews','reviews'),('Issues','issues')]):
            x = (i+.5)/3
            t(v(key),x,.421,.286,.254)
            t(label,x,.611,.288,.10,'label')
        self.rule(.712)
        t('Build  '+v('build'),.05,.85,.591,.114,'header','l')
        t(v('buildTime'),.95,.85,.267,.101,'body','r')

    def github(self):
        t,v,w,h = self.text,self.v,self.w,self.h
        pipeline = self.k=='pipeline'
        self.strip('git log  --since=7d' if pipeline else v('repo'),
                   'terminal' if pipeline else 'branch',v('time'))
        rows = [row for row in self.series.get('commits',[])
                if _num(row.get('ts')) is not None and _num(row.get('value')) is not None]
        if not rows:
            t('Latest commit',.05,.313,.89,.085,'label','l')
            t(v('commit'),.05,.503,.899,.133,align='l')
            self.rule(.658)
            for i,key in enumerate(('branch','prs','issues')):
                x = (i+.5)/3
                t(('Branch','Open PRs','Issues')[i],x,.751,.281,.071,'label')
                t(v(key),x,.887,.278,.117)
            return
        if pipeline:
            rows = rows[-7:]
            total = str(sum(r['value'] for r in rows)) if len(rows)==7 else EMPTY
            t(total+' commits',.05,.32,.581,.154,align='l')
            t('Streak '+v('streak'),.95,.323,.277,.077,'body','r')
            peak = max(1,max(r['value'] for r in rows))
            self.rule(.838,style='solid')
            for i,row in enumerate(rows):
                x = .04+.92*(i+.5)/len(rows)
                y = .837-.30*row['value']/peak
                self.d.rectangle(((x-.045)*w,y*h,(x+.045)*w,.837*h),
                                 0 if i==len(rows)-1 else 255,0,2)
                if i!=len(rows)-1:
                    for k in range(round(y*h),round(.837*h)-1,7):
                        self.d.line(((x-.045)*w,k,(x+.045)*w,k),0,2)
                t(row['value'],x,y-.052,.112,.065,'label')
                t(datetime.fromtimestamp(row['ts'],timezone.utc).strftime('%a'),x,.924,.112,.064,'body')
        else:
            t('Commits',.182,.312,.282,.086,'label')
            t(v('commitTotal'),.182,.502,.268,.253)
            t('13 weeks',.182,.691,.272,.069,'body')
            start = datetime.fromtimestamp(rows[-1]['ts'],timezone.utc).date()
            start -= timedelta(days=start.weekday()+84)
            side = min(w*.6/13,h*.48/7)
            for i,day in enumerate('MTWTFSS'):
                t(day,.358,.27+(i+.5)*side/h,.035,side*.72/h,'body')
            for row in rows:
                dt = datetime.fromtimestamp(row['ts'],timezone.utc).date()
                since = (dt-start).days
                if not 0<=since<91:
                    continue
                x,y = w*.39+since//7*side,h*.27+since%7*side
                value = row['value']
                self.d.rectangle((x,y,x+side*.87,y+side*.87),0 if value>=6 else 255,0,1)
                if 0<value<3:
                    self.d.ellipse((x+side*.30,y+side*.30,x+side*.58,y+side*.58),0)
                elif 3<=value<6:
                    for p in range(3,int(side*.85),4):
                        self.d.line((x+1,y+p,x+side*.84,y+p),0,2)
            self.rule(.818)
            for i,(name,key) in enumerate([('Today','commits'),('Week','commitWeek'),('Streak','streak')]):
                t(name,.042+i*.313,.903,.154,.068,'label','l')
                t(v(key),.315+i*.313,.904,.111,.089,align='r')

    def codex(self):
        self.strip('Codex usage','terminal',end=.27)
        for i,key in enumerate(('shortUse','weeklyUse')):
            y = .46+.337*i
            self.text(('5 hours','Weekly')[i],.05,y,.194,.148,'label','l')
            self.meter(self.n(key),.264,y,.48,.13)
            self.text(self.v(key),.953,y,.174,.157,align='r')

    def lab(self):
        t,v = self.text,self.v
        if self.k=='lab':
            self.strip('Hosts','cpu',v('cluster'))
            for i,key in enumerate(('primary','secondary')):
                y = .195+.386*i
                t(('Primary','Secondary')[i],.05,y+.064,.47,.08,'header','l')
                t(v(key),.95,y+.064,.380,.071,'body','r')
                for j,prefix in enumerate(('cpu','ram')):
                    reading = prefix+str(i+1)
                    t(prefix.upper(),.05+j*.473,y+.202,.146,.072,'label','l')
                    t(v(reading),.466+j*.473,y+.202,.235,.125,align='r')
                    self.meter(self.n(reading),.05+j*.473,y+.313,.418,.048,'hatch' if j else 'solid')
                if not i:
                    self.rule(.58)
        elif self.k=='net-summary':
            self.read('internet uptime24')
        else:
            self.strip('Network','network',v('time'))
            for i,key in enumerate(('internet','uptime24','uptime30')):
                x = (i+.5)/3
                t(v(key),x,.302,.298,.135)
                t(self.label(key),x,.416,.271,.06,'body')
            self.rule(.493)
            for i,key in enumerate(('router','dns','ha','bridge','backup')):
                y = .555+.090*i
                t(self.label(key),.052,y,.42,.063,'label','l')
                ms = self.n(key)
                self.meter(None if ms is None else min(100,ms),.49,y,.254,.042,'solid')
                t(v(key),.954,y,.18,.067,align='r')

    def agenda(self):
        events = self.series.get('events',[])
        v,t = self.v,self.text
        if self.k=='next-event':
            t(self.title or 'Up next',.05,.139,.90,.095,'header','l')
            t(v('next'),.05,.426,.88,.31,align='l')
            t(v('event'),.05,.726,.9,.154,'label','l')
            t(v('later'),.05,.908,.9,.080,'body','l')
        elif not events:
            self.read('event next later','list')
        else:
            self.strip('Coming up','calendar')
            for j,ev in enumerate(events[1:5] or events[:1]):
                y = .292+j*.192
                start = datetime.fromtimestamp(ev['ts'])
                stamp = start.strftime('%H:%M' if start.date()==self.dt.date() else '%a %H:%M')
                t(stamp,.05,y,.30,.077,'body','l')
                t(ev['title'],.95,y,.565,.083,'label','r')
                if j<min(len(events)-2,3):
                    self.rule(y+.092)

    def draw(self):
        k,w,h,t = self.k,self.w,self.h,self.text
        if k in CATALOG.get('editions', {}) and not self.t.get('readout'):
            from . import ink_scenes
            scene = ink_scenes.draw(self)
            if scene is not None:
                return scene
        if self.t.get('readout'):
            self.render_readings(self.t['readout'])
        elif k in CATALOG['auto'] and self.alt.get('density','saved')!='saved':
            count = self.alt['density']
            if count=='auto':
                area = self.t['w']*self.t['h']
                count = 2 if area<15 else 4 if area<42 else 6
            self.read(' '.join(CATALOG['auto'][k].split()[:max(1,min(8,int(count)))]))
        elif k in ('picture','symbol','nameplate'):
            self.illustration()
        elif k in ('clock','digital','date','day-progress','live-clock','night','calendar-month'):
            self.clock()
        elif k in ('ev','printer1','printer2'):
            self.device_panel()
        elif k in ('car','battery','charge-ring','grid-dial'):
            self.vehicle()
        elif k in ('weather','departure'):
            self.weather()
        elif k=='print-status':
            self.strip('Print bench','printer',self.v('time'),.95)
            t(self.label('workshop')+'   '+self.v('workshop'),.545,.461,.287,.251,'label')
        elif k=='print-duo':
            self.read('p1pct p2pct p1left p2left')
        elif k in ('energy','hour-target'):
            self.power()
        elif k in ('prices','forecast'):
            self.chart()
        elif k=='sky-clock':
            self.sky()
        elif k=='orbit':
            self.orbit()
        elif k=='arcade-run':
            self.arcade()
        elif k in ('game-power','game-weather','game-clock','game-car','pixel-village'):
            self.game()
        elif k in ('pipeline','github'):
            self.github()
        elif k=='dev-queue':
            self.queue()
        elif k=='codex':
            self.codex()
        elif k in ('code','lights','appliances','plug-bank','network','rooms','meter-card'):
            self.ledger()
        elif k in ('lab','services','net-summary'):
            self.lab()
        elif k in ('agenda','next-event'):
            self.agenda()
        elif k=='fjord':
            p = board_art.Sketch(self.d,(0,0,w,h),(640,480))
            p.left -= 724*p.scale
            board_art.fjord(p)
        elif k=='house':
            self.strip('Home','home',self.v('living'))
            board_art.cabin(board_art.Sketch(self.d,(0,h*.208,w,h*.775),(505,378)),0,0)
        else:
            self.climate()
        return self.im


def _frame(content, style, width, height):
    border = style['border']
    result = Image.new('L',(width,height),255)
    off = round((width-content.width)/2)
    result.paste(content,(off,round((height-content.height)/2)))
    d = ImageDraw.Draw(result)
    stroke = max(1,style['stroke'])
    if border=='corners':
        for i in (0,1):
            for j in (0,1):
                x,y = 4+i*(width-9),4+j*(height-9)
                d.line([(x+18-36*i,y),(x,y),(x,y+18-36*j)],0,stroke)
    elif border!='none':
        d.rounded_rectangle((4,4,width-5,height-5),min(24,height//7) if border=='round' else 0,
                            outline=0,width=stroke)
        if border=='double':
            d.rectangle((9,9,width-10,height-10),outline=0)
    return result


def render(state, readings, now=None, start=0, board=None, series=None):
    """Render one validated project to the native, one-bit panel dimensions."""
    now = time.time() if now is None else now
    dt = datetime.fromtimestamp(now)
    board = board or select_board(state,now,start)
    if not isinstance(board,str) or board not in state['layouts']:
        raise ValueError('Choose a saved dashboard.')
    layout = state['layouts'][board]
    pref = {**CATALOG['display'], **state.get('displayAll',{})}
    mode = _mode(pref,dt)
    sheet = state.get('appearances',{}).get(board,{})
    origin = state.get('copies',{}).get(board,{}).get('origin',board)
    base = {**THEMES.get(origin,THEMES['studio']), **sheet.get('base',{})}
    if not sheet.get('independent'):
        owner = next((p for p in state.get('sets', []) if board in p['boards']), {})
        base.update(owner.get('profileStyle', {}))
    photos = _photo_library(state.get('photos', []), dt)
    fields = {**readings, **{k:dict(value=v,state='live') for k,v in _clock(dt).items()}}
    canvas = Image.new('L',(WIDTH,HEIGHT),0 if (base['mode'] if mode=='theme' else mode)=='night' else 255)
    styles = []
    for i, tile in enumerate(layout):
        style = {**base,**sheet.get('parts',{}).get(str(i),{})}
        dark = _dark(style['mode'] if mode=='theme' else mode,i)
        styles.append((style,dark))
        x,y = _px(tile['x']),tile['y']*60
        w,h = _px(tile['x']+tile['w'])-x,tile['h']*60
        padding = 7 if style['border']=='double' else 0 if style['border']=='none' else 4
        off = round(min(min(w,h)*.105,style['inset']+padding))
        painter = _Tile(tile,style,pref,fields,dt,series or {},photos,w-2*off,h-2*off)
        painter.dark = dark
        ink = painter.draw()
        image = _frame(ink,style,w,h)
        if dark:
            image = ImageOps.invert(image)
        canvas.paste(image,(x,y))
    d = ImageDraw.Draw(canvas)
    for i, tile in enumerate(layout):
        style,dark = styles[i]
        for j,other in enumerate(layout):
            other_style,dark2 = styles[j]
            if dark != dark2:
                continue
            for vertical in (True, False):
                x,y,w,h = ('x','y','w','h') if vertical else ('y','x','h','w')
                if tile[x] != other[x]+other[w]:
                    continue
                lo = max(tile[y],other[y])
                hi = min(tile[y]+tile[h],other[y]+other[h])
                if hi <= lo:
                    continue
                use = style if str(i) in sheet.get('parts',{}) else other_style
                if vertical:
                    a,b = (_px(tile[x]),lo*60+12), (_px(tile[x]),hi*60-12)
                else:
                    a,b = (_px(lo)+12,tile[x]*60), (_px(hi)-12,tile[x]*60)
                _line(d,a,b,use['vertical' if vertical else 'horizontal'],use['stroke'],
                      255 if dark else 0)
    return canvas.point(_COLORS,'1')

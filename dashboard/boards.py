"""Modular profiles for the 1360 × 480 one-bit display."""
import math
from datetime import datetime

from PIL import Image, ImageDraw

from . import board_art as art
from .board_icons import draw_icon
from .house_panel import Panel, duration, fmt, font, sky


def _widget(label, group, icon, w, h):
    return dict(label=label, group=group, icon=icon, w=w, h=h)


WIDGETS = {
    'clock': _widget('Analogue clock', 'Time & weather', 'clock', 6, 8),
    'digital': _widget('Digital clock', 'Time & weather', 'timer', 6, 4),
    'weather': _widget('Current weather', 'Time & weather', 'cloud', 6, 4),
    'forecast': _widget('Hourly forecast', 'Time & weather', 'rain', 18, 8),
    'night': _widget('Bedside clock', 'Time & weather', 'moon', 13, 8),
    'fjord': _widget('Fjord at night', 'Time & weather', 'mountain', 11, 8),
    'grid': _widget('Grid power', 'Power & home', 'bolt', 5, 3),
    'energy': _widget('Power & energy', 'Power & home', 'bolt', 8, 8),
    'prices': _widget('Price chart', 'Power & home', 'chart', 16, 8),
    'room': _widget('Room temperature', 'Power & home', 'thermometer', 6, 3),
    'house': _widget('House section', 'Power & home', 'home', 10, 8),
    'rooms': _widget('Two rooms', 'Power & home', 'bed', 6, 8),
    'air': _widget('Air quality', 'Power & home', 'wind', 8, 8),
    'ev': _widget('Vehicle summary', 'Vehicle', 'car', 6, 5),
    'car': _widget('Vehicle & cable', 'Vehicle', 'plug', 11, 8),
    'battery': _widget('Battery & range', 'Vehicle', 'battery', 13, 6),
    'range': _widget('Driving range', 'Vehicle', 'car', 6, 3),
    'departure': _widget('Before leaving', 'Vehicle', 'cloud', 6, 6),
    'print-status': _widget('Print bench status', 'Workshop', 'layers', 24, 2),
    'printer1': _widget('Printer 1', 'Workshop', 'printer', 12, 6),
    'printer2': _widget('Printer 2', 'Workshop', 'cube', 12, 6),
    'lab': _widget('Home lab', 'Systems', 'server', 10, 8),
    'services': _widget('Service readings', 'Systems', 'activity', 14, 8),
    'github': _widget('GitHub repository', 'Systems', 'branch', 15, 8),
    'codex': _widget('Codex usage', 'Systems', 'terminal', 9, 8),
    'date': _widget('Date & time', 'Calendar', 'calendar', 24, 2),
    'next-event': _widget('Next event', 'Calendar', 'bell', 10, 6),
    'agenda': _widget('Later events', 'Calendar', 'list', 8, 6),
    'sensor': _widget('Home Assistant sensor', 'Power & home', 'gauge', 6, 4),
}


def _template(label, description, specs):
    return dict(label=label, description=description, tiles=[
        dict(kind=kind, x=x, y=y, w=w, h=h) for kind, x, y, w, h in specs
    ])


TEMPLATES = {
    'at-home': _template('At home', 'Clock, weather, power, EV & printers', [
        ('clock', 0, 0, 6, 8), ('weather', 6, 0, 7, 3),
        ('grid', 13, 0, 5, 3), ('room', 18, 0, 6, 3),
        ('ev', 6, 3, 6, 5), ('printer1', 12, 3, 6, 5), ('printer2', 18, 3, 6, 5)]),
    'energy-window': _template('Energy window', 'Grid power, energy & hourly prices', [
        ('energy', 0, 0, 8, 8), ('prices', 8, 0, 16, 8)]),
    'print-bench': _template('Print bench', 'Both printers, layers & finish times', [
        ('print-status', 0, 0, 24, 2), ('printer1', 0, 2, 12, 6), ('printer2', 12, 2, 12, 6)]),
    'departure': _template('Departure', 'Charge, range & outside conditions', [
        ('car', 0, 0, 11, 8), ('battery', 11, 0, 13, 6), ('departure', 11, 6, 13, 2)]),
    'hour-by-hour': _template('Hour by hour', 'Temperature & precipitation outlook', [
        ('weather', 0, 0, 6, 8), ('forecast', 6, 0, 18, 8)]),
    'indoor-climate': _template('Indoor climate', 'Temperatures, humidity & air quality', [
        ('house', 0, 0, 10, 8), ('rooms', 10, 0, 6, 8), ('air', 16, 0, 8, 8)]),
    'home-lab': _template('Home lab', 'Pi health & service readings', [
        ('lab', 0, 0, 10, 8), ('services', 10, 0, 14, 8)]),
    'code-desk': _template('Code desk', 'GitHub activity & Codex usage', [
        ('github', 0, 0, 15, 8), ('codex', 15, 0, 9, 8)]),
    'daily-brief': _template('Daily brief', 'Calendar, weather & driving range', [
        ('date', 0, 0, 24, 2), ('next-event', 0, 2, 10, 6),
        ('agenda', 10, 2, 8, 6), ('departure', 18, 2, 6, 6)]),
    'after-dark': _template('After dark', 'Bedside clock, temperature & fjord', [
        ('night', 0, 0, 13, 8), ('fjord', 13, 0, 11, 8)]),
}


def _num(value):
    if type(value) in (int, float) and math.isfinite(value):
        return value
    return None


def _value(value, suffix='', precision=0):
    n = _num(value)
    return fmt(n, precision) + suffix if n is not None else '—'


def _reading(item):
    value = item.get('value')
    if value is None or str(value).lower() in ('', 'unknown', 'unavailable'):
        return '—'
    return (str(value) + ' ' + str(item.get('unit') or '')).strip()


def _time(ts, pattern='%H:%M'):
    return datetime.fromtimestamp(ts).strftime(pattern)


def _grid(h):
    g, e = h.get('grid_w'), h.get('export_w')
    export = e is not None and e > 0 and not g
    n = e if export else g
    return ('Grid export' if export else 'Grid import',
            _value(n/1000 if n is not None else None, ' kW', 2))


def _cable(h):
    return {'charging':'Charging', 'charging_interrupted':'Interrupted',
            'discharging':'Discharging'}.get(h.get('ev_state')) or {
        'on':'Plugged in', 'off':'Unplugged'}.get(h.get('cable'), 'Unavailable')


def _status(h, printer):
    if h.get(printer+'_online') == 'off':
        return 'Offline'
    if h.get(printer+'_error') == 'on':
        return 'Error'
    return {'running':'Printing', 'finish':'Complete', 'offline':'Offline',
            'init':'Starting', 'failed':'Error', 'pause':'Paused', 'idle':'Idle',
            'prepare':'Preparing', 'slicing':'Slicing'}.get(h.get(printer+'_status'), 'Unavailable')


class Tile:
    """Local pixels isolate neighbouring widgets. Relative positions keep text reflowable."""
    def __init__(self, size, spec, sample, config, now):
        self.w, self.h = size
        self.img = Image.new('1', size, 1)
        self.d = ImageDraw.Draw(self.img)
        self.kind = spec['kind']
        self.icon = spec.get('icon') or 'auto'
        self.title = spec.get('title') or ''
        self.custom = bool(self.title or self.icon not in ('auto', 'none'))
        self.sensor = spec.get('sensor')
        self.family = config.get('display', {}).get('font', 'original')
        self.labels = config.get('house', {}).get('labels', {})
        self.now = now
        self.time = _time(now)
        self.home = sample.get('home') or {}
        self.weather = sample.get('weather') or {}
        self.extra = sample.get('extras') or {}
        # Hide stale sources independently. The clock remains usable during outages.
        if not -60 <= now - self.extra.get('ts', now) <= 180:
            self.extra = {}
        if not -60 <= now - self.home.get('ts', 0) <= 180:
            self.home = {}
        if not -300 <= now - self.weather.get('ts', 0) <= 5400:
            self.weather = {}
        self.hourly = [v for v in self.weather.get('hourly', []) if v.get('ts', 0) > now]
        self.pad = min(31, round(self.w*.075))
        self.width = self.w - 2*self.pad

    def text(self, x, y, value, size, weight='Medium', align='l', width=1, ink=0):
        """Place a string within the inner width. Ellipsize long service text."""
        label = ' '.join(str(value).split())[:120]
        if not label:
            return
        limit = max(1, int(self.width*width))
        size = max(14, int(size))
        while True:
            face = font(size, weight, self.family)
            l, t, r, b = face.getbbox(label)
            if r-l <= limit:
                break
            if size == 14:
                lo, hi = 0, len(label)
                while lo < hi:
                    n = (lo+hi+1)//2
                    bounds = face.getbbox(label[:n]+'…')
                    if bounds[2]-bounds[0] <= limit:
                        lo = n
                    else:
                        hi = n-1
                label = label[:lo]+'…'
                l, t, r, b = face.getbbox(label)
                break
            size = max(14, min(size-1, int(size * limit/(r-l))))
        dx = {'l':0, 'r':r-l, 'c':(r-l)/2}[align]
        pos = (round(self.pad + x*self.width - dx - l), round(y*self.h - (b-t)/2 - t))
        self.d.text(pos, label, font=face, fill=ink)

    def titlebar(self, text, right='', y=.105, size=30, ink=0, line=True, default=True, limit=1):
        size = max(15, min(size, self.h*y*1.23))
        icon = self.icon
        if icon == 'auto':
            icon = WIDGETS[self.kind]['icon'] if default else 'none'
        x = 0
        if icon != 'none':
            span = round(min(size*1.16, self.width*.17))
            draw_icon(self.img, icon, self.pad, round(self.h*y-span/2), span, ink)
            x = (span + 9)/self.width
        end = min(limit, .74 if right else 1)
        self.text(x, y, self.title or text, size, 'Bold', width=end-x, ink=ink)
        if right:
            self.text(1, y, right, size*.9, 'Medium', 'r', .24, ink)
        if line:
            self.rule(2*y)

    def rule(self, y, thickness=2):
        self.d.line((self.pad, round(y*self.h), self.w-self.pad, round(y*self.h)), 0, thickness)

    def steps(self, y, percent, height, count=20):
        height = max(5, round(height*self.h))
        top = round(y*self.h-height/2)
        count = max(5, min(count, self.width//11))
        if percent is None:
            for i in range(self.pad, self.pad+self.width-7, 14):
                self.d.line((i, top+height//2, i+7, top+height//2), 0, 2)
            return
        for i in range(count):
            left = self.pad + round(i*self.width/count)
            right = self.pad + round((i+1)*self.width/count) - 4
            self.d.rectangle((left, top, right, top+height), 0 if i+.5 <= percent*count/100 else 1, 0, 2)

    def metric(self, label, value, detail=''):
        self.titlebar(label, y=.20, size=29, line=False)
        self.text(0, .54 if detail else .64, value, min(128, self.h*.4), 'SemiBold')
        if detail:
            self.text(0, .85, detail, min(32, self.h*.17))

    def rows(self, rows, top=.21, bottom=.96, count=5):
        rows = list(rows)[:count]
        span = (bottom-top)/max(len(rows), 1)
        for i, (label, value) in enumerate(rows):
            y = top + (i+.5)*span
            self.text(0, y, label, min(31, span*self.h*.46), width=.54)
            self.text(1, y, value, min(34, span*self.h*.49), 'SemiBold', 'r', .43)
            if i+1 < len(rows):
                self.rule(y+span*.5, 1)

    def condition(self, x, y, size, entry):
        if entry.get('code') is not None:
            Panel.weather_icon(self, self.pad + x*self.width-size/2, self.h*y-size/2,
                               size, entry['code'], entry.get('day', True))

    def clock(self):
        top = 0
        if self.custom:
            self.titlebar('Clock', y=.09, line=False)
            top = .16
        if self.h >= 230 and self.kind == 'clock':
            r = min(self.width*.46, self.h*(.64-top)*.43)
            cx, cy = self.w/2, self.h*(.32+top*.5)
            for i in range(60):
                a = art.pol(cx, cy, r*(.84 if i%5 == 0 else .94), i*6)
                b = art.pol(cx, cy, r, i*6)
                self.d.line((a,b), 0, 5 if i%5 == 0 else 2)
            dt = datetime.fromtimestamp(self.now)
            for angle, scale, width in [((dt.hour+dt.minute/60)*30-90,.55,8), (dt.minute*6-90,.77,5)]:
                self.d.line(((cx,cy), art.pol(cx,cy,r*scale,angle)), 0, width)
            self.d.ellipse((cx-7,cy-7,cx+7,cy+7), 1, 0, 4)
            self.text(.5, .74, self.time, self.h*.23, 'SemiBold', 'c')
            self.text(.5, .91, _time(self.now,'%a   %d %b'), self.h*.078, 'Medium', 'c')
        else:
            self.text(.5, .42+top*.46, self.time, self.h*(.52 if top else .63), 'SemiBold', 'c')
            self.text(.5, .85, _time(self.now,'%a   %d %b'), self.h*.18, 'Medium', 'c')

    def weather_now(self):
        w = self.weather
        if not w or 'code' not in w:
            return self.metric('Local weather', '—', 'No forecast')
        temp, desc = _value(w.get('temp'), '°C', 1), sky(w['code'], w.get('day', True))
        wind = _value(w.get('wind'), ' m/s', 1)
        if self.h < 280 and self.w >= 280 and not self.custom:
            self.condition(.18, .46, min(self.h*.65, self.width*.36), w)
            self.text(.43, .36, temp, self.h*.43, 'SemiBold', width=.57)
            self.text(.43, .75, desc+'  /  '+wind, self.h*.17, width=.57)
        elif self.h < 280:
            self.metric('Local weather', temp, desc+'  /  '+wind)
        else:
            self.titlebar('Local forecast', y=.10, line=False, default=False, size=41)
            self.condition(.5, .35, min(self.h*.34, self.width*.77), w)
            self.text(.5, .63, temp, self.h*.22, 'Bold', 'c')
            self.text(.5, .81, desc, self.h*.081, 'SemiBold', 'c')
            self.text(.5, .92, 'Wind  '+wind, self.h*.065, 'Medium', 'c')

    def forecast(self):
        entries = self.hourly[:max(2, min(8, self.width//78))]
        if not entries:
            return self.metric('Forecast', '—', 'No forecast hours')
        if self.h < 260:
            self.titlebar('Next hours', y=.15, line=False)
            for i, v in enumerate(entries):
                x = (i+.5)/len(entries)
                for y, text in [(.41, _time(v['ts'])), (.64, _value(v.get('temp'),'°',1)), (.86, _value(v.get('rain'),'%'))]:
                    self.text(x, y, text, self.h*.18, 'SemiBold', 'c', .92/len(entries))
            return
        self.titlebar(f'Next {len(entries)} hours', self.time if self.w >= 300 else '')
        if self.w > 740 and not self.title:
            self.text(.58, .105, 'Temperature + rain chance', 25, 'Medium', 'c', .33)
        temps = [e['temp'] for e in entries]
        span = max(1, max(temps)-min(temps))
        dx = self.width/len(entries)
        marks = [(self.pad+dx*(i+.5), self.h*(.5-.16*(v-min(temps))/span)) for i,v in enumerate(temps)]
        if len(marks)>1:
            self.d.line(marks, 0, 4, joint='curve')
        for i, ((left, top), v) in enumerate(zip(marks, entries)):
            x, col = (i+.5)/len(entries), .92/len(entries)
            self.d.ellipse((left-6,top-6,left+6,top+6), 1, 0, 3)
            self.text(x, top/self.h-.068, _value(v['temp'],'°',1), self.h*.066, 'SemiBold', 'c', col)
            self.condition(x,.62,min(self.h*.14, dx*.74), v)
            self.text(x,.75,_time(v['ts']),self.h*.061,'SemiBold','c',col)
            length = dx*.73
            a, b = left-length/2, self.h*.84
            self.d.rectangle((a,b,a+length,b+self.h*.021), 1, 0, 2)
            if v.get('rain'):
                self.d.rectangle((a,b,a+length*min(100,max(0,v['rain']))/100,b+self.h*.021), 0)
            self.text(x,.926,_value(v.get('rain'),'%'),self.h*.055,'Medium','c',col)

    def night(self):
        self.titlebar(_time(self.now, '%A, %d %B'), y=.12, size=42, line=False, default=False)
        self.text(.5,.49,self.time,self.h*.54,'SemiBold','c')
        self.rule(.79,3)
        self.text(0,.9,'Bedroom',min(35,self.h*.14),width=.5)
        self.text(1,.9,_value(self.home.get('bed_c'),'°C',1),min(42,self.h*.16),'SemiBold','r',.47)

    def fjord(self):
        offset = 0
        if self.custom:
            self.titlebar('Fjord', line=False, y=.12)
            offset = .23*self.h
        sketch = art.Sketch(self.d, (self.pad*.5, offset, self.w-self.pad, self.h-offset), (640,480))
        sketch.left -= 724*sketch.scale
        art.fjord(sketch)

    def grid(self):
        self.metric(*_grid(self.home))

    def room(self):
        self.metric('Living room', _value(self.home.get('living_c'), '°C', 1))

    def energy(self):
        label, reading = _grid(self.home)
        today = _value(self.home.get('today_kwh'), ' kWh', 1)
        price = _value(self.home.get('price'), ' '+self.home.get('price_unit','kr/kWh'), 2)
        if self.h < 230:
            return self.metric(label, reading, 'Today  '+today)
        self.titlebar(label.upper(), self.time if self.w > 315 else '')
        self.text(0, .39, reading, self.h*.25, 'Bold')
        self.rule(.565)
        self.rows([('Imported today', today), ('Current price', price)], top=.57, bottom=.94)

    def prices(self):
        rates = sorted([r for r in self.extra.get('prices', []) if _num(r.get('ts')) is not None
                        and _num(r.get('price')) is not None], key=lambda item: item['ts'])
        history = self.extra.get('price_history') or all(r['ts'] <= self.now for r in rates)
        title = 'Price history' if history else 'Hourly price'
        if not rates:
            return self.metric('Electricity price', _value(self.home.get('price'),' '+self.home.get('price_unit','kr/kWh'),2),
                               'Hourly prices unavailable')
        unit = self.extra.get('price_unit') or self.home.get('price_unit') or 'kr/kWh'
        count = max(2, min(12, self.width//66))
        rates = rates[-count:] if history else rates[:count]
        cheapest = min(rates, key=lambda r:r['price'])
        if self.h < 240 or self.w < 320:
            return self.metric(title, _value(cheapest['price'], ' '+unit, 2),
                               'Lowest at '+_time(cheapest['ts']))
        self.titlebar(title, unit)
        values = [item['price'] for item in rates]
        low, high = min(0, min(values)), max(0, max(values))
        scale = self.h*.34/max(.01, high-low)
        baseline = .32*self.h + high*scale
        width = self.width/len(values)
        for i, entry in enumerate(rates):
            value = entry['price']
            x = (i+.5)/len(values)
            center = self.pad + x*self.width
            left = center - width*.35
            right = center + width*.35
            top = baseline - value*scale
            a, b = sorted((baseline,top))
            self.d.rectangle((left,a,right,b), 0 if entry is cheapest else 1, 0, 2)
            y = a/self.h-.047
            self.text(x,y,_value(value,'',2),min(24,self.h*.065),'SemiBold','c',.92/len(values))
            self.text(x,.74,_time(entry['ts'],'%H'),min(26,self.h*.062),'Medium','c',.92/len(values))
        self.d.line((self.pad,baseline,self.w-self.pad,baseline), 0, 2)
        self.rule(.82)
        pairs = [(a['ts'], b['ts']+3600, (a['price']+b['price'])/2)
                 for a,b in zip(rates,rates[1:]) if b['ts']-a['ts']==3600]
        if pairs:
            start,end,value = min(pairs, key=lambda p:p[2])
            label = 'Lowest two-hour average'
            hours = _time(start,'%H')+'–'+_time(end,'%H')
        else:
            label = 'Lowest price'
            hours, value = _time(cheapest['ts']), cheapest['price']
        self.text(0,.91,label,min(29,self.h*.073),width=.52)
        self.text(1,.91,hours+'   /   '+_value(value,' '+unit,2),min(30,self.h*.074),'SemiBold','r',.46)

    def summary(self, title, value, pct, detail):
        if self.h < 175:
            return self.metric(title, value, detail)
        self.titlebar(title,y=.165,line=False,size=33)
        self.text(0,.412,value,min(102,self.h*.27),'SemiBold')
        self.steps(.666,pct,.091)
        self.text(0,.86,detail,min(31,self.h*.105))

    def ev(self):
        h = self.home
        self.summary(self.labels.get('ev','EV'), _value(h.get('charge'),'%'), h.get('charge'),
                     _value(h.get('range_km'),' km')+'  /  '+_cable(h))

    def car(self):
        h = self.home
        label = self.labels.get('ev','EV').upper()
        power = _value(h.get('charge_kw'),' kW',1)
        if self.h < 240:
            return self.metric(label, _cable(h), power)
        self.titlebar(label, size=46, default=False)
        art.vehicle(art.Sketch(self.d,(self.pad,self.h*.25,self.width,self.h*.46),(525,210)),0,0)
        span = min(44, self.width*.13, self.h*.12)
        if self.icon != 'none':
            draw_icon(self.img, 'plug', self.pad, round(self.h*.845-span/2), round(span))
        self.text(.16,.845,_cable(h),self.h*.08,'SemiBold',width=.55)
        self.text(1,.845,power,self.h*.075,'Medium','r',.28)

    def battery(self):
        pct = self.home.get('charge')
        distance = _value(self.home.get('range_km'),' km')
        if self.w < 380 or self.h < 240:
            return self.summary('Charge', _value(pct,'%'), pct, distance+' estimated')
        self.titlebar('Charge', self.time, y=.15, size=37, line=False)
        self.text(0,.49,_value(pct,'%'),self.h*.522,'Bold',width=.51)
        self.text(1,.42,distance,self.h*.235,'SemiBold','r',.47)
        self.text(1,.632,'estimated range',self.h*.099,'Medium','r',.47)
        self.steps(.837,pct,.116,32)
        pad = self.pad
        self.d.rounded_rectangle((pad-9, self.h*.746, self.w-pad+6, self.h*.926),
                                 radius=7, outline=0, width=3)
        self.d.rectangle((self.w-pad+7,self.h*.795,self.w-pad+16,self.h*.879),0)

    def driving_range(self):
        self.metric('Estimated range', _value(self.home.get('range_km'),' km'), _cable(self.home))

    def departure(self):
        w, h = self.weather, self.home
        temp = _value(w.get('temp'), '°C', 1)
        detail = sky(w['code'], w.get('day', True)) if 'code' in w else 'Weather unavailable'
        if self.h < 220 and self.w > 460:
            if self.icon == 'auto':
                self.condition(.057,.5,min(self.h*.65,self.width*.12),w)
            elif self.icon != 'none':
                size = round(min(self.h*.52,self.width*.115))
                draw_icon(self.img,self.icon,self.pad,round((self.h-size)/2),size)
            self.text(.155,.5,self.title or temp+' outside',min(35,self.h*.28),'SemiBold',width=.41)
            self.text(1,.5,detail,min(32,self.h*.27),'Medium','r',.40)
        elif self.h < 220:
            self.metric('Departure',temp,_value(h.get('range_km'),' km'))
        else:
            self.titlebar('BEFORE LEAVING',y=.116,line=False,default=False)
            self.condition(.173,.37,min(self.h*.25,self.width*.31),w)
            self.text(1,.37,temp,self.h*.18,'SemiBold','r',.62)
            self.text(0,.587,detail,self.h*.09)
            self.rule(.713)
            self.text(0,.85,self.labels.get('ev','EV'),self.h*.084,width=.49)
            self.text(1,.85,_value(h.get('range_km'),' km'),self.h*.102,'SemiBold','r',.47)

    def print_status(self):
        states = [_status(self.home, p) for p in ('p3c','a1')]
        self.d.rectangle((0,0,self.w,self.h),0)
        if self.w >= 680:
            self.titlebar('PRINT BENCH',self.time,y=.5,size=36,ink=1,line=False,limit=.33)
            self.text(.55,.5,'   /   '.join(states),30,'Medium','c',.39,1)
        else:
            self.titlebar('PRINT BENCH',y=.25,size=28,ink=1,line=False)
            self.text(.5,.68,'  /  '.join(states),min(35,self.h*.27),'Medium','c',1,1)

    def printer(self):
        i = int(self.kind[-1])-1
        prefix = ['p3c','a1'][i]
        name = self.labels.get(prefix,'Printer '+str(i+1))
        def field(k):
            return self.home.get(prefix+'_'+k)
        state = _status(self.home, prefix)
        in_job = state in ('Printing','Paused','Complete','Preparing','Slicing')
        pct = field('progress') if in_job else None
        layers = field('layers') if in_job else None
        layer = field('layer') if in_job else None
        hours = field('hours') if state == 'Printing' else None
        bed = field('bed') if state != 'Offline' else None
        progress = _value(pct,'%')
        value = progress if state == 'Printing' and pct is not None else state
        if self.w < 460 or self.h < 264:
            detail = duration(hours) or (_value(layers,' layers') if state=='Complete' and layers
                                         else 'Bed   '+_value(bed,'°C'))
            return self.summary(name, value, pct, detail)
        art.drawprinter(art.Sketch(self.d,(self.pad,self.h*.067,self.width*.275,self.h*.545),(172,190)),0,0,i)
        pad, width = self.pad, self.width
        self.pad += round(width*.334)
        self.width = self.w - self.pad - pad
        self.titlebar(name,y=.145,line=False,size=41,default=False)
        if hours is not None:
            self.text(0,.394,value,self.h*.287,'SemiBold',width=.53)
            self.text(1,.35,duration(hours).removesuffix(' left'),self.h*.129,'SemiBold','r',.43)
            self.text(1,.48,'remaining',self.h*.076,'Medium','r',.43)
        elif state == 'Complete':
            r = min(self.h*.094,self.width*.082)
            cx, cy = self.pad+r, self.h*.39
            self.d.ellipse((cx-r,cy-r,cx+r,cy+r),0)
            draw_icon(self.img,'check',round(cx-r*.68),round(cy-r*.68),round(r*1.36),1)
            self.text(1,.39,state,self.h*.19,'SemiBold','r',.79)
        else:
            self.text(0,.39,value,self.h*.218,'SemiBold')
        self.steps(.61,pct,.073,25)
        self.pad, self.width = pad, width
        self.rule(.716)
        layers_text = fmt(layer)+' / '+fmt(layers) if layers else '—'
        final = ('Finish',_time(self.now+hours*3600)) if hours is not None else ('Progress',progress)
        for col,(label,reading) in enumerate([('Layer',layers_text), ('Bed',_value(bed,'°C')), final]):
            self.text(col*.35,.807,label,self.h*.072,width=.30)
            self.text(col*.35,.926,reading,self.h*.103,'SemiBold',width=.30)

    def house(self):
        self.titlebar('Inside the house',y=.098,size=42,default=False)
        art.cabin(art.Sketch(self.d,(self.pad,self.h*.223,self.w-self.pad-8,self.h*.745),(505,378)),0,0)

    def rooms(self):
        if self.h < 250:
            self.titlebar('Rooms', y=.15, line=False)
            return self.rows([('Bedroom',_value(self.home.get('bed_c'),'°C',1)),
                              ('Living room',_value(self.home.get('living_c'),'°C',1))],top=.30)
        self.titlebar('Temperature',y=.098,default=False)
        for i,(key,room) in enumerate([('bed_c','Bedroom'), ('living_c','Living room')]):
            self.text(0,.312+i*.388,room,self.h*.069,'SemiBold')
            self.text(0,.465+i*.388,_value(self.home.get(key),'°C',1),self.h*.158)

    def air(self):
        measurements = [(a.get('label') or 'Air',_reading(a)) for a in self.extra.get('air', [])]
        if not measurements:
            for key, label in [('living_humidity','Living room humidity'),('bed_humidity','Bedroom humidity')]:
                if self.home.get(key) is not None:
                    measurements.append((label,_value(self.home[key],'%')))
            if self.weather.get('humidity') is not None and len(measurements)<2:
                measurements.append(('Outdoor humidity',_value(self.weather['humidity'],'%')))
        if not measurements:
            return self.metric('Air quality','—','No air sensors linked')
        if self.h < 250 or len(measurements)>2:
            self.titlebar('Air quality',y=.12)
            return self.rows(measurements,top=.25,count=max(1,self.h//70))
        self.titlebar('Air quality',self.time if self.w>300 else '',y=.098)
        for i,(label,reading) in enumerate(measurements):
            self.text(0,.30+i*.38,label,self.h*.06,'SemiBold')
            self.text(0,.458+i*.38,reading,self.h*.177)
            if len(measurements)>1 and i==0:
                self.rule(.61)

    def pi_readings(self):
        pi = self.extra.get('pi', {})
        uptime = pi.get('uptime')
        uptime = f'{int(uptime//3600)}h {int(uptime//60%60):02}m' if uptime is not None else '—'
        return [('CPU',_value(pi.get('cpu'),'%')), ('Memory',_value(pi.get('ram'),'%')),
                ('Temperature',_value(pi.get('temp'),'°C',1)), ('Uptime',uptime)]

    def lab(self):
        rows = [((r.get('label') or 'Sensor'),_reading(r)) for r in self.extra.get('lab', [])]
        title = 'Home lab' if rows else 'Display Pi'
        rows = rows or self.pi_readings()
        if self.h < 230:
            self.titlebar(title, y=.14)
            return self.rows(rows, top=.29, count=self.h//57)
        self.titlebar(title,self.time if self.w>=300 else '',size=38)
        if self.w >= 375 and self.h >= 360:
            n = 2 if len(rows) >= 2 else 1
            for i, (label, value) in enumerate(rows[:n]):
                x = (i+.5)/n
                cx = self.pad+x*self.width
                size = min(self.h*.132,self.width*.2)
                art.rack(art.Sketch(self.d,(cx-size*.7,self.h*.25,size*1.4,size),(85,61)),0,0)
                self.text(x,.445,label,26,'Medium','c',.92/n)
                self.text(x,.568,value,49,'SemiBold','c',.92/n)
            if n == 2:
                self.d.line((self.w/2,self.h*.24,self.w/2,self.h*.63),0,2)
            if rows[n:]:
                self.rule(.674)
                self.rows(rows[n:],top=.682,bottom=.976,count=4)
        else:
            self.rows(rows, count=min(6,self.h//58))

    def services(self):
        rows = self.extra.get('services', [])
        if not rows:
            if self.extra.get('lab'):
                self.titlebar('Display Pi', y=.12)
                return self.rows(self.pi_readings(),top=.24,count=min(4,self.h//56))
            rows = [{'label':label,'value':value} for label,value in [
                ('Home Assistant', 'Updated '+_time(self.home['ts']) if self.home else 'No readings'),
                ('Forecast', 'Updated '+_time(self.weather['ts']) if self.weather else 'No readings'),
                (self.labels.get('p3c','Printer 1'), _status(self.home,'p3c')),
                (self.labels.get('a1','Printer 2'), _status(self.home,'a1')),
                (self.labels.get('ev','EV'), _cable(self.home))]]
        title = 'Last 30 min' if self.w>=480 and any(row.get('history') for row in rows) else ''
        self.titlebar('Services',title,size=36)
        rows = rows[:max(1, min(6, self.h//55))]
        span = .75/len(rows)
        for i,row in enumerate(rows):
            y = .23 + (i+.5)*span
            points = row.get('history') or []
            chart = self.w>=480 and sum(_num(p) is not None for p in points)>1
            label = row.get('label') or 'Sensor'
            self.text(0,y,label,min(30,span*self.h*.47),'SemiBold',width=.45 if chart else .61)
            self.text(1,y,_reading(row),min(30,span*self.h*.47),'Medium','r',.20 if chart else .36)
            if chart:
                x0 = self.pad+.48*self.width
                dx = .28*self.width/30
                lo = min(p for p in points if _num(p) is not None)
                hi = max(p for p in points if _num(p) is not None)
                for j,p in enumerate(points[-30:]):
                    if _num(p) is None:
                        continue
                    amount = .45 if hi == lo else .08+.92*(p-lo)/(hi-lo)
                    left = x0 + dx*(j+30-min(30,len(points)))
                    bottom = self.h*(y+.245*span)
                    self.d.rectangle((left,bottom-self.h*span*.49*amount,left+dx*.68,bottom),0)
            if i<len(rows)-1:
                self.rule(y+span/2,1)

    def github(self):
        data = self.extra.get('github', {})
        repo = (data.get('repository') or '').replace('/',' / ')
        if self.w < 350 or self.h < 260:
            return self.metric('GitHub',_value(data.get('prs'),' PRs'),repo or 'Add a repository')
        if self.w > 540:
            rail = round(self.w*.111)
            self.d.rectangle((0,0,rail-1,self.h),0)
            if self.icon != 'none':
                size = round(rail*.6)
                draw_icon(self.img,'terminal',(rail-size)//2,round(self.h*.07),size,1)
            x,y = rail*.42,self.h*.32
            self.d.line((x,y,x,self.h*.86),1,4)
            self.d.line((x,.61*self.h,rail*.72,.52*self.h,rail*.72,.41*self.h),1,4)
            for a,b in [(x,y),(rail*.72,.41*self.h),(x,.69*self.h),(x,.86*self.h)]:
                r=rail*.124
                self.d.ellipse((a-r,b-r,a+r,b+r),0,1,4)
            self.pad += rail
            self.width -= rail
        self.titlebar('Code desk','GITHUB',size=42,default=False,line=False)
        self.d.line((self.pad,round(self.h*.21),self.pad+self.width,round(self.h*.21)),0,3)
        self.text(0,.304,repo or 'Set a repository in Connections',self.h*.065)
        for i, (field,label) in enumerate([('prs','Pull requests'),('issues','Issues')]):
            value = data.get(field)
            self.text(i*.53,.485,'—' if value is None else str(value).zfill(2),self.h*.203,'Bold',width=.46)
            self.text(i*.53,.636,label,self.h*.07,width=.46)
        self.d.line((self.pad,round(self.h*.72),self.pad+self.width,round(self.h*.72)),0,2)
        self.text(0,.807,data.get('commit') or 'No commit available',self.h*.068,'SemiBold')
        if data.get('ts'):
            self.text(0,.911,'Latest commit   /   '+_time(data['ts'],'%d %b %Y   %H:%M'),self.h*.053)

    def codex(self):
        data = self.extra.get('codex') or {}
        if not data and self.extra.get('pi'):
            self.titlebar('Display Pi',self.time if self.w>=300 else '',y=.12)
            self.rows(self.pi_readings(),top=.24,bottom=.82,count=max(1,self.h//68))
            self.text(0,.914,'Codex usage unavailable',min(24,self.h*.115))
            return
        if not data:
            return self.metric('Codex','—','Link usage in Connections')
        self.titlebar('Codex',self.time if self.w>=300 else '',y=.12)
        for i, (label, field) in enumerate([('5-hour limit','short'),('Weekly limit','weekly')]):
            y = .377+i*.361
            pct = data.get(field)
            self.text(0,y,label,min(32,self.h*.101),'SemiBold',width=.49)
            self.text(1,y,_value(pct,'% used'),min(32,self.h*.101),'SemiBold','r',.48)
            self.steps(y+.136,pct,.06)

    def date(self):
        label = _time(self.now,'%A   %d %B')
        self.titlebar(label,self.time,y=.465,size=52,line=False,default=False)
        self.rule(.878,3)
        self.rule(.945,1)

    def events(self):
        events = [e for e in self.extra.get('events',[]) if e.get('ts',0)>=self.now]
        if events:
            return events, True
        hourly = [{'ts':v['ts'],'title':_value(v['temp'],'°C',1)+'   /   '+_value(v['rain'],'% rain')}
                  for v in self.hourly]
        return hourly, False

    def next_event(self):
        events, calendar = self.events()
        if not events:
            return self.metric('Calendar','—','No upcoming events')
        e = events[0]
        ts = e['ts']
        label = 'UP NEXT' if calendar else 'NEXT FORECAST'
        date = _time(ts,'%a %d %b')
        if self.h < 220:
            self.metric(label,_time(ts),e['title'])
            return
        self.titlebar(label,y=.115,size=27,line=False)
        self.text(0,.37,_time(ts),self.h*.308,'SemiBold')
        self.text(0,.655,e['title'],self.h*.143,'Medium')
        minutes = math.ceil((ts-self.now)/60)
        delta = 'Now' if minutes==0 else (f'In {minutes} min' if minutes<120 else f'In {minutes//60}h {minutes%60:02}m')
        self.text(0,.856,date+'    /    '+delta,self.h*.081)

    def agenda(self):
        events, calendar = self.events()
        self.titlebar('LATER EVENTS' if calendar else 'LATER FORECAST',y=.115,size=27,line=False)
        if len(events)<2:
            return self.text(0,.52,'No later events',self.h*.09)
        events = events[1:1+min(4,max(1,self.h//64))]
        span = .74/len(events)
        for i,e in enumerate(events):
            y=.209+(i+.5)*span
            ts = e['ts']
            pattern = '%H:%M' if _time(ts,'%x')==_time(self.now,'%x') else '%a %H:%M'
            self.text(0,y,_time(ts,pattern),min(29,self.h*.08),'SemiBold',width=.278)
            self.text(.313,y,e['title'],min(29,self.h*.08),width=.687)
            if i<len(events)-1:
                self.rule(y+span*.5,1)

    def sensor_value(self):
        sensor = self.extra.get('sensors',{}).get(self.sensor, {})
        label = sensor.get('label') or 'Home Assistant'
        value = _reading(sensor)
        self.metric(label,value,'' if sensor else ('Unavailable' if self.sensor else 'Choose a sensor'))

    def render(self):
        renderer = {
            'clock':self.clock, 'digital':self.clock, 'weather':self.weather_now, 'forecast':self.forecast,
            'grid':self.grid, 'room':self.room, 'energy':self.energy, 'prices':self.prices,
            'ev':self.ev, 'printer1':self.printer, 'printer2':self.printer, 'print-status':self.print_status,
            'car':self.car, 'battery':self.battery, 'range':self.driving_range, 'departure':self.departure,
            'house':self.house, 'rooms':self.rooms, 'air':self.air, 'lab':self.lab, 'services':self.services,
            'github':self.github, 'codex':self.codex, 'date':self.date, 'next-event':self.next_event,
            'agenda':self.agenda, 'night':self.night, 'fjord':self.fjord, 'sensor':self.sensor_value,
        }
        renderer[self.kind]()
        return self.img


def draw(tiles, sample, config, now):
    """Render a validated grid from local data only. No I/O except font loading."""
    image = Image.new('1',(1360,480),1)
    for spec in tiles:
        left, top = round(spec['x']*1360/24), spec['y']*60
        right = round((spec['x']+spec['w'])*1360/24)
        size = right-left, spec['h']*60
        tile = Tile(size,spec,sample,config,now)
        part = tile.render()
        if left and spec['kind'] not in ('fjord','print-status'):
            tile.d.line((0,13,0,size[1]-14),0,2)
        if top and not any(
            item['kind'] in ('date','print-status') and item['y']+item['h']==spec['y']
            and item['x']<=spec['x'] and item['x']+item['w']>=spec['x']+spec['w']
            for item in tiles
        ):
            tile.d.line((12,0,size[0]-13,0),0,2)
        image.paste(part,(left,top))
    return image

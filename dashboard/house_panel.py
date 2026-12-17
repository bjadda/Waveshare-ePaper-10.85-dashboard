"""High-contrast House profile for the 1360 x 480 Waveshare display."""
import math
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / 'fnt'
@lru_cache(maxsize=50)
def font(size, weight, family):
    name = {'aldrich':'Aldrich-Regular.ttc','classic':'Font.ttc'}.get(family, 'Barlow-' + weight + '.ttf')
    return ImageFont.truetype(str(ROOT / name), size)

def fmt(n, precision=0):
    if n is None:
        return '—'
    return f'{n:.{precision}f}'

def duration(h):
    if h is None:
        return ''
    m = max(1, round(60*h))
    return (f'{m//60}h {m%60:02}m' if m >= 60 else f'{m} min') + ' left'

def sky(code, day):
    if code == 0: return 'Clear' if not day else 'Sunny'
    if code == 1: return 'Mostly clear'
    if code == 2: return 'Partly cloudy'
    if code == 3: return 'Overcast'
    if code in (45,48): return 'Fog'
    if code in (56,57,66,67): return 'Freezing rain'
    if 50 <= code < 60: return 'Drizzle'
    if code in (61,63,65): return {61:'Light rain',63:'Rain',65:'Heavy rain'}[code]
    if code in (80,81,82): return 'Showers'
    if 70 <= code < 80 or code in (85,86): return 'Snow'
    if code >= 95: return 'Thunderstorm'
    return 'Forecast'

class Panel:
    def __init__(self, family, labels):
        self.family = family
        self.labels = labels
        self.img = Image.new('1', (1360,480), 1)
        self.d = ImageDraw.Draw(self.img)

    def text(self,x,y,txt,size=30,wt='Medium',align='l',width=0,ink=0):
        txt=str(txt)
        while True:
            f = font(size, wt, self.family)
            a,b,c,d=f.getbbox(txt)
            w,h=c-a,d-b
            if not width or w<=width or size<=15: break
            size-=1
        dx = {'l':0,'r':w,'c':w//2}[align]
        self.d.text((x-dx-a,y-h//2-b),txt,font=f,fill=ink)
        return x+w

    def line(self,x,y,x2,y2,width=2):
        self.d.line((x,y,x2,y2),fill=0,width=width)
    def meter(self,x,y,w,n):
        if n is None:
            for i in range(0,w,14):
                self.line(x+i,y+5,x+i+6,y+5)
            return
        self.d.rounded_rectangle((x,y,x+w,y+12),radius=5,outline=0,width=2)
        span = max(0,min(w,int(round(n*w/100))))
        if span>0: self.d.rounded_rectangle((x,y,x+span,y+12),radius=min(5,span//2),fill=0)
    def symbol(self,x,y,name):
        def line(seq,w=3):
            self.d.line([(x+i,y+j) for i,j in seq],fill=0,width=w,joint='curve')
        def box(a,b,c,d,r=3):
            self.d.rounded_rectangle((x+a,y+b,x+c,y+d),r,outline=0,width=3)
        if name=='power':
            self.d.polygon([(x+i,y+j) for i,j in [(18,0),(3,20),(13,20),(8,36),(29,12),(18,12),(25,0)]],fill=0)
        elif name=='home':
            line([(0,16),(17,2),(34,16)])
            line([(5,12),(5,31),(14,31),(14,21),(21,21),(21,31),(29,31),(29,12)])
        elif name=='printer':
            box(1,1,33,33,4)
            line([(2,10),(32,10)])
            line([(13,11),(13,15),(17,19),(21,15),(21,11)])
            line([(7,27),(27,27)])
            line([(13,23),(21,23)],3)
        elif name=='car':
            line([(2,15),(8,5),(31,5),(37,15)])
            box(0,14,39,29,5)
            line([(6,21),(12,21)]); line([(27,21),(33,21)])
            line([(6,28),(6,33)],5); line([(33,28),(33,33)],5)

    def weather_icon(self,x,y,sz,code,day):
        # Outlined weather marks with a flat baseline at each size.
        k=sz/100
        pt=lambda i,j:(round(x+i*k),round(y+j*k))
        def path(seq,w=6,col=0):
            self.d.line([pt(*p) for p in seq],fill=col,width=max(2,round(w*k)),joint='curve')
        def disc(i,j,r,c):
            self.d.ellipse([pt(i-r,j-r),pt(i+r,j+r)],fill=c)
        def sun(i,j,r):
            if not day:
                disc(i,j,r*1.32,0); disc(i+r*.53,j-r*.52,r*1.20,1)
                return
            for a in range(0,360,45):
                dx,dy=math.cos(math.radians(a))*r,math.sin(math.radians(a))*r
                path([(i+1.35*dx,j+1.35*dy),(i+1.85*dx,j+1.85*dy)])
            disc(i,j,r,0); disc(i,j,r-6,1)
        if code==0:
            sun(50,50,24 if day else 29)
            return
        if code in (1,2): sun(66,33,16)
        if code in (45,48):
            for i in range(4): path([(8+10*(i%2),25+17*i),(81+10*(i%2),25+17*i)])
            return
        b=78 if code<=3 else 61
        for inset,col in ((0,0),(6,1)):
            disc(24,b-19,20-inset,col)
            disc(48,b-29,29-inset,col)
            disc(75,b-20,21-inset,col)
            self.d.rectangle([pt(24,b-30),pt(75,b-inset)],fill=col)
        if code>=95:
            self.d.polygon([pt(i,j) for i,j in [(47,53),(36,78),(51,77),(42,99),(69,68),(53,69),(60,53)]],fill=0)
        elif code>=50:
            for i in (26,52,78):
                if (70<=code<80 or code in (85,86)): disc(i,81,6,0)
                else: path([(i+3,72),(i-4,91)],7)

    def house(self,h,age):
        t=self.text
        self.symbol(22,18,'power')
        g,e=h.get('grid_w'),h.get('export_w')
        export=e is not None and e>0 and not g
        t(67,36,'GRID EXPORT' if export else 'GRID IMPORT',27,'Bold',width=192)
        if age>=180:
            self.d.rounded_rectangle((268,17,406,54),6,fill=0)
            t(337,35,'OFFLINE' if age>900 else 'STALE',22,'Bold','c',122,1)
        elif h.get('grid_stale'):
            t(407,36,'Delayed',23,'SemiBold','r')
        else:
            t(407,36,datetime.fromtimestamp(h['ts']).strftime('at %H:%M'),23,'Medium','r')
        value=e if export else g
        end=t(19,111,fmt(value/1000 if value is not None else None,2),113,'SemiBold',width=279)
        t(end+10,131,'kW',46,'Medium')
        for y,label,v in [(190,'Imported today',fmt(h.get('today_kwh'),1)+' kWh'),
                          (233,'Power price',fmt(h.get('price'),2)+' '+h.get('price_unit','kr/kWh'))]:
            t(26,y,label,28,width=177)
            t(407,y,v,31,'SemiBold','r',197)
        self.line(24,273,408,273)
        self.symbol(25,298,'home')
        t(70,316,'INDOORS',27,'Bold')
        for y,label,key in [(373,'Living room','living_c'),(436,'Bedroom','bed_c')]:
            t(26,y,label,33,width=183)
            t(407,y,fmt(h.get(key),1)+' °C',45,'SemiBold','r',190)

    def weather(self,w,now):
        t=self.text
        age=now-w.get('ts',0)
        if not w or age>5400 or age < -300:
            t(671,107,'Forecast unavailable',36,'SemiBold','c')
            t(671,166,'Reconnecting to Open-Meteo',23,'Medium','c')
            return
        self.weather_icon(457,15,98,w['code'],w['day'])
        t(565,63,fmt(w['temp'],1)+'°',76,'SemiBold','l',165)
        t(883,37,sky(w['code'],w['day']),27,'SemiBold','r',151)
        t(883,84,fmt(w['wind'],1)+' m/s',26,'Medium','r',145)
        self.line(461,128,881,128)
        hours=[v for v in w['hourly'] if v['ts']>now][:4]
        for i,v in enumerate(hours):
            x=511+107*i
            t(x,157,datetime.fromtimestamp(v['ts']).strftime('%H:%M'),24,'SemiBold','c')
            self.weather_icon(x-26,176,52,v['code'],v['day'])
            t(x,248,fmt(v['temp'])+'°',32,'SemiBold','c')
            t(x,285,fmt(v['rain'])+'%',24,'Medium','c')
        t(466,319,'Precipitation chance',19,'Medium',width=245)
        t(880,319,'Open-Meteo' if age<1800 else 'Stale forecast',19,'SemiBold','r',158)

    def enyaq(self,h):
        t=self.text
        self.line(461,342,881,342)
        self.symbol(461,361,'car')
        t(513,379,self.labels.get('ev','EV').upper(),27,'Bold',width=131)
        status=h.get('ev_state')
        p=h.get('charge_kw')
        if status=='charging':
            phase='Charging' if p is None else 'Charging · '+fmt(p,1)+' kW'
        elif status=='charging_interrupted': phase='Charge interrupted'
        elif status=='discharging': phase='Discharging'
        elif h.get('cable')=='on': phase='Plugged in'
        elif h.get('cable')=='off': phase='Unplugged'
        else: phase='Unavailable'
        t(883,379,phase,26,'Medium','r',234)
        t(460,433,fmt(h.get('charge'))+'%',51,'SemiBold',width=128)
        self.meter(598,428,135,h.get('charge'))
        t(883,434,fmt(h.get('range_km'))+' km',34,'SemiBold','r',142)

    def clock(self,dt):
        t=self.text
        t(1134,69,dt.strftime('%H:%M'),141,'SemiBold','c',399)
        t(1134,154,dt.strftime('%A, %d %B').replace(' 0',' '),32,'Medium','c',398)

    def printer(self,h,prefix,label,top):
        t=self.text
        def field(name):return h.get(prefix+'_'+name)
        s=field('status')
        if field('online')=='off': s='offline'
        elif field('error')=='on': s='failed'
        pct=field('progress')
        state={'running':'Printing','finish':'Complete','offline':'Offline','init':'Starting',
               'failed':'Error','pause':'Paused','idle':'Idle','prepare':'Preparing','slicing':'Slicing'}.get(s,'Unavailable')
        if s in ('running','pause') and pct is not None: state+=' '+fmt(pct)+'%'
        self.line(932,top,1334,top)
        self.symbol(932,top+20,'printer')
        t(980,top+38,label,28,'Bold',width=171)
        t(1334,top+38,state,28,'SemiBold','r',175)
        known=s in ('running','pause','finish','prepare','slicing')
        self.meter(934,top+69,400,pct if known else None)
        layer=field('layer')
        total=field('layers')
        if known and layer is not None and total is not None and total>0:
            detail='Layer '+fmt(layer)+' / '+fmt(total)
        else: detail='Bambu Lab'
        t(934,top+109,detail,25,'Medium',width=210)
        eta=duration(field('hours')) if s=='running' else ''
        bed='Bed '+fmt(field('bed'))+' °C' if field('bed') is not None and s!='offline' else ''
        t(1334,top+109,eta or bed,25,'SemiBold','r',172)

def draw(h,w,now,family='original',labels=None):
    labels = labels or {}
    p=Panel(family,labels)
    age=now-h.get('ts',0)
    if age>900 or age < -60:
        h,age={},1e10
    p.line(434,17,434,463)
    p.line(907,17,907,463)
    p.house(h,age)
    p.weather(w,now)
    p.enyaq(h)
    p.clock(datetime.fromtimestamp(now))
    p.printer(h,'p3c',labels.get('p3c','Printer 1').upper(),192)
    p.printer(h,'a1',labels.get('a1','Printer 2').upper(),336)
    return p.img

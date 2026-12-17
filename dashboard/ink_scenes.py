"""One-bit, data-aware scenes. Rendering requires no network or device access."""
from datetime import datetime
from functools import lru_cache
import math
import re
from textwrap import wrap
from urllib.parse import urlsplit


from PIL import Image, ImageOps

from .board_art import Sketch, bez, pol


def _plot(t, x, y, w, h, size):
    return Sketch(t.d, (x*t.w, y*t.h, w*t.w, h*t.h), size)


def _box(t, x, y, w, h, ink=0):
    t.d.rectangle((round(x*t.w), round(y*t.h), round((x+w)*t.w), round((y+h)*t.h)), ink)


def _rule(t, y, x=.017, end=.983, thick=2):
    t.d.line((round(x*t.w), round(y*t.h), round(end*t.w), round(y*t.h)), 0, thick)


def _divider(t, x, top, bottom):
    t.d.line((round(t.w*x), round(t.h*top), round(t.w*x), round(t.h*bottom)), 0, 2)


def _short(text, size):
    value = ' '.join(str(text).split())
    if len(value) <= size:
        return value
    first = value[:size-1]
    stop = first.rfind(' ')
    return (first[:stop] if stop > size*.65 else first).rstrip(' ,;:.-')+'…'


def _text_block(t, text, x, y, w, h, limit, role='value', left=True):
    """Choose a balanced wrap based on the ink box, with a hard height limit."""
    from .ink_render import _font
    # Shorten a long feed item before it would shrink into illegible type.
    size = max(8,min(h*t.h/limit,.068*t.h))
    budget = max(16,min(245,round(w*t.w*limit/(.61*size))))
    value = _short(text, budget)
    if not value:
        return
    font = _font(t.s['font'] if role == 'value' else t.s['label'], t.s['weight'], 40)
    lines, best = [value], 0
    words = wrap(value, 34, break_on_hyphens=False)
    words = [word for line in words for word in line.split()]
    # Use the same type size throughout an article, biased toward balanced lines.
    widths = [font.getbbox(word)[2]+10 for word in words]
    for n in range(1, limit+1):
        candidate = []
        offset = 0
        for remain in range(n,0,-1):
            if offset >= len(words):
                break
            ideal = sum(widths[offset:])/remain
            j = offset+1
            used = widths[offset]
            while j<len(words) and (remain==1 or used+widths[j]*.5 <= ideal):
                used += widths[j]
                j += 1
            candidate.append(' '.join(words[offset:j]))
            offset = j
        if max(map(len, candidate)) > 105:
            continue
        width = max(font.getbbox(s)[2] for s in candidate)
        score = min(w*t.w/max(1,width), h*t.h/(len(candidate)*43))
        if len(candidate)>1 and len(candidate[-1]) < len(candidate[0])*.45:
            score *= .83
        # Fewer lines are easier to scan when the type would be almost as large.
        if score > best*1.15:
            lines, best = candidate, score
    if len(lines[0]) > 105:
        lines = wrap(value, 65, break_on_hyphens=False)[:limit]
        lines[-1] = lines[-1][:61].rstrip()+'…'
    step = min(h/len(lines), max(h/limit, best*43/t.h))
    origin = y+(h-step*len(lines))*.5
    for i, line in enumerate(lines):
        t.text(line, x, origin+step*(i+.5), w, step*.786, role, 'l' if left else 'c')


def _when(ts, dt):
    if not isinstance(ts, (float, int)) or not 0 < ts < 4_102_444_800:
        return ''
    then = datetime.fromtimestamp(ts)
    return then.strftime('%H:%M' if then.date()==dt.date() else '%d %b %H:%M')


def _tree(p, x, y, size):
    p.line(x,y-size,x,y,max(1.4,size*.044))
    for i in range(5):
        top = y-size*(1-i*.147)
        w = size*(.084+i*.037)
        p.poly([(x,top),(x-w,top+size*.329),(x,top+size*.295),(x+w,top+size*.329)])


def _sun(p, x, y, radius, lit=True):
    if not lit:
        p.dot(x,y,radius)
        p.dot(x-radius*.38,y-radius*.28,radius*.83,255)
        return
    p.dot(x,y,radius,255,0,3)
    for i in range(24):
        p.path([pol(x,y,radius+6,i*15),pol(x,y,radius+12+7*(i%2),i*15)],2)


def _birds(p, x, y, size):
    for u,v,s in [(0,0,1),(1.85,-.74,.65),(3.21,.24,.73)]:
        a,b,k = x+u*size,y+v*size,s*size
        p.path([(a-k,b-k*.32),(a-k*.26,b-k*.21),(a,b),(a+k*.32,b-k*.35),(a+k,b-k*.52)],2.4)


def _landscape(p, lit=True):
    """A lakeside relief print, 640 by 320."""
    _sun(p,435,76,39,lit)
    _birds(p,275,54,16)
    # Thin layers of distant ranges and carved white scree.
    rear = [(0,120),(66,98),(102,115),(147,101),(211,122),(263,91),
            (288,112),(334,99),(398,141),(464,110),(490,121),(525,87),(572,105),(640,64)]
    p.poly(rear+[(640,185),(0,185)])
    for i in range(48):
        x = i*13
        p.line(x,180,x+17,138,2,255)
    summits = [(0,160),(62,92),(112,110),(177,40),(232,102),(255,98),
               (316,149),(365,168),(446,140),(479,150),(555,102),(640,144)]
    p.path([(max(6,min(634,x)),y) for x,y in summits],9,255)
    p.poly(summits+[(640,194),(0,194)])
    p.poly([(92,139),(177,40),(220,90),(183,73),(191,112),(170,85),
            (133,142),(150,100),(123,115),(133,96)],255)
    p.path([(max(2,min(638,x)),y) for x,y in summits],3)
    p.poly([(196,96),(236,133),(214,121),(248,166),(213,140)],255)
    p.poly([(11,150),(62,93),(77,103),(57,107),(44,132),(40,121)],255)
    p.poly([(480,157),(554,103),(533,128),(547,123),(511,154),(527,132)],255)
    for i in range(29):
        x = 149+i*4
        p.line(x,155+i%4*3,x+9,174+(i*11)%17,1.8,255)
    # Forest-lined shores, engraved reflections and a tiny sailing boat.
    for i in range(72):
        _tree(p, 9+i*8.7,201, 16+(i*23)%17)
    p.solid(0,192,640,205)
    for i in range(10):
        y = 209+i*8
        for j in range(7):
            x = 9+(j*97+i*54)%570
            p.line(x,y,x+14+(i*j*7)%39,y,1.8)
    p.poly([(0,194),(129,203),(193,225),(128,229),(186,249),(225,263),(0,279)])
    p.poly([(640,194),(521,208),(454,221),(578,223),(519,247),(640,244)])
    p.poly([(0,217),(135,253),(203,267),(281,302),(401,289),(527,242),(640,222),(640,320),(0,320)])
    for x,y,h in [(607,241,119),(578,248,224),(542,269,142),(509,271,76),
                  (466,282,52),(53,244,205),(82,252,137),(132,254,91),(157,261,51)]:
        _tree(p,x,y,h)
    p.poly([(309,246),(375,246),(366,254),(322,254)])
    p.poly([(341,187),(341,242),(309,242)])
    p.poly([(346,194),(346,242),(374,242)])
    p.line(341,183,341,248,2)
    p.line(315,258,363,258,3)
    p.line(330,264,352,264,2)
    for i in range(21):
        x = (i*71)%600
        p.line(x,308-i%3*7,x+6,300-i%3*7,2,255)


def _engraving(p, title, lit):
    """Match category cues to original, locally drawn spot illustrations."""
    if re.search(r'\b(train|rail|railway|coast|travel|trains|transport)\b',title,re.I):
        _sun(p,486,91,47,False)
        for x,y in [(42,122),(168,85),(87,38),(430,43),(554,112),(361,66)]:
            p.line(x-8,y,x+8,y,3)
            p.line(x,y-8,x,y+8,3)
        p.poly([(5,204),(155,119),(200,135),(287,72),(364,157),(432,135),(630,200)])
        p.poly([(226,150),(288,73),(319,118),(285,103),(284,128),(275,112)],255)
        p.solid(5,181,635,193,255)
        for x in (25,191):
            p.solid(x,182,x+155,242)
            for j in range(6):
                p.solid(x+9+24*j,195,x+22+24*j,215,255)
        p.solid(357,159,457,242)
        p.solid(347,152,469,167)
        p.solid(458,191,555,242)
        p.solid(509,157,531,202)
        p.solid(500,150,539,163)
        p.solid(377,177,436,201,255)
        p.poly([(553,214),(598,244),(546,244)])
        for x in (61,148,222,316,396,459,517):
            p.dot(x,243,22,0,255,4)
            p.dot(x,243,6,255)
        p.line(16,270,624,270,8)
        for x in range(34,613,26):
            p.line(x,278,x,291,8)
        return
    if re.search(r'\b(launch|moon|space|stars|observatory|planet|science|orbit)\b',title,re.I):
        p.dot(318,152,127)
        for i in range(6):
            p.line(276+i*21,102-i*9,209+i*21,155-i*8,3,255)
        for x,y,r in ((140,56,12),(586,62,16),(520,212,14),(71,192,10),(221,285,11)):
            p.poly([(x,y-r),(x+4,y-3),(x+r,y),(x+3,y+3),(x,y+r),
                    (x-3,y+3),(x-r,y),(x-3,y-3)])
        ring = [(320+293*math.cos(i*.04),155+47*math.sin(i*.04)-94*math.cos(i*.04)) for i in range(159)]
        p.path(ring[:79],24,255)
        p.path(ring[:79],11)
        p.path(ring[79:],9)
        return
    _landscape(p,lit)


@lru_cache(maxsize=3)
def _qr(url):
    """Only produce a bounded QR for an actual HTTP article, never a fake code."""
    if not isinstance(url,str) or len(url)>360 or any(ch.isspace() for ch in url):
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme not in ('https','http') or not parts.hostname or parts.username is not None:
            return None
        import qrcode
        qr = qrcode.QRCode(box_size=1, border=4)
        qr.add_data(url, optimize=0)
        qr.make(fit=True)
        return qr.make_image().get_image().convert('L')
    except (ImportError, ValueError, UnicodeError):
        return None


def _post(t):
    dt, txt = t.dt, t.text
    feed = t.series.get('news', [])
    stories = [row for row in feed[:12] if isinstance(row,dict) and row.get('title')] if isinstance(feed,list) else []
    state = t.series.get('newsStatus') or {}
    condition = state.get('state')
    cached = condition not in ('live', 'ok', None)
    stamp = _when(state.get('ts'), dt)
    status = ('Cached' if cached else 'Updated')+' '+stamp if stories else 'Headlines'
    name = t.title or 'Paperboard Post'
    lead = stories[0] if stories else {}
    empty = {'empty':'No matching stories','pending':'Fetching headlines',
             'unavailable':'News unavailable'}
    title = str(lead.get('title') or empty.get(condition,'Choose your news sources'))
    source = _short(lead.get('source') or ('Connect a feed' if not stories else 'News'),26)
    published = _when(lead.get('ts'), dt)
    if t.w<605 or t.h<204 or t.w<t.h*1.65:
        t.strip(name,'list',dt.strftime('%H:%M'),.21)
        _text_block(t,title,.051,.24,.898,.48,3)
        txt(('Cached · ' if cached else '')+source,.05,.852,.66,.111,'label','l')
        txt(published,.947,.852,.221,.093,'body','r')
        return
    _rule(t,.017)
    txt(name,.5,.111,.478,.142)
    txt(dt.strftime('%A').upper(),.022,.072,.213,.051,'header','l')
    txt(dt.strftime('%d %B %Y'),.022,.144,.212,.05,'body','l')
    txt(dt.strftime('%H:%M'),.976,.065,.18,.064,'header','r')
    txt(status.strip(),.976,.146,.226,.045,'body','r')
    _rule(t,.204,thick=4)
    _rule(t,.22,thick=1)
    _rule(t,.979)
    if not stories:
        _landscape(_plot(t,.025,.265,.405,.655,(640,320)), t.lit)
        txt(title,.469,.411,.5,.123,'value','l')
        detail = {'empty':'Try a different topic or add another feed.',
                  'pending':'Your first edition will appear shortly.',
                  'unavailable':'Check your news feeds and network connection.'}
        txt(detail.get(condition,'Add an RSS or Atom feed in News.'),.47,.596,.499,.062,'label','l')
        _rule(t,.711,.47,.966)
        txt(t.note('event','next') if t.v('event')!='—' else t.note('weather','outside','wind'),
            .47,.824,.489,.086,'body','l')
        return
    secondary = stories[1:3]
    art_x = .484 if secondary else .668
    width = art_x-.05
    _box(t,.019,.276,.104,.077)
    txt('LEAD',.071,.315,.093,.047,'header','c',255)
    txt(source,.14,.314,width-.128,.055,'header','l')
    _text_block(t,title,.018,.378,width,.438,3)
    _rule(t,.849,.02,art_x-.034)
    txt(published or 'Publication time unavailable',.021,.907,width*.5,.055,'body','l')
    qr = _qr(lead.get('url')) if isinstance(lead.get('url'),str) else None
    size = min(.336*t.h,.216*t.w)
    mult = int(size/qr.width) if qr is not None else 0
    center = art_x+.116
    if mult >= 2:
        side = qr.width*mult
        scaled = qr.resize((side,side),0)
        t.im.paste(ImageOps.invert(scaled) if getattr(t,'dark',False) else scaled,
                   (round(t.w*center-side/2),round(t.h*.787-side/2)))
        txt('Read story',art_x-.073,.907,width*.42,.051,'header','r')
        p = _plot(t,art_x-.067,.879,.036,.055,(44,24))
        p.path([(1,12),(41,12)],3)
        p.path([(30,2),(41,12),(30,22)],3)
        _engraving(_plot(t,art_x,.246,.232,.355,(640,320)),title,t.lit)
    else:
        _engraving(_plot(t,art_x,.285,.232,.529,(640,320)),title,t.lit)
        txt('From '+source,center,.867,.222,.06,'body')
    if secondary:
        _divider(t,.731,.255,.942)
        for i,item in enumerate(secondary):
            span = .696/len(secondary)
            top = .255+i*span
            origin = _short(item.get('source') or 'More news',15)
            txt(origin,.752,top+.043,.144,.051,'header','l')
            txt(_when(item.get('ts'),dt),.977,top+.043,.074,.037,'body','r')
            _text_block(t,item['title'],.752,top+.098,.226,span-.132,4)
            if i<len(secondary)-1:
                _rule(t,top+span,.752,.979)
    else:
        txt(source,.954,.912,.259,.045,'body','r')


def _postmark(t):
    key = t.t.get('asset') or 'daily-album'
    image = t.photo_image(key) if key in t.photos else None
    caption = t.title or ('A moment in time' if image is not None else 'The quiet shore')
    if t.w < 550 or t.h < 200 or t.w < t.h*1.6:
        if image is None:
            _landscape(_plot(t,.02,.02,.96,.711,(640,320)),t.lit)
        else:
            from .ink_render import _paste
            _paste(t.im,image,0,0,t.w,t.h*.748,'cover' if t.t.get('cover') else 'contain')
        t.text(caption,.032,.863,.584,.139,'value','l')
        t.text(t.dt.strftime('%d %b'),.963,.869,.28,.111,'label','r')
        return
    # Airmail edge and print border.
    for edge in (0,t.h-1):
        sign = 1 if edge==0 else -1
        for x in range(0,t.w,30):
            t.d.polygon([(x,edge),(x+14,edge),(x+21,edge+sign*8),(x+7,edge+sign*8)],0)
    left, top = int(t.w*.02), int(t.h*.061)
    right, bottom = int(t.w*.598), int(t.h*.939)
    t.d.rectangle((left-4,top-4,right+4,bottom+4),outline=0,width=2)
    if image is not None:
        from .ink_render import _paste
        _paste(t.im,image,left,top,right-left,bottom-top,'cover' if t.t.get('cover') else 'contain')
    else:
        # Scale only the original vector drawing, so it cannot bleed into the card.
        _landscape(Sketch(t.d,(left+2,top+2,right-left-4,bottom-top-4),(640,320)),t.lit)
    p = _plot(t,.792,.054,.187,.347,(246,162))
    for i in range(4):
        p.path([(x,45+i*17+8*math.sin(x*.067)) for x in range(6,143,2)],3)
    p.dot(163,81,74,255,0,4)
    p.dot(163,81,66,255,0,1.7)
    p.dot(187,66,19)
    _tree(p,152,117,85)
    _tree(p,180,117,58)
    p.line(120,117,204,117,3)
    _birds(p,123,68,6)
    t.text('POSTMARK',.633,.143,.155,.055,'header','l')
    t.text(t.dt.strftime('%Y'),.634,.245,.121,.068,'body','l')
    _text_block(t,caption,.632,.388,.344,.227,2)
    _rule(t,.666,.632,.97)
    t.text(t.dt.strftime('%A, %d %B'),.632,.745,.339,.077,'label','l')
    detail = t.note('weather','outside')
    t.text(detail if detail!='—' else t.dt.strftime('%H:%M'),.632,.863,.33,.061,'body','l')

# Original sprites. Dots cut through to the level, pluses are solid paper.
_ROBOT = (
    '........##........',
    '........##........',
    '.........#........',
    '....##########....',
    '...#++++++++++#...',
    '..#+##########+#..',
    '.##+###++##++#+##.',
    '.##+###++##++#+##.',
    '..#+##########+#..',
    '...#++++++++++#...',
    '....##########....',
    '..####++++++####..',
    '.#++##++##++##++#.',
    '.#++##++++++##++#.',
    '..##############..',
    '.....##....##.....',
    '...####....####...',
)
_FLAG = ('##......','########','##+##+##','###++###','##+##+##','########',
         '##......','##......','##......','##......','####....')
_CLOUD = ('.....####......','....#++++#.....','..##++++++###..','.#+++++++++++#.',
          '#+++++++++++++#','###############')
_STAR = ('..#..','.###.','#####','.###.','..#..')


def _sprite(p, rows, x, y, px, ink=0):
    """Center on x, anchor at the ground y. Group pixels into horizontal runs."""
    for j, line in enumerate(rows):
        for group in re.finditer(r'#+|\++',line):
            a = x+(group.start()-len(line)*.5)*px
            b = y+(j-len(rows))*px
            color = ink if group[0][0]=='#' else 255-ink
            p.solid(a,b,a+len(group[0])*px,b+px,color)


def _print_state(t, key):
    from .ink_render import _value
    status = t.v(key+'status')
    raw = status.lower()
    pct = t.n(key+'pct')
    if pct is not None and not 0 <= pct <= 100:
        pct = None
    offline = _value(t.data,key+'online') is False or raw in ('offline','disconnected','unavailable')
    if offline:
        return 'Offline', None, 'missing'
    if _value(t.data,key+'error') is True or raw in ('error','failed','fault'):
        return 'Check printer', pct, 'fault'
    if raw in ('—','unknown') and pct is None:
        return 'No data', None, 'missing'
    if raw in ('idle','standby','ready','sleeping'):
        return 'Idle', None, 'idle'
    if raw in ('cancelled','canceled','stopped'):
        return status, None, 'idle'
    if raw in ('done','finish','finished','complete','completed','success'):
        return 'Complete', 100, 'done'
    if raw in ('paused','pause'):
        return 'Paused', pct, 'pause'
    return status if status!='—' else 'Progress', pct, 'moving'


def _track(t, x, y, w, h, pct, action, night):
    # The course endpoints always coincide with 0 and 100 percent.
    p = _plot(t,x,y,w,h,(784,131))
    ink, paper = (255,0) if night else (0,255)
    if night:
        _box(t,x,y,w,h,0)
    for i in range(6):
        start = 8+i*124
        size = [42,68,35,51,70,39][i]
        dots = [(start,101)]
        for j in range(0,size,7):
            dots.extend([(start+j,101-j),(start+j+7,101-j)])
        for j in range(size,0,-7):
            dots.extend([(start+2*size-j,101-j),(start+2*size-j+7,101-j)])
        p.path(dots,2,ink)
    for j in (96,266,496,657):
        if night:
            _sprite(p,_STAR,j,22+(j%19),2.2,ink)
        else:
            _sprite(p,_CLOUD,j,32+(j%12),3,ink)
    for j in (145,349,389,568,699):
        p.solid(j,89,j+7,99,ink)
        for i in range(3):
            m = i*5
            p.solid(j-3-m,62+i*9,j+10+m,73+i*9,ink)
    _sprite(p,_FLAG,753,102,5.7,ink)
    p.line(0,103,784,103,4,ink)
    p.line(0,122,784,122,3,ink)
    location = 48+660*(min(100,max(0,pct or 0))/100)
    for j in range(4,774,16):
        if pct is not None and j < location:
            p.solid(j,108,j+11,117,ink)
        else:
            p.line(j,113,j+8,113,2,ink)
    if action=='missing':
        # A broken lead prevents an offline machine looking like a fresh job.
        p.solid(280,28,502,101,paper)
        p.path([(292,75),(339,75),(339,58),(368,58)],5,ink)
        p.path([(485,75),(437,75),(437,58),(418,58)],5,ink)
        p.solid(350,42,370,76,ink)
        p.solid(416,42,437,76,ink)
        for b in (49,66):
            p.line(370,b,382,b,5,ink)
        p.line(407,33,388,82,5,ink)
        return
    # A paper halo prevents the skyline obscuring the robot at any progress.
    p.solid(location-39,29,location+39,101,paper)
    _sprite(p,_ROBOT,location,101,4,ink)
    if action=='done':
        for dx,dy in ((-41,37),(-65,65),(24,21)):
            _sprite(p,_STAR,location+dx,dy,2.6,ink)
    elif action in ('idle','pause','fault'):
        p.solid(location+38,17,location+91,68,paper)
        if action=='idle':
            p.path([(104,34),(120,34),(104,51),(120,51)],4,ink)
            p.path([(122,17),(134,17),(122,27),(134,27)],3,ink)
        else:
            for dx in ((52,68) if action=='pause' else (60,)):
                p.solid(location+dx,21,location+dx+7,45 if action=='fault' else 56,ink)
            if action=='fault':
                p.solid(location+60,50,location+67,56,ink)


def _quest(t):
    large = t.w >= 650 and t.h >= 236 and t.w >= t.h*1.6
    txt = t.text
    if large:
        t.pixel(t.title or 'PRINT QUEST',.196,.082,.343,.085)
        txt(t.note('workshop','grid'),.498,.081,.294,.062,'label')
        txt(t.dt.strftime('%H:%M'),.97,.081,.193,.083,'value','r')
        _rule(t,.16,thick=3)
    else:
        t.strip(t.title or 'Print Quest','printer', t.dt.strftime('%H:%M'), .196)
    for index,key in enumerate(('p1','p2')):
        top = (.172 if large else .218)+(.412 if large else .384)*index
        status,pct,action = _print_state(t,key)
        progress = f'{pct:.0f}%' if pct is not None else '—'
        device = t.device(key)
        if large:
            txt(device,.026,top+.065,.227,.069,'header','l')
            if pct is not None:
                t.pixel(progress,.138,top+.216,.218,.124)
                txt(status,.026,top+.344,.218,.051,'label','l')
            else:
                txt(status,.028,top+.205,.229,.113,'value','l')
                txt({'missing':'Check connection','idle':'No active job','fault':'Job fault'}.get(action,'No progress data'),
                    .028,top+.33,.224,.046,'body','l')
            if action not in ('missing','idle'):
                data = [('Layer',t.v(key+'layer')),('Bed',t.v(key+'bed')),
                        ('Nozzle',t.v(key+'nozzle')),('Finish',t.v(key+'finish'))]
                for i,(title,val) in enumerate(data):
                    x = .279+i*.18
                    txt(title,x,top+.054,.068,.046,'label','l')
                    txt(val,x+.073,top+.054,.091,.052,'value','l')
            elif action=='idle':
                txt('Waiting for the next print',.282,top+.054,.62,.052,'label','l')
            else:
                txt('Choose a printer in Connections',.282,top+.054,.68,.052,'label','l')
            _track(t,.274,top+.106,.705,.267,pct,action,index==1)
        else:
            txt(device,.048,top+.089,.47,.096,'header','l')
            txt(status,.05,top+.23,.461,.082,'body','l')
            txt(progress if pct is not None else '',.95,top+.152,.359,.148,'value','r')
            t.meter(pct,.05,top+.314,.9,.04,'blocks')
        if not index:
            _rule(t,top+.399 if large else top+.377)


def _quay(p, passed, failed, prs, review):
    """Harbor drawing. The raised bascule corresponds to a passing workflow."""
    _birds(p,355,37,15)
    p.dot(463,71,41,255,0,3)
    for i in range(6):
        p.line(399+i*4,80+i*6,522-i*2,80+i*6,2)
    # Warehouses and gantry on the far bank.
    for j in range(5):
        x = 58+j*53
        p.poly([(x,155),(x,109),(x+44,86+j%3*8),(x+44,104),(x+53,104),(x+53,155)])
        for r in (112,128):
            for c in range(4):
                p.solid(x+c*11+6,r,x+c*11+11,r+7,255)
    p.line(4,152,698,152,3)
    p.line(72,151,72,30,9)
    p.path([(27,48),(76,16),(220,35),(221,48),(27,48)],5)
    p.path([(28,47),(222,35),(68,34),(220,48)],3)
    p.path([(69,25),(129,46),(75,42),(72,115),(119,50)],4)
    p.solid(20,44,45,68)
    p.solid(55,33,88,58)
    p.solid(63,38,83,48,255)
    p.line(199,49,199,78,3)
    p.path([(193,78),(199,84),(205,78)],3)
    # Lock and the striped beacon.
    p.solid(551,179,697,214)
    for x in range(555,690,16):
        p.line(x,208,x+7,188,2,255)
    p.poly([(593,178),(604,62),(637,62),(649,178)])
    for y in (89,135):
        p.poly([(601-(y-89)*.1,y),(638+(y-89)*.1,y-9),
                (640+(y-89)*.1,y+11),(599-(y-89)*.1,y+20)],255)
    p.solid(592,58,649,68)
    p.box(602,32,638,58,255,0,4)
    p.poly([(596,32),(620,16),(645,32)])
    p.dot(621,14,4)
    for i in (-1,1):
        for k in (-1,1):
            p.line(620+24*i,45+k*4,620+i*52,45+k*12,2)
    if failed:
        p.line(611,37,630,53,5)
        p.line(630,37,611,53,5)
    elif passed:
        p.path([(608,43),(616,51),(632,37)],4)
    # Up when passing, visibly down for failed or unknown states.
    p.dot(557,178,13)
    p.dot(557,178,5,255)
    if passed:
        p.path([(560,182),(535,58),(517,60),(553,182)],5)
        p.line(514,56,540,55,6)
        p.line(536,76,526,128,2)
    else:
        p.solid(396,163,550,183)
        for x in range(401,535,24):
            p.line(x,179,x+10,166,5,255)
    # Shift the ship towards the exit after a successful build.
    x = 180 if passed else 61
    p.poly([(x-11,212),(x-11,174),(x+6,174),(x+6,94),(x+71,94),
            (x+71,135),(x+278,135),(x+278,159),(x+318,159),(x+294,212)],255)
    p.poly([(x,179),(x+226,179),(x+243,169),(x+310,169),(x+282,211),(x+18,211)])
    p.solid(x+24,110,x+59,180)
    p.solid(x+18,102,x+65,117)
    p.solid(x+32,82,x+43,102)
    p.line(x+24,92,x+58,92,3)
    for j in range(3):
        p.solid(x+24+j*13,106,x+31+j*13,111,255)
    p.solid(x+20,133,x+66,141)
    p.line(x+23,198,x+273,198,3,255)
    for pos in range(3):
        p.dot(x+258+pos*12,181,3,255)
    # Up to six cargo units stand for open PRs, with hatching for reviews due.
    for i in range(max(0,min(6,int(prs or 0)))):
        a = x+77+(i%3)*48
        b = 144-35*(i//3)
        p.box(a,b,a+44,b+32,255,0,4)
        for j in range(4):
            p.line(a+7+j*8,b+25,a+(13 if i<(review or 0) else 7)+j*8,b+7,3)
    # Foam and reflections.
    for j in range(3):
        p.path([(k,212+j*11+3.6*math.sin(k*.12+j)) for k in range(6,696,4)],2.4)


def _harbor(t):
    txt, value = t.text,t.v
    state = value('build')
    passed = state.lower() in ('success','passed')
    failed = state.lower() in ('failure','failed','timed out','error')
    connected = any(value(k)!='—' for k in ('repo','prs','build','commits'))
    title = t.title or 'Build Harbor'
    subtitle = value('repo') if connected else 'Connect GitHub'
    compact = t.w<620 or t.h<210 or t.w<t.h*1.6
    if compact:
        t.strip(title,'repository',value('time'),.209)
        txt(subtitle,.05,.324,.896,.111,'label','l')
        txt(state if connected else 'No repository',.05,.53,.887,.165,'value','l')
        _rule(t,.692,.048,.952)
        for i,(field,label) in enumerate((('prs','PRs'),('reviews','Reviews'),('issues','Issues'))):
            x = .18+i*.32
            txt(label,x,.776,.272,.075,'label')
            txt(value(field),x,.9,.286,.104)
        return
    txt(title.upper(),.024,.079,.29,.076,'header','l')
    txt(subtitle,.354,.078,.398,.063,'label','l')
    txt(value('time'),.974,.079,.153,.076,'value','r')
    _rule(t,.157,thick=4)
    _divider(t,.607,.192,.955)
    _quay(_plot(t,.017,.195,.572,.526,(704,243)),passed,failed,t.n('prs'),t.n('reviews'))
    if not connected:
        state,info = 'No repository','Choose GitHub in Connections'
    elif state=='—':
        state,info = 'Build unavailable','Check workflow access'
    elif state=='No runs':
        info = 'No workflow runs reported'
    else:
        info = 'Gate open' if passed else 'Check workflow' if failed else 'Gate closed'
        if value('buildTime')!='—':
            info += '  ·  '+value('buildTime')
    _rule(t,.745,.019,.582)
    txt(state,.024,.858,.307,.121,'value','l')
    txt(value('branch') if connected else 'Setup',.58,.817,.223,.058,'header','r')
    txt(info,.58,.916,.263,.05,'body','r')
    # Open work and workflow signals occupy the same read order at any size.
    for i,(label,key) in enumerate((('Open PRs','prs'),('Reviews due','reviews'),
                                    ('Issues','issues'),('This week','commitWeek'))):
        x = .715+.178*(i%2)
        y = .257+.283*(i//2)
        txt(label,x,y,.154,.053,'label')
        txt(value(key),x,y+.132,.156,.133)
    _rule(t,.47,.632,.971)
    _rule(t,.751,.632,.971)
    txt('COMMITS',.633,.821,.128,.041,'header','l')
    txt('Last 7 days',.633,.916,.115,.042,'body','l')
    data = t.series.get('commits',[])
    counts = [max(0,int(r['value'])) for r in data[-7:] if isinstance(r,dict)
              and type(r.get('value')) in (int,float) and 0<=r['value']<=10**8] if isinstance(data,list) else []
    if counts:
        peak = max([1]+counts)
        for i,v in enumerate(counts):
            h = .116*v/peak
            x = .771+i*.03
            _box(t,x,.947-h,.019,max(.004,h))
            txt(v,x+.009,.8-h*.006,.027,.032,'body')
    else:
        txt('No history',.97,.871,.18,.063,'body','r')


def _leaf(p, start, angle, length, width, hollow=False):
    """Engraved leaf with a curved midrib and three slant veins."""
    x,y = start
    end = pol(x,y,length,angle)
    def point(u,v):
        return pol(*pol(x,y,length*u,angle),width*v,angle+90)
    a = bez(start,point(.19,-.83),point(.55,-.85),end,10)
    b = bez(end,point(.67,.66),point(.31,.50),start,10)
    p.poly(a+b,255 if hollow else 0)
    if hollow:
        p.path(a+b,2.6)
    color = 0 if hollow else 255
    p.path(bez(start,point(.37,-.12),point(.55,-.18),point(.87,-.06),8),1.8,color)
    if length>34:
        for i in (.22,.41,.57):
            p.line(*point(i,-.112),*point(i+.117,-.38),1.3,color)


def _branch(p, path, spread, scale=1):
    a = bez(*path,steps=40)
    for i in range(40):
        p.line(*a[i],*a[i+1],(1-i/50)*7*scale)
    for i in range(5,38,4):
        angle = math.degrees(math.atan2(a[i+2][1]-a[i][1],a[i+2][0]-a[i][0]))
        side = -1 if i%8==1 else 1
        length = (55-18*i/40+(i*7)%13)*scale
        _leaf(p,a[i],angle+(32+spread*28)*side,length,(.22+.21*spread)*length,i%3==0)
        if i%8==1:
            x,y = pol(*a[i],length*.46,angle+87)
            p.line(*a[i],x,y,1.6)
            p.dot(x,y,3.5)


def _botanical(p, co2, humidity):
    # Use a continuous visual scale, without implying hard health thresholds.
    openness = .54 if co2 is None else min(1,max(0,(1800-co2)/1400))
    for sign in (-1,1):
        def pos(x,y):
            return 365+sign*x,y
        _branch(p,[pos(10,432),pos(284,428),pos(336,111),pos(74,44)],openness)
        _branch(p,[pos(175,341),pos(256,334),pos(292,257),pos(302,169)],openness,.79)
        _branch(p,[pos(207,185),pos(189,124),pos(149,106),pos(111,104)],openness,.63)
        p.path(bez(pos(25,429),pos(90,384),pos(123,418),pos(152,464)),4)
        p.path(bez(pos(97,410),pos(131,396),pos(169,416),pos(188,442)),2)
        for j in range(3):
            _leaf(p,pos(112+j*14,422+j*10),20+(180 if sign<0 else 0),26,12)
        for j in range(4):
            x,y = pos(137+j*29,429-j*j*6)
            p.dot(x,y,4 if j%2 else 2.7)
    _leaf(p,(364,99),-90,85,23+24*openness)
    _leaf(p,(362,99),-108-41*openness,76,18+16*openness,True)
    _leaf(p,(368,99),-72+41*openness,76,18+16*openness,True)
    # The small humidity frond opens up to five pairs of leaves.
    p.path(bez((364,465),(354,434),(373,401),(365,366)),5)
    n = 0 if humidity is None else min(5,max(1,round(humidity/20)))
    for i in range(n):
        y = 448-i*15
        _leaf(p,(363,y),-31,51-i*5,14-i)
        _leaf(p,(363,y),-149,51-i*5,14-i)


def _grove(t):
    txt, value = t.text,t.v
    co2, humidity = t.n('co2'),t.n('indoorRH')
    heading = t.title or 'Living Grove'
    if t.w<620 or t.h<220 or t.w<t.h*1.82:
        t.strip(heading,'leaf',value('time'),.208)
        txt('Indoor CO2',.05,.349,.565,.093,'label','l')
        txt(value('co2'),.051,.556,.573,.186,'value','l')
        _botanical(_plot(t,.615,.224,.375,.488,(730,480)),co2,humidity)
        _rule(t,.731,.05,.95)
        txt(t.note('living','indoorRH'),.048,.864,.907,.123,'label','l')
        return
    _botanical(_plot(t,.22,.008,.56,.984,(730,480)),co2,humidity)
    txt(heading,.5,.31,.148,.063,'label')
    txt(str(int(co2)) if co2 is not None else '—',.5,.476,.216,.197)
    txt('CO2   ·   ppm',.5,.658,.174,.059,'body')
    for side in (-1,1):
        x = .137 if side<0 else .863
        first,second = (('living','indoorRH') if side<0 else ('bedroom','workshop'))
        for j,key in enumerate((first,second)):
            y = .144+j*.461
            txt(t.label(key),x,y,.231,.079,'label')
            txt(value(key),x,y+.166,.235,.133)
        _rule(t,.46,x-.102,x-.024)
        _rule(t,.46,x+.024,x+.102)
        p = _plot(t,x-.022,.405,.044,.105,(58,46))
        _leaf(p,(29,40),-123,37,16)
        _leaf(p,(29,40),-49,34,12,True)
        _rule(t,.892,x-.106,x+.106)
    txt(t.dt.strftime('%a %d %b')+'   ·   '+t.dt.strftime('%H:%M'),.137,.951,.22,.05,'body')
    txt('Outside   '+value('outside'),.863,.951,.22,.05,'body')


_SCENES = {'paper-post':_post, 'postmark':_postmark, 'print-quest':_quest,
           'build-harbor':_harbor, 'living-grove':_grove}


def draw(tile):
    """Return the native grayscale tile. The outer renderer handles borders and contrast."""
    renderer = _SCENES.get(tile.k)
    if renderer is None:
        return None
    renderer(tile)
    return tile.im

"""One-bit line drawings shared by the modular display profiles."""
import math


def pol(x, y, r, angle):
    a = math.radians(angle)
    return x + r * math.cos(a), y + r * math.sin(a)


def bez(p, a, b, q, steps=30):
    def calc(v, t):
        w = 1 - t
        return w**3*p[v] + 3*w*w*t*a[v] + 3*w*t*t*b[v] + t**3*q[v]
    return [(calc(0,t/steps),calc(1,t/steps)) for t in range(steps+1)]


class Sketch:
    """Draw at the device's native resolution, fitting art inside the tile."""
    def __init__(self, draw, bounds, size):
        x, y, w, h = bounds
        self.d = draw
        self.scale = min(w / size[0], h / size[1])
        self.left = x + (w - size[0]*self.scale)/2
        self.top = y + (h - size[1]*self.scale)/2

    def pt(self, x, y):
        return round(self.left+x*self.scale), round(self.top+y*self.scale)

    def width(self, width):
        return max(1, round(self.scale*width))

    def path(self, pts, w=3, c=0):
        self.d.line([self.pt(*p) for p in pts], fill=c, width=self.width(w), joint='curve')

    def line(self, a, b, c, d, w=2, ink=0):
        self.path(((a, b), (c, d)), w, ink)

    def poly(self, pts, c=0):
        self.d.polygon([self.pt(*p) for p in pts], fill=c)

    def box(self, a, b, c, d, fill=None, line=0, w=2, r=0):
        self.d.rounded_rectangle((self.pt(a,b), self.pt(c,d)), round(r*self.scale),
                                 fill=fill, outline=line, width=self.width(w))

    def solid(self, a, b, c, d, k=0, r=0):
        self.box(a, b, c, d, k, None, 1, r)

    def ell(self, a, b, c, d, fill=None, line=0, w=3):
        self.d.ellipse((self.pt(a,b), self.pt(c,d)), fill=fill, outline=line, width=self.width(w))

    def dot(self, x, y, r, c=0, line=None, w=2):
        self.ell(x-r, y-r, x+r, y+r, c, line, w)

    def arc(self, x, y, r, start, end, w=3, c=0):
        self.d.arc((self.pt(x-r,y-r),self.pt(x+r,y+r)),start,end,c,self.width(w))


def drawprinter(p,x,y,kind):
    # Printer elevation, 172 x 188.
    def ln(*a):
        p.path([(x+i,y+j) for i,j in a],4)
    def box(a,b,c,d,fill=255,w=3,r=2): p.box(x+a,y+b,x+c,y+d,fill,0,w,r)
    def spool(a,b,r):
        p.dot(x+a,y+b,r,255,0,3);p.dot(x+a,y+b,r*.7,0)
        p.dot(x+a,y+b,r*.32,255)
    if kind==0:
        box(10,3,162,39,255,4,7)
        for i in range(4):
            a=23+34*i;box(a,10,a+24,32,0,2)
            p.line(x+a+7,y+11,x+a+7,y+30,2,255)
        box(5,40,168,183,255,4,4)
        box(15,63,158,174,255,3,3)
        p.solid(x+17,y+47,x+60,y+55)
        for i in range(3):p.dot(x+124+i*11,y+51,3)
        ln((22,156),(151,156))
        for a in [30,143]:ln((a,68),(a,156))
        ln((18,86),(155,86))
        box(64,74,100,99,0)
        p.poly([(x+75,y+99),(x+89,y+99),(x+82,y+108)])
        p.poly([(x+50,y+152),(x+53,y+133),(x+65,y+132),(x+65,y+120),(x+79,y+120),(x+79,y+113),(x+95,y+113),(x+95,y+129),(x+113,y+132),(x+118,y+152)])
        for i in range(2):p.line(x+57,y+139+7*i,x+111,y+139+7*i,1.5,255)
        p.solid(x+17,y+183,x+40,y+188);p.solid(x+133,y+183,x+156,y+188)
    else:
        spool(83,23,22)
        ln((84,23),(127,23),(127,50))
        p.path(bez((x+60,y+23),(x+12,y+24),(x+20,y+65),(x+67,y+82)),2.5)
        box(16,51,152,169,255,5,4)
        p.solid(x+29,y+63,x+139,y+167,255)
        ln((30,63),(138,63),(138,166));ln((30,63),(30,166))
        box(9,79,156,91,255)
        box(51,73,78,101,0)
        p.dot(x+64,y+86,6,255)
        p.poly([(x+58,y+100),(x+70,y+100),(x+64,y+107)])
        box(7,166,155,182,0);box(32,146,135,155,255)
        p.solid(x+70,y+155,x+95,y+169)
        box(128,144,169,170,255,3,4)
        p.solid(x+134,y+150,x+163,y+164)
        p.poly([(x+71,y+144),(x+71,y+138),(x+81,y+127),(x+81,y+109),(x+98,y+109),(x+98,y+127),(x+109,y+138),(x+109,y+144)])
        p.solid(x+17,y+180,x+40,y+188);p.solid(x+118,y+180,x+141,y+188)


def vehicle(p,x,y):
    # 525 x 210. A quiet side elevation of an electric SUV.
    line=lambda pts,w=3,k=0:p.path([(x+i,y+j) for i,j in pts],w,k)
    area=lambda pts,k=0:p.poly([(x+i,y+j) for i,j in pts],k)
    circ=lambda u,v,r,k:p.dot(x+u,y+v,r,k)
    body=[(10,150),(12,124),(19,112),(19,84),(22,74),(52,49),(40,35)]
    body+=bez((40,35),(130,15),(242,15),(301,26))
    body+=bez((301,26),(330,33),(371,54),(404,76))
    body+=bez((404,76),(436,80),(472,87),(500,100))
    body+=[(509,112),(510,129),(517,141),(514,162),(497,169),(468,171),(59,171),(23,164),(10,150)]
    area(body,255);line(body,5)
    line(bez((71,28),(121,12),(221,9),(285,21)),3)
    window=[(53,64),(82,40)]+bez((82,40),(151,28),(246,28),(293,38))+bez((293,38),(320,44),(344,58),(381,79))
    window += [(131,77),(84,70),(53,64)]
    area(window)
    area([(131,41),(227,36),(229,71),(146,69)],255)
    area([(242,36),(290,43),(319,54),(353,73),(247,71)],255)
    area([(107,44),(118,42),(131,69),(85,63)],255)
    line([(246,81),(247,129),(254,156)],2.6)
    line([(355,80),(368,103),(364,126),(355,157)],2.6)
    line([(138,79),(140,110),(162,151)],2.6)
    line([(21,111),(147,111),(373,107),(486,100)],2)
    line([(158,147),(351,142)],2.2)
    area([(29,85),(46,86),(89,100),(39,102),(20,93)])
    area([(451,101),(502,104),(509,116),(468,112)])
    area([(332,77),(331,64),(348,61),(357,67),(357,75),(348,80)])
    for i in (161,269):line([(i,91),(i+17,91)],5)
    area([(149,157),(362,154),(379,170),(142,170)])
    for i in (104,422):
        for r,k in [(53,0),(47,255),(43,0),(30,255),(25,0),(21,255),(11,0),(5,255)]:
            if r<50:
                circ(i,159,r,k)
            else:
                p.arc(x+i,y+159,r,165,376,4)
        for a in range(0,360,45):line([pol(i,159,9,a),pol(i,159,24,a+24)],4)
    line([(12,143),(47,143)],5);line([(470,140),(511,141)],5)
    line([(486,149),(511,149)],4)
    line([(2,202),(521,202)],2)


def cabin(p,x,y):
    # Two measured rooms in a schematic section. Door and lights intentionally unlabelled.
    pt0=lambda a,b:(x+a,y+b)
    def line(pts,w=4):p.path([pt0(*a) for a in pts],w)
    def b(a,d,c,e,fill=255,w=3,r=0):p.box(x+a,y+d,x+c,y+e,fill,0,w,r)
    def dot(i,j,r,c):p.dot(x+i,y+j,r,c)
    b(352,11,390,81)
    b(345,6,397,18,0)
    p.poly([pt0(*pt) for pt in [(0,103),(147,0),(311,0),(465,103)]],255)
    line([(0,103),(147,0),(311,0),(465,103)],8)
    line([(15,103),(449,103)],7)
    line([(28,104),(28,359),(434,359),(434,104)],7)
    line([(29,230),(434,230)],6)
    line([(244,104),(244,230)],4)
    # Loft skylight and wall cladding.
    for i in range(3):
        b(168+i*43,35,200+i*43,77,255,3)
        line([(173+i*43,66),(188+i*43,49)],2)
    # Bed, duvet and bedside lamp.
    b(46,157,55,220,0,2,2)
    b(54,182,193,209,255,3,5)
    b(56,167,100,182,255,3,7)
    b(94,175,193,197,255,3,4)
    for a in [60,184]:b(a,210,a+5,221,0)
    b(201,182,231,215)
    line([(216,182),(216,165)],3)
    p.poly([pt0(*pt) for pt in [(204,165),(208,149),(224,149),(228,165)]])
    for i in range(3):
        b(259+52*i,123,302+52*i,211,255,3)
        dot(293+52*i,169,3,0)
    # Sofa, table and leaves.
    b(66,275,211,340,255,4,14)
    b(56,307,223,339,255,3,8)
    for i in range(2):b(73+67*i,300,138+67*i,321,255,3,6)
    for a in [73,193]:b(a,340,a+10,349,0)
    b(234,308,318,316,0)
    for a in [240,307]:line([(a,315),(a,349)],4)
    line([(360,319),(360,257)])
    for a in [0,22]:
        for sg in [-1,1]:
            line([(360,277+a),(360+sg*22,259+a)],3)
            p.ell(x+360+sg*22-9,y+252+a,x+360+sg*22+9,y+268+a,0,0,3)
    b(342,317,379,348,0,3,4)
    line([(0,359),(465,359)],4)
    for i in range(18):line([(20+i*24,365),(12+i*24,374)],2)
    # Sensor positions and clean leader lines.
    for yy in (150,285):
        line([(418,yy),(497,yy)],2.5)
        dot(418,yy,11,255);dot(418,yy,7,0);dot(418,yy,2.4,255)
        dot(496,yy,4,0)


def rack(p,x,y):
    for i in range(3):
        yy=y+22*i
        p.box(x,yy,x+85,yy+17,255,0,2.8,3)
        p.dot(x+10,yy+8,2.8);p.dot(x+21,yy+8,2.8)
        p.line(x+44,yy+8,x+74,yy+8,3)


def fjord(p):
    # Moon, clouds and stars.
    p.dot(1047,108,73);p.dot(1079,86,72,255)
    for x,y,r in [(788,52,5),(907,96,8),(1173,132,6),(1273,45,7),(761,165,6),(881,181,5),(1137,63,3),(1303,159,4),(858,39,3),(1240,96,4)]:
        p.poly([(x,y-r*1.4),(x+r*.24,y-r*.24),(x+r,y),(x+r*.24,y+r*.24),(x,y+r*1.4),(x-r*.24,y+r*.24),(x-r,y),(x-r*.24,y-r*.24)])
    far=[(720,308),(780,255),(827,271),(891,219),(918,229),(948,206),(985,248),(1035,278),(1061,264),(1084,279),(1178,195),(1222,238),(1239,232),(1276,256),(1322,208),(1362,237)]
    p.path(far,3)
    p.path([(811,286),(892,220),(874,247),(891,245),(868,274),(896,266)],2.5)
    p.path([(947,207),(933,240),(949,235),(925,268),(932,261)],2.5)
    p.path([(1178,197),(1153,236),(1163,230),(1144,257),(1176,247),(1186,222),(1213,259)],3)
    p.path([(1027,274),(997,293),(937,319),(862,327)],2.5)
    p.path([(1251,296),(1180,267),(1114,283),(1051,315),(1007,328)],2.5)
    p.path([(1001,293),(928,267),(857,282),(790,324)],2.5)
    p.line(747,330,1359,330,2)
    # Near cliffs and spruce group.
    p.poly([(724,240),(752,251),(782,267),(823,303),(872,309),(918,319),(959,355),(724,355)])
    p.poly([(1165,346),(1210,314),(1253,303),(1286,267),(1315,260),(1359,219),(1359,346)])
    def spruce(x,y,h):
        p.line(x,y,x,y-h,3)
        for i in range(4):
            top=y-h+i*h*.19
            w=h*(.095+i*.027);p.poly([(x,top),(x-w,top+h*.33),(x+w,top+h*.33)])
    for x,y,h in [(735,268,54),(757,277,68),(784,285,45),(802,297,41),(827,310,22),(1270,311,46),(1303,276,54),(1326,261,68),(1347,257,87)]:spruce(x,y,h)
    for i,(a,b,y) in enumerate([(725,976,361),(751,916,373),(784,850,384),(1141,1359,352),(1178,1342,364),(1205,1320,376),(1257,1312,389),(958,1033,341),(1001,1091,356),(981,1123,371),(1036,1061,380),(938,1107,392),(977,1061,402),(1015,1102,414),(974,1085,427),(989,1033,436),(873,939,411),(1130,1180,434),(784,906,447),(1238,1321,457)]):
        p.line(a,y,b,y,2 if i>5 else 3)

"""First-run screen and explicit empty states for incomplete widget profiles."""
from datetime import datetime
import socket
from . import house_panel as ui

def welcome():
    panel=ui.Panel('barlow',{})
    hostname=socket.gethostname().split('.')[0]
    panel.text(58,69,'PAPERBOARD',32,'Bold')
    panel.line(60,118,1300,118,3)
    address='https://'+hostname+'.local'
    width=1238
    try:
        import qrcode
        code=qrcode.QRCode(border=4,box_size=8)
        code.add_data(address)
        qr=code.make_image().convert('1')
        panel.img.paste(qr,(1152-qr.width//2,288-qr.height//2))
        width=895
    except ImportError:
        pass
    panel.text(58,186,'Connect your display',62,'SemiBold')
    panel.text(57,288,address,86,'Bold',width=width)
    message='Scan on the same Wi-Fi to sign in and choose your services.' if width==895 else 'Open on the same Wi-Fi or use the setup window on your computer.'
    panel.text(61,395,message,36,width=width)
    return panel.img

def hints(img, app, state, now, outlook):
    """Use clearly labelled missing data on the device as well as in draft previews."""
    ui_panel=ui.Panel(app.DISPLAY.get('font'),{})
    ui_panel.img=img
    from PIL import ImageDraw
    ui_panel.d=ImageDraw.Draw(img)
    p=ui_panel
    areas=app.dashboard_registry.runtime_region_rects(1360,480,app.SCREEN_REGIONS)
    for slot in app.WIDGET_SLOTS:
        name=app.choose_slot_widget(slot,now)
        if name is None:
            names=[app.dashboard_registry.WIDGET_REGISTRY[w]['label'] for w in app.WIDGET_SLOTS[slot]['widgets']]
            title=' / '.join(names[:2]) or 'No widgets'
            note='Set up in Connections'
        elif name=='sysload' and not state.get('sysload',{}).get('history'):
            title,note='System load','Waiting for Pi statistics'
        elif name=='ping' and not state.get('ping',{}).get('current'):
            title,note='Internet latency','No recent measurement'
        elif name=='crypto' and not state.get('crypto',{}).get('btc_hist'):
            title,note='Crypto prices','No recent prices'
        else:
            continue
        x,y,x2,y2=areas[slot]
        p.d.rectangle((x,y,x2,y2),fill=1)
        p.text(x+5,y+38,title,32,'SemiBold',width=x2-x-14)
        p.text(x+5,y+82,note,24,width=x2-x-14)
    if not state.get('weather',{}).get('current'):
        p.weather(outlook,now)
        p.line(470,342,880,342)
        p.text(675,394,'Local forecast',32,'SemiBold','c')
        p.text(675,441,'Weather location in Connections',21,'Medium','c',387)
    if not state.get('gmail_connected'):
        x,y,x2,y2=areas['gmail']
        p.d.rectangle((x,y,x2,y2),fill=1)
        p.text(x+2,y+32,'Day '+datetime.fromtimestamp(now).strftime('%j').lstrip('0')+' of the year',27,'SemiBold',width=x2-x-8)
    return img

"""Native scene regression tests. No account, screen or network is required."""
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch

from PIL import Image, ImageOps

from dashboard import ink_render as ink, ink_scenes as scenes


DATE = datetime(2026, 6, 18, 11, 22)
HEADLINES = [{'title':'A new observatory opens its doors', 'source':'Science',
              'url':'https://example.org/story', 'ts':DATE.timestamp()}]


def tile(kind, values=None, series=None, size=(1360,480)):
    fields = {k:{'state':'live','value':v} for k,v in {**ink._clock(DATE), **(values or {})}.items()}
    return ink._Tile({'kind':kind}, ink.THEMES[kind], ink.CATALOG['display'],
                     fields, DATE, series or {}, {}, *size)


class NativeScenes(TestCase):
    def test_modular_dimensions_and_no_accounts(self):
        self.assertIsNone(scenes.draw(tile('grove')))
        for key in ('paper-post','postmark','living-grove','print-quest','build-harbor'):
            for w,h,inset in [(3,2,30),(3,8,0),(24,2,30),(24,8,0)]:
                with self.subTest(key=key,width=w,height=h):
                    board = {'layouts':{key:[dict(x=0,y=0,w=w,h=h,kind=key)]},
                             'appearances':{key:{'base':{'inset':inset}}}}
                    image = ink.render(board, {}, DATE.timestamp(), board=key)
                    self.assertEqual((1360,480), image.size)
                    self.assertEqual('1', image.mode)
                    self.assertGreater(min(image.histogram()[0],image.histogram()[-1]),100)

    def test_progress_and_distinct_disconnected_states(self):
        for args, expected in [
            ({}, (None,'missing')),
            ({'p1pct':30,'p1online':False}, (None,'missing')),
            ({'p1status':'Standby','p1pct':100}, (None,'idle')),
            ({'p1status':'Finish'}, (100,'done')),
            ({'p1error':True}, (None,'fault')),
            ({'p1pct':0,'p1status':'Printing'}, (0,'moving')),
            ({'p1pct':42,'p1status':'Paused'}, (42,'pause')),
        ]:
            t = tile('print-quest', args)
            self.assertEqual(scenes._print_state(t,'p1')[1:], expected)
        t.data['p1pct']['state'] = 'stale'
        self.assertIsNone(scenes._print_state(t,'p1')[1])

    def test_artwork_responds_to_readings(self):
        for key,field,a,b,box in [
            ('print-quest','p1pct',10,82,(450,157,1240,258)),
            ('living-grove','co2',550,1620,(425,16,945,104)),
            ('living-grove','indoorRH',15,91,(610,370,750,462)),
            ('build-harbor','build','Passed','Failed',(111,100,770,334)),
            ('build-harbor','prs',0,4,(111,100,770,334))
        ]:
            with self.subTest(scene=key,metric=field):
                def art(value):
                    return scenes.draw(tile(key,{field:value})).crop(box).tobytes()
                self.assertNotEqual(art(a),art(b))

    def test_news_no_fake_links_or_authentication(self):
        for url in (None, '', 'file:///tmp/local', 'https://user@example.org/', 'x'*500):
            self.assertIsNone(scenes._qr(url))
        with patch.object(scenes,'_qr',return_value=None):
            data = dict(news=HEADLINES,newsStatus=dict(state='cached',ts=DATE.timestamp()))
            sample = tile('paper-post',series=data)
            with patch.object(sample,'text',wraps=sample.text) as draw:
                scenes.draw(sample)
                labels = [str(call.args[0]) for call in draw.call_args_list]
                self.assertTrue(any(s.startswith('Cached') for s in labels))
                self.assertNotIn('Read story',labels)

    def test_qr_remains_positive_when_screen_is_dark(self):
        qr = Image.new('L',(41,41),255)
        qr.putpixel((15,15),0)
        regions = []
        with patch.object(scenes,'_qr',return_value=qr):
            for dark in (False,True):
                sample = tile('paper-post',series=dict(news=HEADLINES*3))
                sample.dark = dark
                result = scenes.draw(sample)
                if dark:
                    result = ImageOps.invert(result)
                regions.append(result.crop((765,329,865,429)).tobytes())
        self.assertEqual({0,255},set(regions[0]))
        self.assertEqual(*regions)

    def test_album_image_stays_inside_print_area(self):
        sample = tile('postmark')
        sample.photos['daily-album'] = {}
        with patch.object(sample,'photo_image',return_value=Image.new('1',(2,2),0)) as fetch:
            sample.t['cover'] = True
            image = scenes.draw(sample)
            fetch.assert_called_once_with('daily-album')
            self.assertEqual(0,image.getpixel((400,240)))
            self.assertEqual(255,image.getpixel((830,240)))

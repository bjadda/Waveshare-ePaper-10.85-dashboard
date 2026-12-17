"""One-bit photo output, privacy, local-calendar rotation and legacy behavior."""
import base64
from datetime import datetime
import io
import unittest

from PIL import Image, ImageDraw
from dashboard import ink_render as ink


def photo(key='mine-1', **options):
    bitmap = Image.new('1', (96, 48), 255)
    ImageDraw.Draw(bitmap).rectangle((0, 0, 47, 47), fill=0)
    buf = io.BytesIO()
    bitmap.save(buf, format='PNG')
    return dict(id=key, name='Example', group='Mine',
                src='data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode(),
                **options)


def project(items, tile=None, mode='night'):
    content = tile or dict(kind='picture', asset='mine-1')
    return ink.validate(dict(
        photos=items, layouts={'at-home': [dict(x=0, y=0, w=24, h=8, **content)]},
        displayAll=dict(mode=mode), activeSet='set-1-1',
        sets=[dict(id='set-1-1', label='Home', boards=['at-home'], order=['at-home'], minutes=5)]
    ))


class Photos(unittest.TestCase):
    def test_default_and_opt_in_dark_photos(self):
        for mode, positive, left, right in [('paper', False, 0, 255), ('night', False, 255, 0),
                                            ('night', True, 0, 255), ('paper', True, 0, 255)]:
            source = photo(positive=True) if positive else photo()
            state = project([source], mode=mode)
            self.assertEqual(state['photos'][0], source)
            im = ink.render(state, {}, board='at-home')
            self.assertEqual((im.getpixel((530, 240)), im.getpixel((830, 240))), (left, right))

    def test_readout_preserves_only_the_photo(self):
        card = dict(kind='sensor', readout=dict(format='grid', items=[dict(key='charge')],
                    picture='daily-album', position='before', share=40))
        state = project([photo(positive=True, album=True)], card)
        im = ink.render(state, {'charge': dict(value=60, unit='%', state='live')}, board='at-home')
        self.assertEqual(im.getpixel((180, 240)), 0)
        self.assertEqual(im.getpixel((360, 240)), 255)
        self.assertEqual(im.getpixel((1150, 80)), 0)

    def test_daily_album_skips_unselected_photos_and_keeps_a_local_day(self):
        items = [photo('mine-1'), photo('mine-2', album=True), photo('mine-3', album=True)]
        def selected(when):
            return ink._photo_library(items, datetime.fromisoformat(when))['daily-album']['id']
        self.assertEqual(selected('2026-03-29T00:01'), selected('2026-03-29T23:59'))
        self.assertEqual({selected('2026-03-29T23:59'), selected('2026-03-30T00:01')},
                         {'mine-2', 'mine-3'})
        self.assertNotIn('daily-album', ink._photo_library(items[:1], datetime.now()))
        blank = project(items[:1], dict(kind='picture', asset='daily-album'))
        self.assertEqual(ink.render(blank, {}, board='at-home').mode, '1')

    def test_album_flags_are_booleans_and_photo_ids_are_unique(self):
        for invalid in ([photo(positive='false')], [photo(album=1)], [photo(), photo()]):
            with self.assertRaises(ValueError):
                project(invalid)
        accepted = project([photo(album=True, positive=True, location='omitted')])
        self.assertNotIn('location', accepted['photos'][0])
        self.assertEqual(ink.validate(accepted), accepted)

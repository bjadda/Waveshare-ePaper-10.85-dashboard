"""Native one-bit modules. Synthetic input exercises the same views as a live poll."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from PIL import ImageDraw

from dashboard import boards

NOW = 1_800_000_000


def sample():
    return {
        'home': dict(ts=NOW, grid_w=1024, living_c=18.7, bed_c=22.0,
                     charge=92, range_km=244, cable='on', charge_kw=4.5,
                     p3c_status='running', p3c_progress=24, p3c_hours=1.25,
                     a1_status='finish', a1_progress=100, a1_bed=23),
        'weather': dict(ts=NOW, temp=8.5, code=3, day=False, wind=5.2,
                        hourly=[dict(ts=NOW+i*3600, temp=11, code=i, day=True, rain=19)
                                for i in range(1,9)]),
        'extras': dict(
            ts=NOW, pi=dict(cpu=23, ram=14, uptime=71),
            prices=[dict(ts=NOW+i*3600, price=n) for i,n in enumerate([0, .4, -.3, -.5])],
            lab=[dict(label='Memory',value='29',unit='%')],
            services=[dict(label='Latency',value='11',unit='ms',history=[None, 8, 7, 11])],
            air=[dict(label='Humidity',value='58',unit='%')],
            github=dict(repository='example/demo', prs=42, issues=8, commit='Improve a view', ts=NOW-120),
            codex=dict(short=19,weekly=65),
            events=[dict(ts=NOW+60,title='Meeting'), dict(ts=NOW+4200,title='Review')],
            sensors={'sensor.test':dict(label='Example',value='7.9',unit='kWh')}),
    }


def strings(kind, data, **options):
    """Keep layout tests independent of FreeType versions."""
    tile = boards.Tile((680,480),dict(kind=kind,**options),data,{},NOW)
    with patch.object(ImageDraw.ImageDraw,'text') as text:
        tile.render()
    return [call.args[1] for call in text.call_args_list]


class BoardRenderTests(unittest.TestCase):
    def test_all_ten_templates_use_current_readings_without_mutating_the_sample(self):
        data = sample()
        original = deepcopy(data)
        for key, template in boards.TEMPLATES.items():
            with self.subTest(profile=key):
                live = boards.draw(template['tiles'],data,{},NOW)
                disconnected = boards.draw(template['tiles'],{},{},NOW)
                self.assertNotEqual(live.tobytes(),disconnected.tobytes())
        self.assertEqual(data, original)

    def test_resize_retitle_and_replace_icon_on_every_module(self):
        data = sample()
        for kind, widget in boards.WIDGETS.items():
            with self.subTest(widget=kind):
                custom = dict(kind=kind, x=0, y=0, w=3, h=2, title='Example', icon='coffee')
                for family in ('classic','aldrich','barlow'):
                    conf = dict(display=dict(font=family))
                    frame = boards.draw([custom],data,conf,NOW)
                    self.assertGreater(frame.crop((170,0,1360,480)).getextrema()[0],0)
                    self.assertGreater(frame.crop((0,120,1360,480)).getextrema()[0],0)
                size = (round(widget['w']*1360/24), widget['h']*60)
                a = boards.Tile(size,custom,data,{},NOW).render().tobytes()
                b = boards.Tile(size,dict(custom,icon='none'),data,{},NOW).render().tobytes()
                self.assertNotEqual(a,b)
                self.assertIn('Example',strings(kind, data, title='Example'))

    def test_specific_sensor_is_used_and_a_missing_value_does_not_become_zero(self):
        data = sample()
        self.assertIn('7.9 kWh',strings('sensor',data,sensor='sensor.test'))
        self.assertIn('—',strings('sensor',data,sensor='sensor.other'))
        data['extras']['ts'] -= 181
        self.assertIn('—',strings('sensor',data,sensor='sensor.test'))
        self.assertIn('1.02 kW',strings('grid',data))
        data['home']['ts'] -= 181
        self.assertIn('—',strings('grid',data))

    def test_price_chart_distinguishes_recorded_prices_and_avoids_averaging_over_gaps(self):
        data = sample()
        values = strings('prices',data)
        self.assertIn('Hourly price',values)
        self.assertIn('-0.30',values)
        self.assertTrue(any('-0.40 kr/kWh' in label for label in values))
        data['extras']['price_history'] = True
        data['extras']['prices'] = data['extras']['prices'][::2]
        values = strings('prices',data)
        self.assertIn('Price history',values)
        self.assertNotIn('Lowest two-hour average',values)

    def test_sources_and_unconfigured_fallbacks_are_distinguishable(self):
        data = sample()
        self.assertIn('Meeting', strings('next-event',data))
        self.assertIn('Review', strings('agenda',data))
        self.assertIn('19% used', strings('codex',data))
        self.assertIn('Improve a view', strings('github',data))
        del data['extras']['events'], data['extras']['codex']
        self.assertIn('NEXT FORECAST', strings('next-event',data))
        self.assertIn('LATER FORECAST', strings('agenda',data))
        self.assertIn('Codex usage unavailable', strings('codex',data))
        self.assertNotIn('19% used', strings('codex',data))

    def test_tile_changes_stay_local(self):
        data = sample()
        specs = deepcopy(boards.TEMPLATES['at-home']['tiles'])
        original = boards.draw(specs,data,{},NOW)
        specs[0].update(icon='light',title='New heading')
        updated = boards.draw(specs,data,{},NOW)
        self.assertNotEqual(original.tobytes(),updated.tobytes())
        self.assertEqual(original.crop((340,0,1360,480)).tobytes(),
                         updated.crop((340,0,1360,480)).tobytes())

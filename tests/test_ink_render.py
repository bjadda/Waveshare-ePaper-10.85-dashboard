"""Visual editor contract tests. The Pi must not need a running browser."""
from copy import deepcopy
from datetime import datetime
import io
import json
import base64
import unittest
from unittest.mock import patch

from PIL import Image, ImageChops

from dashboard import ink_render as ink


NOON = int(datetime(2026, 1, 17, 12, 1).timestamp())


def project():
    return dict(layouts=deepcopy(ink.TEMPLATES), displayAll=dict(mode="paper"),
                activeSet="set-1-2", sets=[
                    dict(id="set-1-2", label="Home", boards=["at-home","grove","village"],
                         order=["grove","at-home"], minutes=2, durations={"grove": 3}),
                    dict(id="set-3-4", label="Workshop", boards=["print-bench"],
                         order=["print-bench"], minutes=10)
                ])


def reading(value, unit="", **kw):
    return dict(value=value, state="live", unit=unit, **kw)


def robot_layout():
    return [
        dict(kind="sky-clock", x=0, y=0, w=7, h=8),
        dict(kind="sensor", x=7, y=0, w=17, h=8, title="Vacuum", readout={
            "items": [dict(key=k) for k in ("robotBattery", "robotStatus", "robotArea", "robotTime")],
            "format": "grid"
        })
    ]


class PanelRenderer(unittest.TestCase):
    def test_sleep_preferences_round_trip_separately_from_dark_mode(self):
        source = project()
        del source['displayAll']
        defaults = ink.validate(source)['displayAll']
        self.assertIs(defaults['sleepEnabled'], False)
        self.assertEqual((defaults['sleepStart'], defaults['sleepEnd']), ('23:00', '07:00'))
        for start,end in [('00:00','00:01'), ('23:59','01:00'), ('09:30','15:30')]:
            with self.subTest(start=start,end=end):
                source['displayAll'] = dict(mode='schedule', start='21:00', end='06:00',
                                            sleepEnabled=True, sleepStart=start, sleepEnd=end)
                saved = ink.validate(source)
                self.assertEqual(ink.validate(saved), saved)
                for k,v in source['displayAll'].items():
                    self.assertEqual(saved['displayAll'][k], v)

    def test_sleep_validation_rejects_ambiguous_times_and_nonbooleans(self):
        for invalid in (None, 1, 0, 'false', [], {}):
            with self.subTest(enabled=invalid), self.assertRaises(ValueError):
                ink.validate(dict(project(), displayAll=dict(sleepEnabled=invalid)))
        for key in ('sleepStart','sleepEnd'):
            for invalid in (None, 0, '7:00', ' 07:00', '24:00', '11:60', '1７:00', '07:00:00'):
                with self.subTest(key=key,value=invalid), self.assertRaises(ValueError):
                    ink.validate(dict(project(), displayAll={key:invalid}))
        for enabled in (True,False):
            with self.subTest(enabled=enabled), self.assertRaises(ValueError):
                ink.validate(dict(project(), displayAll=dict(sleepEnabled=enabled,
                                                              sleepStart='12:00', sleepEnd='12:00')))

    def test_editor_catalog_and_all_default_screens(self):
        state = ink.validate(project())
        self.assertEqual(ink.validate(state), state)
        self.assertEqual(len(state["layouts"]), 24)
        self.assertTrue({'living-grove','build-harbor','paper-post','postmark','print-quest'} <= state["layouts"].keys())
        # Changing input values should change each template at the same wall time.
        fields = {k:reading(20, "%") for k in ink.CATALOG["labels"]}
        fields.update(p1status=reading("Printing"),p2status=reading("Idle"),
                      branch=reading("main"),build=reading("Passed"),commit=reading("Build update"),
                      sunrise=reading(400,"min"),sunset=reading(1230,"min"), weather=reading("Rain"))
        series = dict(commits=[dict(ts=NOON-86400*d, value=d%7) for d in range(90,-1,-1)],
                      hourly=[dict(ts=NOON+3600*i,temp=i-2,rain=i*10,code=i*9) for i in range(8)],
                      prices=[dict(ts=NOON+3600*i,value=i-3.5) for i in range(12)],
                      events=[dict(ts=NOON+900*i,title="Calendar") for i in range(4)])
        for name in state["layouts"]:
            with self.subTest(name=name):
                empty = ink.render(state, {}, NOON, board=name)
                live = ink.render(state, fields, NOON, board=name, series=series)
                self.assertEqual((empty.mode, empty.size), ("1",(1360,480)))
                self.assertEqual(live.getextrema(), (0,255))
                self.assertTrue(ImageChops.difference(live,empty).getbbox())

    def test_clock_and_rollover(self):
        state = ink.validate(project())
        order = [ink.select_board(state, NOON+n, start=NOON)
                 for n in [-50,0,179,180,299,300,480]]
        self.assertEqual(order, ["grove","grove","grove","at-home","at-home","grove","at-home"])
        state["activeSet"] = "set-3-4"
        self.assertEqual(ink.select_board(state, NOON+86400, start=NOON), "print-bench")
        state["displayAll"].update(mode="schedule",start="22:00",end="06:00",day="paper")
        for hour, expected in [(22,"night"),(23,"night"),(2,"night"),(6,"paper"),(13,"paper")]:
            self.assertEqual(ink._mode(state["displayAll"],datetime(2026,11,2,hour)), expected)
        state["displayAll"].update(start="09:00",end="17:00")
        self.assertEqual(ink._mode(state["displayAll"],datetime.fromtimestamp(NOON)), "night")
        image = ink.render(state, {}, NOON, board="at-home")
        self.assertEqual(image.getpixel((0,0)), 0)

    def test_stale_and_missing_data_cannot_use_editor_samples(self):
        state = project()
        state["readings"] = {"living": 37.7, "print1":90, "grid":1.2}
        state["layouts"]["at-home"] = robot_layout()
        demo = ink.render(state, {}, NOON, board="at-home")
        saved = ink.validate(state)
        self.assertNotIn("readings", saved)
        stale = dict(robotBattery=dict(value=77, unit="%", state="stale"))
        missing = ink.render(saved, stale, NOON, board="at-home")
        self.assertEqual(missing.tobytes(), demo.tobytes())
        fields = dict(robotBattery=reading(0,"%"), robotStatus=reading("Cleaning"),
                      robotArea=reading(12,"m²"),robotTime=reading(63,"min"))
        self.assertEqual(ink._fmt(fields,"robotTime"),"1h 03m")
        self.assertEqual(ink._fmt(fields,"robotBattery"),"0%")
        self.assertNotEqual(ink.render(saved, fields, NOON, board="at-home").tobytes(), demo.tobytes())

    def test_secondary_device_aliases(self):
        state = ink.validate(project())
        fields = dict(target=reading(80, "%", device="Garage"),
                      p1nozzle=reading(132, "°C", device="North"),
                      p2layer=reading(19, device="South"))
        with patch.object(ink._Tile,"text",autospec=True) as draw:
            ink.render(state,fields,NOON,board="at-home")
        for alias in ("North", "South", "Garage"):
            self.assertIn(alias,[c.args[1] for c in draw.call_args_list])

    def test_custom_readings_all_layouts_and_photo(self):
        state = project()
        tile = dict(kind="sensor",title="My dashboard",x=0,y=0,w=24,h=8)
        buf = io.BytesIO()
        Image.new("1",(32,8),0).save(buf,format="PNG")
        state["photos"] = [dict(id="mine-1",name="Test",
                                src="data:image/png;base64,"+base64.b64encode(buf.getvalue()).decode())]
        state["layouts"]["at-home"] = [tile]
        for layout in ("grid", "list", "focus"):
            tile["readout"] = dict(format=layout,picture="mine-1",share=35,
                                   items=[dict(key="custom_1",size=80,label="Humidity",icon="droplet"),
                                          dict(key="dayPct"),dict(key="time"),dict(key="date")])
            saved = ink.validate(state)
            live = ink.render(saved,dict(custom_1=reading(42,"%")),NOON,board="at-home")
            other = ink.render(saved,dict(custom_1=reading(43,"%")),NOON,board="at-home")
            self.assertTrue(ImageChops.difference(live,other).getbbox())
            self.assertEqual(live.getpixel((128,240)),0)

    def test_theme_font_meter_separators_and_customizations(self):
        state = project()
        fields = dict(charge=reading(55,"%"), p1pct=reading(23,"%"), p2pct=reading(85,"%"))
        for name,style in ink.THEMES.items():
            state["appearances"] = {"at-home":dict(base=style,parts={"2":{"font":1}})}
            with self.subTest(name=name):
                im = ink.render(ink.validate(state),fields,NOON,board="at-home")
                self.assertEqual(im.mode,"1")

    def test_import_blocks_unsafe_input_and_only_keeps_editor_fields(self):
        for change in (
            lambda s:s["sets"][0].update(minutes=0),
            lambda s:s["sets"][1].update(order=["at-home"]),
            lambda s:s["sets"][0].update(order=[]),
            lambda s:s["layouts"]["at-home"][0].update(x=-1),
            lambda s:s["layouts"]["at-home"][0].update(w=25),
            lambda s:s["layouts"]["at-home"].append(dict(kind="sensor",x=0,y=0,w=8,h=4)),
            lambda s:s["layouts"]["at-home"][0].update(icon='" autofocus '),
            lambda s:s["layouts"]["at-home"][1]["readout"]["items"][0].update(icon='../bad'),
            lambda s:s["layouts"]["at-home"][1]["readout"]["items"][0].update(key='__proto__'),
            lambda s:s["displayAll"].update(content=dict(density="unknown")),
            lambda s:s.update(appearances={"at-home":{"base":{"font":10}}}),
            lambda s:s.update(appearances={"at-home":{"base":{"preset":"bad\" id"}}}),
            lambda s:s.update(photos=[dict(id="mine-1",src="https://example.org/image")]),
            lambda s:s.update(names=["<b>markup</b>"]),
        ):
            state = project()
            state["layouts"]["at-home"] = robot_layout()
            change(state)
            with self.assertRaises(ValueError):
                ink.validate(state)
        state = project()
        state["layouts"]["at-home"] = robot_layout()
        state["layouts"]["at-home"][1]["readout"]["items"][0].update(token="omitted")
        state.update(readings=dict(secret="omitted"), appearances={"at-home":{"base":{"color":"omitted"}}})
        state["sets"][0].update(token="omitted")
        self.assertNotIn("omitted",json.dumps(ink.validate(state)))


if __name__ == "__main__":
    unittest.main()

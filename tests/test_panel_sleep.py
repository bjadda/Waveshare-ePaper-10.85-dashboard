"""Exercise the installed main-loop hooks without opening GPIO or accounts."""
import json
import os
import tempfile
import time
import unittest
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch, call

from PIL import Image

import main as app
import paperboard
from dashboard import access, dashboard_config, dashboard_defaults, hub, hub_trial
from dashboard import ink_render, panel_sleep, panel_guard


def at(day, clock):
    return int(datetime.fromisoformat('2026-12-%02dT%s' % (day, clock)).timestamp())


def project():
    return dict(layouts=ink_render.TEMPLATES, activeSet='home',
                displayAll=dict(mode='night',sleepEnabled=True,sleepStart='22:00',sleepEnd='07:00'),
                sets=[dict(id='home',label='Home',boards=['at-home','daylight'],
                           order=['at-home','daylight'],minutes=5,durations={})])


class Schedule(unittest.TestCase):
    def setUp(self):
        self.doc = dict(enabled=True,project=project())
        self.settings = self.doc['project']['displayAll']

    def test_overnight_edges_still_apply_to_classic(self):
        self.assertFalse(panel_sleep.scheduled(self.doc,at(1,'21:59:59')))
        self.assertTrue(panel_sleep.scheduled(self.doc,at(1,'22:00:00')))
        self.doc['enabled']=False
        self.assertEqual(panel_sleep.window(self.doc,at(2,'06:59:59')),
                         (at(1,'22:00:00'),at(2,'07:00:00')))
        self.assertFalse(panel_sleep.scheduled(self.doc,at(2,'07:00:00')))

    def test_daytime_and_legacy(self):
        self.settings.update(sleepStart='10:45',sleepEnd='12:15')
        self.assertTrue(panel_sleep.scheduled(self.doc,at(2,'10:45:00')))
        self.assertFalse(panel_sleep.scheduled(self.doc,at(2,'12:15:00')))
        for doc in ({},dict(project=None),dict(project={}),dict(project=dict(displayAll={} ))):
            self.assertFalse(panel_sleep.scheduled(doc,at(2,'04:00:00')))

    def test_clock_jump_skips_missing_alarm_and_stops_after_edit(self):
        clock=hub_trial.PanelClock(Mock(),lambda:self.doc)
        begin=at(2,'03:00:00')
        clock.sleep_window=panel_sleep.window(self.doc,begin)
        with patch.object(time,'time',side_effect=[begin,at(2,'07:14:00')]), \
                patch.object(time,'sleep') as sleep:
            clock.wait(time.monotonic())
            sleep.assert_called_once_with(1)
        self.settings['sleepEnabled']=False
        with patch.object(time,'time',return_value=begin), patch.object(time,'sleep') as sleep:
            clock.wait(time.monotonic())
            sleep.assert_not_called()

    @unittest.skipUnless(hasattr(time,'tzset'),'Unix timezone simulation')
    def test_dst_spring_gap_and_fall_repeat_in_oslo(self):
        old=os.getenv('TZ')
        try:
            os.environ['TZ']='Europe/Oslo'
            time.tzset()
            self.settings.update(sleepStart='22:00',sleepEnd='02:30')
            def asleep(month,day,hour,minute,fold=0):
                return panel_sleep.scheduled(self.doc,datetime(2026,month,day,hour,minute,fold=fold).timestamp())
            self.assertTrue(asleep(3,29,1,59))
            self.assertFalse(asleep(3,29,3,0))
            self.assertTrue(asleep(10,25,2,15))
            self.assertFalse(asleep(10,25,2,15,1))
        finally:
            if old is None: os.environ.pop('TZ',None)
            else: os.environ['TZ']=old
            time.tzset()

    def test_hardware_retry_backoff_has_no_busy_loop(self):
        clock=hub_trial.PanelClock(Mock(),lambda:self.doc)
        for count,expected in ((1,60),(2,180),(3,900),(99,900)):
            tick=[0]
            clock.failures=count
            with patch.object(time,'monotonic',lambda:tick[0]), \
                    patch.object(time,'sleep',lambda dt:tick.__setitem__(0,tick[0]+dt)), \
                    patch.object(panel_guard,'notify') as notify:
                clock.wait(0)
                self.assertEqual(tick[0],expected)
                self.assertTrue(notify.called)

    def test_watchdog_only_signals_progress_with_systemd(self):
        with patch.dict(os.environ,NOTIFY_SOCKET='@watchdog'), \
                patch.object(panel_guard.socket,'AF_UNIX',1,create=True), \
                patch.object(panel_guard.socket,'socket') as socket, \
                patch.object(panel_guard,'_last_ping',None), \
                patch.object(time,'monotonic',side_effect=[11,12,20]):
            panel_guard.notify(ready=True)
            panel_guard.notify()
            panel_guard.notify()
            send=socket.return_value.__enter__.return_value.sendto
            self.assertEqual(send.call_args_list,[call(b'READY=1\nWATCHDOG=1','\0watchdog'),
                                                  call(b'WATCHDOG=1','\0watchdog')])

    def test_sleep_transfer_fault_never_reports_completion(self):
        p=Mock()
        p.sleep.side_effect=TimeoutError()
        with patch.object(app,'signal'),self.assertRaises(TimeoutError):
            app.clear_display(p,deep=True)
        self.assertEqual(p.mock_calls,[call.init(),call.Clear(),call.sleep(),call.abort_transfer()])

    def test_sleep_overrides_trial_and_pairing_then_restores_full_frame(self):
        with ExitStack() as ctx:
            root=Path(ctx.enter_context(tempfile.TemporaryDirectory()))
            old_mask=os.umask(0o077)
            ctx.callback(os.umask,old_mask)
            ctx.enter_context(patch.dict(os.environ))
            c=dashboard_config.load_config(root,dashboard_defaults.dashboard_config_defaults())
            c['display']['setup']=False
            dashboard_config.save_config(root,c,dashboard_defaults.dashboard_config_defaults())
            doc=hub.load(root)
            hub.update_project(doc,project())
            hub_trial.schedule(doc,True,at(1,'21:59:30'))
            hub.save(root,doc)
            p=Mock(width=1360,height=480,last_trigger='synchronized')
            def simulate(wait_for_refresh,sleep_due):
                def draw(ts):
                    with patch.object(time,'time',return_value=ts):
                        frame=app.render_screen(p)
                        app.refresh_display(p,frame.tobytes(),0)
                        return paperboard.cached('last.json')
                with patch.object(time,'time',return_value=at(1,'22:00:01')):
                    self.assertTrue(sleep_due())
                night=draw(at(1,'22:00:01'))
                self.assertEqual(p.mock_calls,[call.init(),call.Clear(),call.sleep()])
                self.assertTrue(night['sleeping'])
                self.assertEqual(night['wakeAt'],at(2,'07:00:00'))
                with Image.open(root/'last.png') as png:
                    self.assertEqual(png.getextrema(),(255,255))
                pairing.assert_not_called()
                doc['project']['displayAll']['sleepEnd']='06:30'
                hub.save(root,doc)
                self.assertEqual(draw(at(2,'03:00:00'))['wakeAt'],at(2,'06:30:00'))
                self.assertEqual(p.sleep.call_count,1)
                self.assertEqual(p.Clear.call_count,1)
                morning=draw(at(2,'06:30:04'))
                self.assertTrue(morning['visual'])
                self.assertFalse(morning['sleeping'])
                self.assertEqual(morning['refreshKind'],'full')
                self.assertEqual(morning['refreshTrigger'],'synchronized')
                p.display.assert_called_once()
                p.power_off.assert_called_once()
                minute=draw(at(2,'06:31:04'))
                self.assertEqual(minute['refreshKind'],'partial')
                self.assertEqual(minute['refreshTrigger'],'synchronized')
            for key in ('house_renderer','render_screen','refresh_display','update_data_thread','fetch_homeassistant_data','board_sample','house_outlook'):
                ctx.enter_context(patch.object(app,key,getattr(app,key,None),create=True))
            ctx.enter_context(patch.multiple(paperboard,ROOT=root,RAM=root,home_client=Mock(),threading=Mock()))
            ctx.enter_context(patch.multiple(app,main=simulate,_runtime_config=c,DISPLAY=c['display'],
                                             _live_layout=Mock(),signal=Mock()))
            pairing=ctx.enter_context(patch.object(access,'code_for_screen',return_value=None))
            ctx.enter_context(patch.object(time,'sleep'))
            paperboard.run()

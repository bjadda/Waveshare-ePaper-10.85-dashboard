"""End-to-end tests for the authenticated device boundary and project store."""
import io
import json
import tempfile
import threading
import time
import unittest
from copy import deepcopy
from datetime import datetime
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch, Mock
from PIL import Image
import studio_server as web
from dashboard import hub, ink_render, hub_sources


def layout():
    return dict(layouts=deepcopy(ink_render.TEMPLATES), activeSet='set-1-2',
                readings={'grid':100,'token':'demo-only'},
                sets=[dict(id='set-1-2',label='Work',boards=['print-bench','at-home'],
                           order=['at-home','print-bench'],minutes=3,durations={'at-home':1}),
                      dict(id='set-3-4',label='Night',boards=['grove'],order=['grove'],minutes=2)])


class Device(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for obj,field,value in [(web,'DATA',self.root),(web,'CONTROL',self.root),
                                (web.paperboard,'RAM',self.root),(web,'restart',Mock())]:
            mock=patch.object(obj,field,value)
            mock.start()
            self.addCleanup(mock.stop)
        c=web.config()
        c['display']['setup']=True
        c['integrations']['homeassistant'].update(token='private-example-key',base_url='http://homeassistant.local:8123')
        web.cfg.save_config(self.root,c,web.DEFAULTS)
        self.server=web.Server(('127.0.0.1',0),web.Handler,local=True)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':0.02},daemon=True).start()

    def request(self,route='',payload=None,status=200,origin=None):
        with_server=HTTPConnection('127.0.0.1',self.server.server_port,timeout=10)
        try:
            headers={'Content-Type':'application/json','Origin':origin or 'http://127.0.0.1:'+str(self.server.server_port)}
            with_server.request('GET' if payload is None else 'POST','/api/hub'+route,
                                None if payload is None else json.dumps(payload),headers)
            response=with_server.getresponse()
            raw=response.read()
            self.assertEqual(response.status,status,raw[:160])
            self.assertNotIn(b'private-example-key',raw)
            return json.loads(raw) if 'json' in response.getheader('Content-Type') else raw
        finally:
            with_server.close()

    def stamp(self):
        data=self.request()
        return {k:data[k] for k in ('revision','version')}

    def test_post_and_get_require_authorization(self):
        self.request('/bindings',{},403,'https://other.invalid')
        self.server.local=False
        self.request(status=401)
        self.request('/readings',status=401)
        self.request('/preview',{},401,'https://127.0.0.1:'+str(self.server.server_port))

    def test_preview_and_apply_two_profiles_without_sample_data(self):
        before=self.stamp()
        source=layout()
        doc=hub.load(self.root)
        self.assertFalse(doc['enabled'])
        snapshot=dict(ts=time.time(),fields={'grid':dict(value=2.64,state='live',unit='kW',provider='homeassistant')},
                      providers={},series={},signature=hub.signature(web.config(),doc))
        web.paperboard.dump('hub-live.json',snapshot)
        self.assertEqual(self.request('/readings')['fields']['grid']['value'],2.64)
        with patch('time.time',return_value=round(time.time())) as now:
            raw=self.request('/preview',dict(project=source,board='at-home'))
            self.assertEqual(Image.open(io.BytesIO(raw)).size,(1360,480))
            self.assertFalse((self.root/'hub.json').exists())
            saved=self.request('/apply',dict(**before,project=source))
            self.assertNotIn('readings',saved['project'])
            self.assertNotIn('demo-only',(self.root/'hub.json').read_text())
            self.assertFalse(saved['setup'])
            doc=hub.load(self.root)
            first,frame=hub.render(doc,snapshot,now())
            self.assertEqual(first,'at-home')
            self.assertEqual(frame.tobytes(),Image.open(io.BytesIO(raw)).tobytes())
            self.assertEqual(hub.render(doc,snapshot,now()+60)[0],'print-bench')
            self.assertEqual(hub.render(doc,snapshot,now()+240)[0],'at-home')
            self.request('/classic',before,409)
            source['activeSet']='set-3-4'
            self.request('/apply',dict(**self.stamp(),project=source))
            self.assertEqual(hub.render(hub.load(self.root),snapshot,now()+600)[0],'grove')
            classic=self.request('/classic',self.stamp())
            self.assertFalse(classic['enabled'])
            self.assertEqual(classic['project']['activeSet'],'set-3-4')

    def test_quick_test_requires_setup_and_a_rotation_and_can_be_stopped(self):
        def apply(source, trial, status=200):
            return self.request('/apply', dict(**self.stamp(), project=source, trial=trial), status)
        source=layout()
        apply(source, True, 400)
        apply(source, False)
        self.assertEqual(apply(source, True)['trialAt'] + 120, hub.load(self.root)['started'])
        apply(source, True, 400)
        self.assertEqual(apply(source, False)['trialAt'], 0)
        source['activeSet']='set-3-4'
        apply(source, True, 400)
        self.assertEqual(hub.load(self.root)['project']['activeSet'], 'set-1-2')

    def test_panel_clock_does_not_depend_on_a_recent_sensor_sample(self):
        now = datetime(2026, 1, 14, 6, 9).timestamp()
        with patch('time.time', return_value=now):
            for data in (self.request()['readings'], self.request('/readings')):
                self.assertEqual(data['panelTime'], '06:09')
                self.assertEqual(data['panelZone'], time.strftime('%Z', time.localtime(now)))
                self.assertEqual(data['ts'], 0)

    def test_sleep_import_and_trial_guard_use_submitted_profile(self):
        original = layout()
        before = self.request('/apply', dict(**self.stamp(),project=original))
        self.assertFalse(before['project']['displayAll']['sleepEnabled'])
        source = dict(original,displayAll=dict(mode='night',sleepEnabled=True,
                                              sleepStart='23:30',sleepEnd='06:30'))
        imported = self.request('/import',dict(**self.stamp(),project=source))['project']
        for key,value in source['displayAll'].items():
            self.assertEqual(imported['displayAll'][key],value)
        self.assertEqual(self.request()['version'],before['version'])
        invalid = dict(source, displayAll=dict(sleepEnabled=True,sleepEnd='24:00'))
        self.request('/import',dict(**self.stamp(),project=invalid),400)
        self.request('/apply',dict(**self.stamp(),project=invalid),400)
        def trial(project, status):
            return self.request('/apply',dict(**self.stamp(),project=project,trial=True),status)
        with patch('time.time',return_value=datetime(2026,1,14,23,30).timestamp()):
            self.assertIn('sleep',trial(imported,400)['error'])
            self.assertEqual(self.request()['version'],before['version'])
            # Normal saves are allowed even when the panel is sleeping.
            saved = self.request('/apply',dict(**self.stamp(),project=imported))
            self.assertEqual(saved['project'],imported)
            self.assertEqual(saved['started'],before['started'])
        with patch('time.time',return_value=datetime(2026,1,15,6,29).timestamp()):
            trial(imported,400)
            self.assertEqual(self.request()['version'],saved['version'])
        with patch('time.time',return_value=datetime(2026,1,15,6,30).timestamp()):
            self.assertGreater(trial(imported,200)['trialAt'],0)
        classic = self.request('/classic',self.stamp())
        self.assertFalse(classic['enabled'])
        self.assertTrue(classic['project']['displayAll']['sleepEnabled'])
        self.assertTrue(hub.panel_sleep.scheduled(hub.load(self.root),
                                                 datetime(2026,1,15,23,45).timestamp()))

    def test_discover_map_collect_disconnect_and_refresh(self):
        ha=Mock()
        entity={'state':'4100','entity_id':'sensor.grid_import','last_reported':int(time.time()),
                'attributes':{'unit_of_measurement':'W'}}
        ha.get.side_effect=lambda path:[entity] if path=='/api/states' else entity
        with patch('paperboard.home_client',return_value=ha):
            start=self.stamp()
            self.assertEqual(self.request('/discover',start)['sensors'][0]['hint'],'grid')
            self.request('/bindings',dict(**start,bindings={'grid':'sensor.grid_import'}))
            c=web.config()
            doc=hub.load(self.root)
            data=hub.collect(c,doc,{},{})
            web.paperboard.dump('hub-live.json',data)
            self.assertAlmostEqual(self.request('/readings')['fields']['grid']['value'],4.1)
            self.request('/bindings',dict(**self.stamp(),bindings={'grid':'sensor.secret_token'}),400)
            result=self.request('/connect',dict(**self.stamp(),provider='homeassistant',disconnect=True))
            self.assertFalse(result['ha']['active'])
            self.assertFalse(result['readings']['fields'])
            self.assertFalse(web.config()['integrations']['homeassistant']['token'])

    def test_failed_provider_does_not_poison_others(self):
        c=web.config()
        doc=hub.load(self.root)
        doc['bindings']={'p1pct':'sensor.old_print_progress','issues':''}
        c['integrations']['homeassistant']['token']=''
        c['widgets']['bambu']=True
        stock={'printer':{'status':'Printing','percentage':55,'ts':int(time.time())}}
        with patch.object(hub.hub_git,'resolve',side_effect=RuntimeError()):
            mapped=hub.collect(c,doc,dict(stock=stock),{})
            # Disconnecting HA cannot silently put a different printer on this tile.
            self.assertNotIn('p1pct',mapped['fields'])
            self.assertEqual(mapped['fields']['p1status']['value'],'Printing')
            doc['bindings']['p1pct']=''
            live=hub.collect(c,doc,dict(stock=stock),{})
        self.assertEqual(live['providers']['github']['state'],'reconnect')
        self.assertEqual(live['fields']['p1pct']['value'],55)
        live['ts']-=181
        old=hub.fresh(live,hub.signature(c,doc))
        self.assertEqual(old['fields']['p1pct']['state'],'stale')
        self.assertIsNone(old['fields']['p1pct']['value'])

    def test_coordinates_reloaded_before_next_request(self):
        with patch.object(hub.house_forecast,'fetch',return_value={}):
            data=self.request('/connect',dict(**self.stamp(),provider='weather',lat=51,lon=0))
        self.assertEqual(data['revision'],self.stamp()['revision'])

    def test_github_token_only_used_on_device(self):
        with patch.object(hub_sources,'test_github',return_value={'repo':'owner/test'}):
            data=self.request('/connect',dict(**self.stamp(),provider='github',
                    repo='https://github.com/owner/test',token='github_pat_example00000'))
        self.assertNotIn('github_pat_',json.dumps(data))
        self.assertTrue(data['github']['signed'])
        self.assertEqual(web.config()['integrations']['github']['repositories'],['owner/test'])
        self.request('/connect',dict(**self.stamp(),provider='github',disconnect=True))
        self.assertFalse(web.config()['integrations']['github']['token'])

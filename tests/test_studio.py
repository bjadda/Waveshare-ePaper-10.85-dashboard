"""Exercise sign-in, secret handling, onboarding and configuration without GPIO."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import studio_server as server
from dashboard import access, on_screen
from device import prepare


class AccessTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)
        p=patch.object(access,'PAIR_DIR',base)
        p.start()
        self.addCleanup(p.stop)
        self.access=access.Access(base)

    def test_single_use_code(self):
        self.access.request_code()
        code=access.code_for_screen()
        self.assertRegex(code,'^[0-9]{8}$')
        self.assertTrue(self.access.login(code))
        self.assertFalse(self.access.login(code))

    def test_expiry(self):
        self.access.request_code()
        with patch('dashboard.access.time.time',return_value=10**11):
            self.assertIsNone(access.code_for_screen())

    def test_password_and_sessions(self):
        cookie=self.access.issue()
        self.assertTrue(self.access.valid(cookie))
        self.assertIn('HttpOnly; Secure; SameSite=Strict',cookie)
        self.access.change('unit test display phrase')
        self.assertFalse(self.access.valid(cookie))
        self.assertTrue(self.access.login('unit test display phrase'))
        with self.assertRaises(ValueError):
            self.access.request_code()
        fresh=self.access.issue()
        self.access.logout(fresh)
        self.assertFalse(self.access.valid(fresh))

    def test_retry_limit(self):
        for i in range(8):
            self.assertFalse(self.access.login('0000'))
        with self.assertRaises(ValueError):
            self.access.login('0000')


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.config=server.cfg.default_config(server.DEFAULTS)

    def test_rotation(self):
        c=copy.deepcopy(self.config)
        c['display'].update(rotation=True,order=['work','home'],interval=5)
        with patch('time.time',return_value=3456):
            v=server.prepare(c,self.config)
        self.assertEqual(v['display']['start'],3456)
        self.assertEqual(server.prepare(copy.deepcopy(v),v)['display']['start'],3456)
        c['display']['interval']=0
        with self.assertRaises(ValueError):server.prepare(c,self.config)
        c['display'].update(order=['home'],interval=1)
        with self.assertRaises(ValueError):server.prepare(c,self.config)

    def test_write_only(self):
        c=self.config
        for key,field in server.SECRETS:
            c['integrations'][key][field]=['private'] if field=='urls' else 'private'
        c['integrations']['homeassistant']['base_url']='https://ha.example'
        draft=server.public(c)
        self.assertNotIn('private',json.dumps(draft))
        self.assertEqual(c['integrations'],server.prepare(draft,c)['integrations'])
        self.assertEqual(server.prepare(draft,c,['github'])['integrations']['github']['token'],'')
        draft['integrations']['homeassistant']['base_url']='https://another.example'
        with self.assertRaises(ValueError):server.prepare(draft,c)

    def test_fresh_install(self):
        with tempfile.TemporaryDirectory() as path,patch.object(prepare,'ROOT',Path(path)),patch.object(prepare,'paired',return_value=False):
            prepare.migrate()
            data=json.loads((Path(path)/'dashboard_config.json').read_text())
            self.assertTrue(data['display']['setup'])
            self.assertIn('house',data['profiles'])
            self.assertEqual(data['house']['sensors'],{})
            self.assertEqual(on_screen.welcome().size,(1360,480))
            prepare.migrate()
            self.assertEqual(data,json.loads((Path(path)/'dashboard_config.json').read_text()))

"""Exercise the same board configuration, scheduler and rendering path as Studio."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import main
import paperboard
import studio_server as studio
from dashboard import board_config, board_icons, boards, dashboard_config as cfg, presentation
from device import prepare as setup


class BoardSettingsTests(unittest.TestCase):
    def setUp(self):
        self.old = cfg.merge_config({'profiles': {'house': {'label': 'House'}},
            'active_profile': 'house',
            'display': {'order': ['work', 'house'], 'rotation': True, 'start': 99}}, studio.DEFAULTS)
        self.draft = studio.public(self.old)

    def test_legacy_install_upgrade_is_idempotent(self):
        original = copy.deepcopy(self.old)
        for key in boards.TEMPLATES:
            original['profiles'].pop(key)
        del original['sources']
        with tempfile.TemporaryDirectory() as tmp, patch.object(setup, 'ROOT', Path(tmp)):
            path = Path(tmp, 'dashboard_config.json')
            path.write_text(json.dumps(original))
            setup.migrate()
            result = json.loads(path.read_text())
            self.assertEqual(result['display'], original['display'])
            self.assertEqual(result['active_profile'], 'house')
            self.assertEqual(len(result['profiles']), 14)
            self.assertEqual(result, self.old)
            setup.migrate()
            self.assertEqual(json.loads(path.read_text()), result)

    def test_custom_tile_survives_save_and_loading(self):
        tile = dict(kind='sensor', x=12, y=1, w=6, h=4, icon='heart',
                    title='Room', sensor='sensor.room_temperature')
        d = self.draft
        d['profiles']['mine'] = dict(label='My layout', tiles=[tile])
        d['sources'].update(codex=['', 'sensor.weekly'], lab=['sensor.current_load'],
                            events=['calendar.events'])
        d['display']['order'].append('mine')
        saved = studio.prepare(d, self.old)
        with tempfile.TemporaryDirectory() as tmp:
            cfg.save_config(tmp, saved, studio.DEFAULTS)
            loaded = cfg.load_config(tmp, studio.DEFAULTS)
        self.assertEqual(loaded['profiles']['mine']['tiles'], [tile])
        self.assertEqual(loaded['sources'], d['sources'])
        self.assertEqual(loaded['display']['order'], ['work', 'house', 'mine'])
        self.assertEqual(studio.prepare(studio.public(loaded), loaded), loaded)

    def test_boundaries_and_overlap(self):
        tile = dict(kind='clock', x=0, y=0, w=3, h=2)
        for invalid in (dict(x=-1), dict(h=9), dict(x=22), dict(h=1), dict(y=True),
                        dict(y=7), dict(w=2), dict(w=24.0), dict(kind='invalid'),
                        dict(icon='custom.svg'), dict(title='x'*41), dict(kind='sensor',sensor='sensor.a/b')):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                board_config.tiles([{**tile, **invalid}])
        with self.assertRaises(ValueError):
            board_config.tiles([tile,tile])
        self.assertEqual(len(board_config.tiles([tile, dict(tile, x=3)])), 2)
        for value in ([], None, [tile]*33):
            with self.assertRaises(ValueError):
                board_config.tiles(value)
        self.draft['profiles']['at-home']['tiles'][0]['w'] += 1
        with self.assertRaisesRegex(ValueError, 'overlap'):
            studio.prepare(self.draft, self.old)

    def test_invalid_sources(self):
        for sources in ({'events':['sensor.a']}, {'air':['switch.test']}, {'prices':['sensor.a']*2},
                        {'lab':['sensor.a?query']}, {'services':[None, '../state']}, {'air':'bad'}):
            with self.assertRaises(ValueError):
                board_config.sources(sources)

    def test_all_icons_render_and_are_finite(self):
        self.assertGreaterEqual(len(board_icons.ICONS), 50)
        for icon in board_icons.ICONS:
            img = Image.new('1',(36,36),0)
            board_icons.draw_icon(img, icon, 0, 0, 36, 1)
            self.assertIsNotNone(img.getbbox(), icon)
        for definition in boards.WIDGETS.values():
            self.assertIn(definition['icon'], board_icons.ICONS)

    def test_ten_boards_round_trip_rotation_preview(self):
        self.assertEqual(len(boards.TEMPLATES),10)
        self.draft['display'].update(order=list(boards.TEMPLATES), interval=2)
        with patch('time.time', return_value=1800000000):
            c = studio.prepare(self.draft, self.old)
        seen = set()
        with patch('requests.Session.request', side_effect=AssertionError('Network in preview')), \
                patch.object(main,'board_sample',{}), patch.object(main,'house_renderer',None), \
                patch.object(main,'house_outlook',None), patch.object(paperboard,'cached',return_value={}):
            for index, (key,template) in enumerate(boards.TEMPLATES.items()):
                self.assertEqual(presentation.profile_at(c, 1800000000+120*index), key)
                self.assertEqual(c['profiles'][key]['tiles'], template['tiles'])
                with patch('time.time', return_value=1800000000):
                    img = paperboard.preview(c, key)
                    self.assertEqual(img.mode,'1')
                    self.assertEqual(img.size,(1360,480))
                    seen.add(img.tobytes())
                    c['display'].update(orientation=180, mode='ink')
                    transformed=paperboard.preview(c,key)
                    self.assertEqual(presentation.finish(img,c['display']).tobytes(),transformed.tobytes())
                    c['display'].update(orientation=0, mode='paper')
        self.assertEqual(len(seen),10)
        self.assertEqual(presentation.profile_at(c, 1800001200),'at-home')

"""Exercise the display scheduler and real renderers without GPIO or network."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, mock_open, patch

from PIL import Image

import dashboard
from dashboard import dashboard_config, dashboard_defaults, presentation


DEFAULTS = dashboard_defaults.dashboard_config_defaults()
START = 1_800_000_035


def settings(**changes):
    display = dict(rotation=True, interval=1, order=['house', 'home', 'focus'], start=START)
    display.update(changes)
    return dashboard_config.merge_config({
        'active_profile': 'focus',
        'profiles': {'house': {'label': 'House'}},
        'display': display,
    }, DEFAULTS)


# Never load site credentials into the test process.
with patch.object(dashboard_config, 'load_config', return_value=settings()):
    import main as app


class PresentationTests(unittest.TestCase):
    def test_timer_starts_on_apply_and_survives_missed_frames(self):
        config = settings()
        for elapsed, expected in ((-1, 'house'), (0, 'house'), (59.99, 'house'),
                                  (60, 'home'), (120, 'focus'), (180, 'house'),
                                  (3600 * 72 + 60, 'home')):
            self.assertEqual(presentation.profile_at(config, START + elapsed), expected)
        config['display']['start'] = START + 60
        self.assertEqual(presentation.profile_at(config, START + 60), 'house')
        self.assertEqual(presentation.profile_at(settings(interval=1440), START + 86400), 'home')
        self.assertEqual(presentation.profile_at(settings(rotation=False), START), 'focus')
        self.assertEqual(presentation.profile_at({'active_profile': 'work'}, START), 'work')

    def test_transform_preserves_bits_for_both_white_pixel_values(self):
        for white in (1, 255):
            image = Image.new('1', (8, 2), white)
            image.putpixel((1, 0), 0)
            self.assertIs(presentation.finish(image, {}), image)
            inverted = presentation.finish(image, {'mode': 'ink'})
            self.assertEqual(inverted.tobytes(), b'\x40\x00')
            rotated = presentation.finish(image, {'mode': 'ink', 'orientation': 180})
            self.assertEqual(rotated.tobytes(), b'\x00\x02')
            self.assertEqual(image.tobytes(), b'\xbf\xff')

    def test_font_sets_are_cached_and_clock_digits_fit(self):
        for family in ('original', 'barlow', 'aldrich', 'classic'):
            fonts = presentation.fonts_for(app.FONT_DIR, family)
            self.assertIs(fonts, presentation.fonts_for(app.FONT_DIR, family))
            for value in ('00:00', '04:44', '23:59'):
                mask = fonts['clock'].getmask(value, mode='1')
                self.assertLessEqual(mask.getbbox()[2], 1360 - 936)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.config = settings()
        app.apply_dashboard_config(self.config)
        self.panel = SimpleNamespace(width=1360, height=480)
        for name in ('load_display_driver', 'update_data_thread'):
            guard = patch.object(app, name, side_effect=AssertionError('Unexpected hardware or worker'))
            guard.start()
            self.addCleanup(guard.stop)
        network = patch('requests.Session.request', side_effect=AssertionError('Unexpected network'))
        network.start()
        self.addCleanup(network.stop)

    def test_original_stock_output_and_preview_options(self):
        legacy = dashboard_config.default_config(DEFAULTS)
        legacy.pop('display', None)
        original = app.render_preview(legacy, now=START)
        self.assertEqual(original.size, (1360, 480))
        self.assertEqual(original.mode, '1')
        self.assertIsNotNone(original.getbbox())
        self.assertIn(0, original.tobytes())
        frames = set()
        for family in ('original', 'aldrich', 'barlow', 'classic'):
            config = dict(legacy, display={'font': family})
            frame = app.render_preview(config, now=START)
            frames.add(frame.tobytes())
            if family == 'original':
                self.assertEqual(frame.tobytes(), original.tobytes())
            config['display'].update(mode='ink', orientation=180)
            preview = app.render_preview(config, now=START)
            expected = presentation.finish(frame, config['display'])
            self.assertEqual(preview.tobytes(), expected.tobytes())
        self.assertEqual(len(frames), 4)
        updated = app.render_preview(legacy, state={'gmail_unread': 17}, now=START)
        self.assertNotEqual(original.tobytes(), updated.tobytes())

    def test_house_and_stock_receive_the_same_postprocessing(self):
        config = settings(font='classic', mode='ink', orientation=180)
        def house(epd, fonts):
            self.assertEqual(app.DISPLAY['font'], 'classic')
            self.assertEqual(app.ACTIVE_PROFILE, 'house')
            image = Image.new('1', (epd.width, epd.height), 1)
            image.putpixel((1, 0), 0)
            return image
        with patch.object(app, 'house_renderer', Mock(side_effect=house)) as callback:
            result = app.render_preview(config, now=START)
            self.assertEqual(result.getbbox(), (1358, 479, 1359, 480))
            other = app.render_preview(config, now=START, profile='home')
            self.assertNotEqual(other.tobytes(), result.tobytes())
            callback.assert_called_once()
        with patch.object(app, 'house_renderer', None):
            stock = app.render_preview(config, now=START)
            self.assertEqual(stock.tobytes(), other.tobytes())

    def test_live_save_updates_stock_layout_without_reloading_on_every_frame(self):
        config = settings(font='barlow', mode='ink')
        saved = mock_open(read_data=json.dumps(config))
        with patch.object(app, '_runtime_stamp', None), patch.object(app, '_runtime_config', self.config), \
                patch.object(app, '_config_stamp', return_value=1) as stamp, \
                patch.object(app, 'open', saved, create=True), patch('main.time.time') as clock:
            clock.return_value = START + 60
            app.render_screen(self.panel)
            self.assertEqual(app.ACTIVE_PROFILE, 'home')
            self.assertEqual(app.DISPLAY['font'], 'barlow')
            self.assertEqual(app.WIDGET_SLOTS, config['profiles']['home']['slots'])
            clock.return_value = START + 120
            app.render_screen(self.panel)
            self.assertEqual(app.ACTIVE_PROFILE, 'focus')
            self.assertEqual(app.WIDGET_SLOTS, config['profiles']['focus']['slots'])
            saved.assert_called_once()
            stamp.return_value = 2
            with patch.object(app, 'open', mock_open(read_data='{')), self.assertLogs(level='WARNING'):
                app.render_screen(self.panel)
            self.assertEqual(app.DISPLAY['font'], 'barlow')
            with patch.object(app, 'open', mock_open(read_data='{"active_profile": "work"}')):
                app.render_screen(self.panel)
            self.assertEqual(app.ACTIVE_PROFILE, 'work')
            self.assertEqual(app.DISPLAY['mode'], 'paper')

    def test_one_transfer_per_frame_and_no_extra_panel_init_when_switching(self):
        panel = Mock(width=1360, height=480)
        panel.getbuffer.side_effect=lambda image: image.convert('1').tobytes()
        driver = Mock()
        driver.EPD.return_value = panel
        views = []
        def render(epd):
            with patch('main.time.time', return_value=START + len(views) * 60):
                image = actual_render(epd)
            views.append(app.ACTIVE_PROFILE)
            return image
        actual_render = app.render_screen
        with patch.object(app, '_runtime_config', self.config), patch.object(app, '_config_stamp', return_value=None), \
                patch.object(app, 'load_display_driver', return_value=driver), patch.object(app, 'signal'), \
                patch.object(app, 'PANEL_REINIT_EACH_FRAME', True), patch.object(app, 'threading'), \
                patch.object(app.logging, 'info'), \
                patch.object(app, 'render_screen', side_effect=render), \
                patch.object(app.time, 'sleep', side_effect=[None, None, KeyboardInterrupt]), \
                self.assertRaises(SystemExit):
            app.main()
        self.assertEqual(views, ['house', 'home', 'focus'])
        driver.EPD.assert_called_once()
        panel.init.assert_called_once()
        panel.Clear.assert_not_called()
        panel.display.assert_called_once()
        # Classic layouts may render exactly the same pixels. Only changed
        # frames should re-arm the original Zero W after the first full.
        frames = [item.args[0].convert('1').tobytes() for item in panel.getbuffer.call_args_list]
        changes = sum(a != b for a,b in zip(frames,frames[1:]))
        self.assertGreater(changes,0)
        self.assertEqual(panel.init_Part.call_count, changes)
        self.assertEqual(panel.display_regions.call_count, changes)
        self.assertEqual(panel.power_off.call_count, 1+changes)

    def test_unattended_auth_skips_missing_credentials_and_does_not_prompt(self):
        claude = Mock()
        claude.load_credentials.return_value = None
        antigravity = Mock()
        antigravity.load_tokens.return_value = None
        openai = Mock()
        openai.load_codex_auth.return_value = openai.load_dashboard_credentials.return_value = None
        with patch.multiple(dashboard, create=True, claude=claude, antigravity=antigravity, openai_codex=openai), \
                patch.multiple(app, ENABLE_STRAVA=True, ENABLE_ANTIGRAVITY=True, ENABLE_OPENAI=True,
                               ENABLE_CLAUDE=True, ENABLE_ROBOROCK=True), \
                patch.dict('os.environ', PAPERBOARD_SERVICE='1'), patch('os.path.exists', return_value=False), \
                patch('builtins.input', side_effect=AssertionError('Unexpected prompt')):
            app.auth_strava()
            app.auth_claude()
            app.auth_antigravity()
            app.auth_openai()
            self.assertIsNone(app.auth_roborock(''))
            for provider in (openai, claude, antigravity):
                provider.interactive_auth.assert_not_called()
            for widget in ('strava', 'antigravity', 'ai_usage', 'roborock'):
                self.assertFalse(app.is_widget_available(widget))

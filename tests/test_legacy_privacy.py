"""Classic-provider privacy boundaries. All provider requests are mocked."""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

import config_server
from dashboard import dashboard_config, dashboard_defaults, house_readings
from dashboard.private_store import private_file


ROOT = Path(__file__).resolve().parents[1]


class ClassicPrivacyTests(unittest.TestCase):
    def test_no_implicit_location_or_device_on_first_install(self):
        defaults = dashboard_defaults.dashboard_config_defaults()
        for config in (dashboard_config.default_config(defaults),
                       json.loads((ROOT / 'config/dashboard_config.example.json').read_text())):
            self.assertEqual(config['location'], {'lat': 0, 'lon': 0})
            self.assertFalse(config['integrations']['bambu']['ip'])
            self.assertFalse(config['integrations']['roborock']['email'])
        location = {'lat': -30.5, 'lon': 10.0}
        names = {'ev': 'Test vehicle', 'a1': 'First', 'p3c': 'Second'}
        old = dict(location=location, house=dict(labels=names))
        saved = dashboard_config.merge_config(old, defaults)
        self.assertEqual(saved['location'], location)
        self.assertEqual(saved['house']['labels'], names)

    def test_debug_zip_omits_private_config_and_logs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(config_server, 'BASE_DIR', tmp), \
                patch.object(config_server, 'service_status', return_value={'active': 'active'}):
            Path(tmp, 'dashboard.log').write_text('arbitrary-private-data')
            config = {'integrations': {'calendar': {'urls': ['https://example.invalid/private-feed']}},
                      'location': {'lat': 10.111, 'lon': -30.222}}
            dashboard_config.save_config(tmp, config, config_server.DEFAULTS)
            with zipfile.ZipFile(io.BytesIO(config_server.build_debug_bundle())) as archive:
                self.assertEqual(archive.namelist(), ['diagnostics.json'])
                report = archive.read('diagnostics.json').decode()
                self.assertIn('service', json.loads(report))
                for value in ('private-feed', 'arbitrary-private-data', '10.111', '-30.222', tmp):
                    self.assertNotIn(value, report)

    def test_atomic_private_writes_preserve_last_good_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'provider.json'
            with private_file(path) as stream:
                stream.write('saved')
            if os.name == 'posix':
                self.assertEqual(path.stat().st_mode & 0o077, 0)
            with self.assertRaises(ValueError), private_file(path) as stream:
                stream.write('partial')
                raise ValueError('interrupted')
            self.assertEqual(path.read_text(), 'saved')
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_antigravity_requires_an_explicit_client(self):
        from dashboard import antigravity as ag
        with patch.dict(os.environ, {}, clear=True), patch('requests.post') as post, \
                patch.object(ag, 'load_tokens', return_value={'access_token': 'old', 'expires_at': 4_000_000_000}), \
                patch('builtins.print'):
            self.assertFalse(ag.interactive_auth())
            self.assertIsNone(ag.get_valid_access_token())
            self.assertIsNone(ag.refresh_access_token('old'))
            post.assert_not_called()
            os.environ.update(PAPERBOARD_ANTIGRAVITY_CLIENT_ID='example',
                              PAPERBOARD_ANTIGRAVITY_CLIENT_SECRET='example')
            self.assertTrue(ag.interactive_auth())
            self.assertEqual(ag.get_valid_access_token(), 'old')

    def test_provider_response_text_never_reaches_logs(self):
        from dashboard import antigravity, claude, openai_codex
        response = Mock(status_code=403, ok=False, text='private-response')
        with patch('requests.get', return_value=response), patch('requests.post', return_value=response), \
                patch.object(antigravity, 'get_valid_access_token', return_value='test'), \
                self.assertLogs(level='WARNING') as logged:
            antigravity.make_api_request('/test')
            claude.fetch_usage('test')
            openai_codex.fetch_codex_usage('test')
            self.assertEqual(sum('403' in s for s in logged.output), 3)
            self.assertNotIn('private-response', ''.join(logged.output))

    def test_bambu_camera_is_opt_in(self):
        # The telemetry client is optional on a machine without paho-mqtt.
        api = ModuleType('bambulabs_api')
        api.__path__ = [str(ROOT / 'lib' / 'bambulabs_api')]
        with patch.dict(sys.modules, {'bambulabs_api': api, 'bambulabs_api.mqtt_client': Mock()}):
            from bambulabs_api.client import Printer
            printer = Mock()
            Printer.connect(printer)
            printer.mqtt_start.assert_called_once()
            printer.camera_start.assert_not_called()
            Printer.connect(printer, camera=True)
            printer.camera_start.assert_called_once()

    def test_foreign_prices_keep_currency_and_energy_prefix(self):
        for raw, value, expected, unit in [
            ('EUR/MWh', 125, 0.125, 'EUR/kWh'),
            ('EUR/mWh', 0.000001, 1, 'EUR/kWh'),
            ('USD/kWh', 0.20, 0.20, 'USD/kWh'),
            ('øre/kWh', 125, 1.25, 'kr/kWh'),
            ('NOK/kWh', 1.25, 1.25, 'kr/kWh'),
        ]:
            with self.subTest(unit=raw):
                client = Mock()
                client.get.return_value = dict(state=value, attributes={'unit_of_measurement': raw})
                data = house_readings.fetch(client, {'price': 'sensor.example'})
                self.assertAlmostEqual(data['price'], expected)
                self.assertEqual(data['price_unit'], unit)
        self.assertEqual(house_readings.price_unit('kWh'), '')
        self.assertEqual(house_readings.price_unit('EUR/kW'), '')

"""Exercise the classic handler offline. No account, running server, or socket."""
import copy
from email.message import Message
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import config_server as classic


class ClassicSecurity(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        location = patch.object(classic, 'BASE_DIR', root.name)
        location.start()
        self.addCleanup(location.stop)
        config = classic.dashboard_config.default_config(classic.DEFAULTS)
        for provider, field in classic.PRIVATE_FIELDS.items():
            value = 'private-value-' + provider
            if field == 'urls':
                value = ['https://example.invalid/' + value]
            config['integrations'][provider][field] = value
        config['integrations']['homeassistant']['base_url'] = 'https://ha.example.invalid/proxy'
        config['integrations']['bambu'].update(ip='printer.example.invalid', serial='first')
        self.saved = classic.dashboard_config.save_config(root.name, config, classic.DEFAULTS)
        self.path = Path(classic.dashboard_config.config_path(root.name))

    def request(self, path='/api/config', body=None, host='localhost:12345',
                origin='http://localhost:12345', kind='application/json', site='same-origin',
                peer='127.0.0.1'):
        h = classic.ConfigHandler.__new__(classic.ConfigHandler)
        h.send_response = Mock()
        h.send_header = Mock()
        h.end_headers = Mock()
        h.wfile = io.BytesIO()
        h.path = path
        h.command = 'GET' if body is None else 'POST'
        h.client_address = (peer, 12345)
        h.headers = Message()
        h.headers['Host'] = host
        if origin:
            h.headers['Origin'] = origin
        h.headers['Sec-Fetch-Site'] = site
        if body is not None:
            raw = json.dumps(body).encode()
            h.rfile = io.BytesIO(raw)
            h.headers['Content-Length'] = str(len(raw))
            h.headers['Content-Type'] = kind
        getattr(h, 'do_'+h.command)()
        content = h.wfile.getvalue()
        self.assertNotIn(b'private-value-', content)
        return h.send_response.call_args.args[0], json.loads(content)

    def draft(self):
        status, data = self.request(origin=None)
        self.assertEqual(status, 200)
        return dict(data['config'], revision=data['revision'])

    def test_write_only_and_blank_preserves_all_providers(self):
        defaults = copy.deepcopy(classic.DEFAULTS)
        defaults.setdefault('homeassistant', {})['TOKEN'] = 'private-value-default'
        with patch.object(classic, 'DEFAULTS', defaults):
            status, data = self.request()
            self.assertEqual(200, status)
            self.assertEqual(set(classic.PRIVATE_FIELDS), set(data['stored']))
            for name, field in classic.PRIVATE_FIELDS.items():
                self.assertFalse(data['config']['integrations'][name][field])
                self.assertFalse(data['defaults']['integrations'][name][field])
        draft = self.draft()
        draft['location']['lat'] = 12.5
        self.assertEqual(self.request(body=draft)[0], 200)
        current = classic._read_settings()
        self.assertEqual(current['integrations'], self.saved['integrations'])
        self.assertEqual(current['location']['lat'], 12.5)

    def test_remove_replace_and_stale_form(self):
        draft = self.draft()
        draft['clear'] = ['calendar', 'lastfm']
        draft['integrations']['github']['token'] = 'private-value-new'
        status, response = self.request(body=draft)
        self.assertEqual(status, 200)
        self.assertEqual(set(response['stored']), {'github', 'bambu', 'homeassistant'})
        links = classic._read_settings()['integrations']
        self.assertEqual(links['calendar']['urls'], [])
        self.assertEqual(links['lastfm']['api_key'], '')
        self.assertEqual(links['github']['token'], 'private-value-new')
        self.assertEqual(self.request(body=draft)[0], 409)
        draft = self.draft()
        draft['clear'] = ['github']
        draft['integrations']['github']['token'] = 'private-value-ambiguous'
        self.assertEqual(self.request(body=draft)[0], 400)
        self.assertEqual(classic._read_settings()['integrations'], links)

    def test_retarget_requires_explicit_replacement_or_clear(self):
        for provider, key, target in [('homeassistant','base_url','https://new.example.invalid'),
                                      ('bambu','ip','second.example.invalid'), ('bambu','serial','second')]:
            with self.subTest(provider=provider, key=key):
                draft = self.draft()
                draft['integrations'][provider][key] = target
                self.assertEqual(self.request(body=draft)[0], 400)
                self.assertEqual(self.saved, classic._read_settings())
        draft = self.draft()
        draft['integrations']['homeassistant'].update(
            base_url='https://new.example.invalid', token='private-value-replacement')
        self.assertEqual(self.request(body=draft)[0], 200)

    def test_malformed_file_cannot_be_overwritten_by_defaults(self):
        draft = self.draft()
        self.path.write_text('{"private-value-truncated"', encoding='utf-8')
        self.assertEqual(self.request()[0], 500)
        self.assertEqual(self.request(body=draft)[0], 400)
        self.assertEqual(self.path.read_text(), '{"private-value-truncated"')

    def test_host_origin_and_content_checks(self):
        for fields in ({'host': 'other.example.invalid'}, {'origin': 'null'},
                       {'origin': 'http://localhost:54321'}, {'site':'cross-site'},
                       {'peer': '192.0.2.1'}):
            with self.subTest(fields=fields):
                self.assertEqual(403, self.request(**fields)[0])
                self.assertEqual(403, self.request(body={}, **fields)[0])
        self.assertEqual(403, self.request(body={}, origin=None)[0])
        self.assertEqual(415, self.request(body={}, kind='text/plain')[0])
        self.assertEqual(400, self.request(body=[])[0])
        self.assertEqual(200, self.request(host='127.0.0.1:8080', origin=None)[0])

    def test_legacy_unsafe_url_and_log_content_stay_private(self):
        for url in ('https://private-value-old@example.invalid', 'https://example.invalid/?private-value-query'):
            config = copy.deepcopy(self.saved)
            config['integrations']['homeassistant']['base_url'] = url
            self.assertEqual('', classic._public_settings(config)['integrations']['homeassistant']['base_url'])
        log = '2026-01-01 12:34:56,321 - WARNING - private-value-old\nhttps://example.invalid/private-value'
        result = classic.redact_text(log)
        self.assertIn('2026-01-01 12:34:56 WARNING', result)
        self.assertNotIn('private-value', result)


if __name__ == '__main__':
    unittest.main()

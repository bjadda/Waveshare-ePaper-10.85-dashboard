"""Home Assistant origin, DNS and local-record checks. No network or Pi required."""
import io
import json
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dashboard import hub_auth as auth
import paperboard


def addresses(*ips):
    return [(socket.AF_INET6 if ':' in ip else socket.AF_INET, socket.SOCK_STREAM,
             socket.IPPROTO_TCP, '', (ip, 8123)) for ip in ips]


def reply(status=b'200 OK', headers=b''):
    return io.BytesIO(b'HTTP/1.1 ' + status + b'\r\n' + headers +
                      b'Content-Type: application/json\r\nContent-Length: 2\r\n'
                      b'Connection: close\r\n\r\n{}')


class HomeBoundaries(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.keys = Path(directory.name).resolve()
        for obj, key, value in ((auth, 'AUTH', self.keys), (auth, '_TOKENS', {}),
                                (socket, 'socket', None), (socket, 'getaddrinfo', None)):
            guard = patch.object(obj, key, value) if value is not None else patch.object(obj, key)
            self.addCleanup(guard.stop)
            guard.start()
        self.dns = socket.getaddrinfo
        self.network = socket.socket
        self.dns.return_value = addresses('192.168.10.22')
        self.network.return_value.makefile.return_value = reply()
        self.origin = 'http://homeassistant.local:8123'
        self.ref = 'paperboard-ha-v1:' + 'a'*32

    def test_only_checked_socket_receives_a_lan_request(self):
        client = paperboard.TokenHome(dict(base_url='homeassistant.local', token='sample'))
        self.assertFalse(client.http.trust_env)
        self.assertEqual(client.get('/api/states/sensor.sample'), {})
        self.dns.assert_called_once()
        self.network.return_value.connect.assert_called_once_with(('192.168.10.22', 8123))
        self.assertTrue(self.network.return_value.sendall.called)

    def test_saved_oauth_sign_in_can_refresh_and_read_from_same_origin(self):
        record = dict(base=self.origin, client="https://dashboard.local/", refresh="example")
        auth._path(self.ref).write_text(json.dumps(record))
        payload = json.dumps(dict(access_token="test-only", expires_in=1200)).encode()
        token_response = io.BytesIO(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n'
                                    b'Connection: close\r\nContent-Length: %d\r\n\r\n' % len(payload) + payload)
        self.network.return_value.makefile.side_effect = [token_response, reply()]
        client = auth.Home(dict(base_url=self.origin, token=self.ref))
        self.assertEqual(client.get('/api/states'), {})
        requests = b''.join(call.args[0] for call in self.network.return_value.sendall.call_args_list)
        self.assertIn(b'POST /auth/token ', requests)
        self.assertIn(b'GET /api/states ', requests)
        self.assertIn(b'Authorization: Bearer test-only', requests)

    def test_http_rejects_unexpected_answers_before_opening_a_socket(self):
        client = paperboard.TokenHome(dict(base_url=self.origin, token='sample'))
        for ip in ('127.0.0.1', '::1', '169.254.0.1', '::ffff:127.0.0.1', 'fe80::2',
                   '0.0.0.0', '224.0.0.1', '8.8.4.4'):
            self.dns.return_value = addresses('192.168.10.22', ip)
            with self.subTest(ip=ip), self.assertRaises(auth.requests.RequestException):
                client.get('/api/')
        self.network.assert_not_called()

    def test_https_uses_checked_address_and_retains_original_name_for_tls(self):
        origin, session = auth.home_session('https://ha.example.org')
        self.dns.return_value = addresses('fd12::12')
        pool = session.get_adapter(origin).poolmanager.connection_from_url(origin)
        connection = pool._new_conn()
        connection.timeout = 4
        connection._new_conn()
        self.assertEqual(connection.host, 'ha.example.org')
        self.assertTrue(session.verify)
        self.network.return_value.connect.assert_called_once_with(('fd12::12', 443))

    def test_rejected_paths_and_destinations_do_not_receive_credentials(self):
        for value in ('', 'http://ha.example.org', 'https://name@ha.example.org',
                      'https://ha.example.org/extra', 'https://ha.example.org/#bad'):
            client = paperboard.TokenHome(dict(base_url=value, token='sample'))
            with self.assertRaises(ValueError):
                client.get('/api/')
        client = paperboard.TokenHome(dict(base_url=self.origin, token='sample'))
        for path in ('/auth/token', '//example.invalid', '/api/states/../token',
                     '/api/%2e%2e', '/api/config#fragment', '/api/states?private'):
            with self.assertRaises(ValueError):
                client.get(path)
        for url in ('https://example.invalid/api/states', self.origin + '/not-api/'):
            with self.assertRaises(ValueError):
                client.http.get(url)
        with self.assertRaises(ValueError):
            auth._post(self.origin, '/other', {})
        self.dns.assert_not_called()
        self.network.assert_not_called()

    def test_history_and_calendar_remain_available(self):
        for path in ('/api/', '/api/config', '/api/states', '/api/states/sensor.temperature',
                     '/api/camera_proxy/camera.test', '/api/calendars/calendar.work?start=2026-01-01T10%3A00Z',
                     '/api/history/period/2026-01-01T10:00:00+00:00?filter_entity_id=sensor.price&end_time=2026-01-02'):
            self.assertEqual(auth._api_path(path), path)

    def test_redirects_cannot_change_credential_target(self):
        self.network.return_value.makefile.return_value = reply(
            b'302 Found', b'Location: https://elsewhere.invalid/api/\r\n')
        client = paperboard.TokenHome(dict(base_url=self.origin, token='sample'))
        with self.assertRaises(RuntimeError):
            client.get('/api/')
        self.dns.assert_called_once()

    def test_stored_reference_must_be_private_and_bound_to_original_origin(self):
        for ref in (self.ref + '/extra', self.ref + '..', self.ref + '\n', None):
            with self.assertRaises(auth.Reconnect):
                auth._path(ref)
        record = auth._path(self.ref)
        self.assertEqual(record.name, 'ha-' + 'a'*32 + '.json')
        record.write_text(json.dumps(dict(base='https://elsewhere.invalid', refresh='sample')))
        client = auth.Home(dict(base_url=self.origin, token=self.ref))
        with self.assertRaises(auth.Reconnect):
            client.get('/api/states')
        self.assertFalse(auth._forget(self.ref, self.origin))
        external = self.keys / 'other'
        external.write_text('{}')
        record.hardlink_to(external)
        with self.assertRaises(auth.Reconnect):
            client.get('/api/states')
        self.assertFalse(auth._forget(self.ref, self.origin))
        self.assertEqual(external.read_text(), '{}')
        self.network.assert_not_called()

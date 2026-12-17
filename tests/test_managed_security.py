"""Managed sign-in and response policy. In-memory handlers only, no sockets."""
import io
import json
import tempfile
import unittest
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import studio_server as studio
from dashboard import access, hub, hub_camera


def handler(kind=studio.Handler, path="/api/session", host="panel.local", method="GET", body=b""):
    item = kind.__new__(kind)
    item.server = SimpleNamespace(local=False, server_port=443)
    item.headers = Message()
    item.headers["Host"] = host
    item.headers["Origin"] = "https://" + host
    item.headers["Content-Length"] = str(len(body))
    item.headers["Content-Type"] = "application/json"
    item.connection = SimpleNamespace(getsockname=lambda: ("192.168.1.23", 443))
    item.request_version = "HTTP/1.1"
    item.requestline = method + " " + path
    item.command, item.path = method, path
    item.wfile, item.rfile = io.BytesIO(), io.BytesIO(body)
    return item


class ManagedSecurity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.access = access.Access(self.base)
        for name, value in (("dashboard.access.PAIR_DIR", self.base),
                            ("studio_server.ACCESS", self.access),
                            ("studio_server.DATA", self.base),
                            ("studio_server.DEVICE", {"name": "panel", "ips": []})):
            setup = patch(name, value)
            setup.start()
            self.addCleanup(setup.stop)

    def test_setup_password_rotation_and_expiry(self):
        self.access.request_code()
        short = self.access.sign_in(access.code_for_screen())
        self.assertIn("Max-Age=900;", short)
        self.assertEqual(self.access.confirm_camera(short), "setup")
        with patch("dashboard.access.time.time", return_value=access.time.time()+901):
            self.assertFalse(self.access.valid(short))
        phrase = "synthetic test only"
        self.access.change(phrase)
        self.assertFalse(self.access.valid(short))
        old = self.access.sign_in(phrase)
        current = self.access.sign_in(phrase, old)
        self.assertFalse(self.access.valid(old))
        self.assertTrue(self.access.valid(current))
        self.assertIn("Max-Age=2592000; HttpOnly; Secure; SameSite=Strict; Path=/", current)
        self.assertNotIn(phrase, self.access.secret.read_text())
        self.assertNotIn(current.split(";")[0].split("=")[1], self.access.sessions.read_text())

    def test_legacy_long_session_cannot_bypass_setup_timeout(self):
        cookie = self.access.issue()
        key = self.access.key(cookie)
        self.access.sessions.write_text(json.dumps({key: access.time.time() + 86400}))
        self.assertFalse(self.access.valid(cookie))

    def test_invalid_session_data_cannot_grant_access(self):
        cookie = self.access.issue()
        self.assertFalse(self.access.valid(cookie + "; " + cookie))
        for broken in ([], {"": 10**10}, {self.access.key(cookie): "test"},
                       {self.access.key(cookie): 10**12}, {self.access.key(cookie): True}):
            self.access.sessions.write_text(json.dumps(broken))
            self.assertFalse(self.access.valid(cookie))
            self.assertFalse(self.access.valid(""))

    def test_camera_requires_explicit_password_per_browser(self):
        item = handler()
        payload = {"revision": "r", "version": "v"}
        request = lambda action, **extra: hub_camera.request(
            studio, item, {}, action, {**payload, **extra})
        phrase = "fictional login only"
        with patch.object(hub_camera, "_read", return_value=[]) as read:
            item.headers["Cookie"] = self.access.issue()
            self.assertEqual(request("cameras")[1]["cameraAuth"], "setup")
            self.access.change(phrase)
            current = self.access.issue()
            item.headers.replace_header("Cookie", current)
            self.assertEqual(request("cameras")[1]["cameraAuth"], "password")
            self.assertEqual(request("cameras", password="invalid")[1]["cameraAuth"], "retry")
            self.assertEqual(request("camera", id="unused")[0], 403)
            read.assert_not_called()
            self.assertEqual(request("cameras", password=phrase)[1], {"cameras": []})
            self.assertEqual(self.access.confirm_camera(current), "ok")
            self.assertEqual(self.access.confirm_camera(self.access.issue()), "password")
            with patch("dashboard.access.time.monotonic", return_value=access.time.monotonic()+301):
                self.assertEqual(request("cameras")[1]["cameraAuth"], "password")
            self.access.logout(current)
            self.assertEqual(request("cameras")[0], 401)
            self.assertFalse(self.access.camera_until)
            item.server.local = True
            self.assertEqual(request("cameras")[1], {"cameras": []})
            self.assertEqual(read.call_count, 2)
        self.addCleanup(hub_camera._TICKETS.clear)

    def test_public_config_and_defaults_hide_legacy_url_credentials(self):
        for unsafe in ("https://name:private@ha.example.org", "https://ha.example.org/?token=private",
                       "https://ha.example.org/#private"):
            with patch.dict(studio.DEFAULTS["homeassistant"], BASE_URL=unsafe, TOKEN="private"), \
                 patch.object(studio.paperboard, "cached", return_value={}), \
                 patch.object(studio.paperboard, "paired", return_value=False):
                config = studio.config()
                self.assertNotIn("private", json.dumps(studio.info(config, False)))
                self.assertNotIn("private", json.dumps(hub.view(studio, config, hub.load(self.base))))
                with patch.object(studio.legacy, "REVISION_KEY", b"temporary"):
                    first = studio.revision(config)
                self.assertNotEqual(first, studio.revision(config))

    def test_headers_and_error_body_do_not_echo_input(self):
        plain = handler()
        plain.do_GET()
        response = plain.wfile.getvalue()
        for header in (b"Cache-Control: no-store", b"X-Frame-Options: DENY",
                       b"Cross-Origin-Resource-Policy: same-origin", b"Permissions-Policy: camera=(self)",
                       b"Referrer-Policy: no-referrer", b"X-Content-Type-Options: nosniff"):
            self.assertIn(header, response)
        failed = handler()
        failed.send_error(400, "private input")
        self.assertNotIn(b"private", failed.wfile.getvalue())
        self.assertIn(b"Cache-Control: no-store", failed.wfile.getvalue())
        rejected = handler(path="/api/login", method="POST", body=b"{}")
        with patch.object(studio.ACCESS, "sign_in", side_effect=ValueError("private input.")):
            rejected.do_POST()
        self.assertNotIn(b"private", rejected.wfile.getvalue())

    def test_untrusted_or_ambiguous_request_stops_before_processing(self):
        for key, value, code in (("Host", "other.example", 400), ("Origin", "https://other.example", 403),
                                 ("Content-Length", "1", 400), ("Transfer-Encoding", "chunked", 400)):
            h = handler(path="/api/login", method="POST", body=b"{}")
            h.headers[key] = value
            h.do_POST()
            self.assertIn(f" {code} ".encode(), h.wfile.getvalue())
            self.assertEqual(h.rfile.tell(), 0)
        h = handler(path="/api/hub/apply", method="POST", body=b"{}")
        h.do_POST()
        self.assertIn(b" 401 ", h.wfile.getvalue())
        self.assertEqual(h.rfile.tell(), 0)

    def test_redirect_and_interface_scope(self):
        for host, target in (("other.example", "192.168.1.23"), ("panel.local", "panel.local")):
            h = handler(studio.Redirect, host=host)
            h.do_GET()
            self.assertIn(f"Location: https://{target}/\r\n".encode(), h.wfile.getvalue())
        for local, peer, allowed in ((True, "127.0.0.1", True), (True, "192.168.1.23", False),
                                     (False, "10.0.0.8", True), (False, "203.0.113.1", False)):
            self.assertEqual(studio.Server.verify_request(SimpleNamespace(local=local), None, (peer, 1)),
                             allowed)

    def test_diagnostics_exclude_names_timestamps_and_future_unreviewed_fields(self):
        raw = dict(profile="private", wakeAt=123, token="private", partials=2,
                   sleeping=False, visual=True, refreshKind="full", failures="private")
        self.assertEqual(studio.diagnostic_frame(raw),
                         dict(partials=2, sleeping=False, visual=True, refreshKind="full"))


if __name__ == "__main__":
    unittest.main()

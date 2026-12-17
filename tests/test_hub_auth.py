"""Provider-level HA OAuth tests. No account, GPIO or external network needed."""
import base64
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import paperboard
import studio_server
from dashboard import hub_auth as auth
from dashboard.access import Access


class FakeHA(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, status=200):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def do_POST(self):
        data = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        form = {key: value[0] for key, value in data.items()}
        self.server.requests.append((self.path, form))
        if self.path == "/auth/revoke":
            return self.reply({}, self.server.revoke_status)
        if self.path != "/auth/token":
            return self.reply({}, 404)
        if form.get("action") == "revoke":
            return self.reply({})
        if form.get("client_id") != self.server.client:
            return self.reply({"error": "invalid_request"}, 400)
        if form.get("grant_type") == "authorization_code":
            verifier = form.get("code_verifier", "")
            digest = hashlib.sha256(verifier.encode()).digest()
            challenge = base64.urlsafe_b64encode(digest).decode().rstrip("=")
            if form["code"] == "allow" and self.server.challenge == challenge:
                return self.reply(dict(access_token="access-first", refresh_token="refresh-only-here",
                                       token_type="Bearer", expires_in=1800))
        elif form.get("refresh_token") == "refresh-only-here" and self.server.valid:
            return self.reply(dict(access_token="access-again", expires_in=1800))
        self.reply({"error": "invalid_grant", "error_description": "provider-private"}, 400)

    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer " + self.server.expected:
            return self.reply({}, 401)
        if self.path == "/api/states":
            return self.reply([dict(entity_id="sensor.test", state="123")])
        if self.path == "/api/redirect":
            self.send_response(302)
            self.send_header("Location", "/api/states")
            self.end_headers()
            return
        self.reply({}, 404)


class OAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ha = ThreadingHTTPServer(("127.0.0.1", 0), FakeHA)
        cls.url = "http://127.0.0.1:" + str(cls.ha.server_port)
        threading.Thread(target=cls.ha.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.ha.shutdown()
        cls.ha.server_close()

    def setUp(self):
        self.ha.valid = True
        self.ha.revoke_status = 200
        self.ha.requests = []
        self.ha.expected = "access-first"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.keys = Path(tmp.name) / "keys"
        self.keys.mkdir()
        for name, value in [("AUTH", self.keys), ("_PENDING", {}), ("_TOKENS", {})]:
            p = patch.object(auth, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.access = Access(self.keys)
        self.handler = SimpleNamespace(server=SimpleNamespace(local=False), response=Mock(),
                                       headers={"Host": "epaper.local", "Cookie": self.access.issue()})
        self.write = threading.Lock()
        self.restart = Mock()
        self.c = studio_server.cfg.default_config(studio_server.DEFAULTS)
        self.c["house"]["paired"] = True
        self.initial = copy.deepcopy(self.c)

    def save(self, c):
        self.c = c

    def dispatch(self, action, **body):
        self.handler.response.reset_mock()
        self.assertTrue(auth.handle(self.handler, "/api/hub/ha/" + action, body, self.access,
                                    self.write, lambda: self.c, studio_server.revision,
                                    self.save, self.restart))
        self.handler.response.assert_called_once()
        return self.handler.response.call_args.args

    def begin(self):
        status, r = self.dispatch("start", base_url=self.url, revision=studio_server.revision(self.c))
        self.assertEqual(status, 200)
        view = urlsplit(r["url"])
        self.assertEqual(view.path, "/auth/authorize")
        query = parse_qs(view.query)
        self.ha.client = query["client_id"][0]
        self.ha.challenge = query["code_challenge"][0]
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertEqual(query["redirect_uri"], [self.ha.client + "ha-callback"])
        self.assertNotIn("code_verifier", query)
        return query["state"][0]

    def connect(self):
        state = self.begin()
        status, r = self.dispatch("finish", code="allow", state=state)
        self.assertEqual((status, r), (200, {"ok": True, "retired": True}))
        self.assertTrue(auth.oauth(self.c))
        self.assertFalse(self.c["house"]["paired"])
        return state

    def test_sign_in_write_only_and_refresh(self):
        state = self.connect()
        self.assertEqual(self.ha.client, "https://epaper.local/")
        self.restart.assert_called_once()
        self.assertEqual(self.dispatch("finish", code="allow", state=state)[0], 400)
        for secret in ("access-first", "refresh-only-here"):
            self.assertNotIn(secret, json.dumps(self.c))
        public = studio_server.public(self.c)
        self.assertEqual(public["integrations"]["homeassistant"]["token"], "")
        self.assertEqual(studio_server.prepare(public, self.c)["integrations"], self.c["integrations"])
        home = paperboard.home_client(self.c)
        file = auth._path(home.reference)
        if os.name == "posix":
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("access-first", file.read_text())
        self.assertEqual(home.get("/api/states")[0]["state"], "123")
        self.assertIsNone(home.get("/api/absent"))
        with self.assertRaises(RuntimeError):
            home.get("/api/redirect")
        self.assertEqual(len(self.ha.requests), 1)
        self.ha.expected = "access-again"
        self.assertTrue(home.get("/api/states"))  # Refused early, refresh once.
        self.assertEqual(len(self.ha.requests), 2)
        self.assertEqual(self.ha.requests[-1][1]["grant_type"], "refresh_token")
        paperboard.home_client(self.c).get("/api/states")
        self.assertEqual(len(self.ha.requests), 2)  # Across collectors
        with patch("time.monotonic", return_value=time.monotonic() + 1900):
            self.assertTrue(home.get("/api/states"))
        self.assertEqual(len(self.ha.requests), 3)
        auth._TOKENS.clear()  # Service restart
        self.assertTrue(paperboard.home_client(self.c).get("/api/states"))
        self.assertEqual(len(self.ha.requests), 4)

    def test_denial_expiry_state_and_session_binding(self):
        state = self.begin()
        previous = self.handler.headers["Cookie"]
        self.handler.headers["Cookie"] = self.access.issue()
        self.assertEqual(self.dispatch("finish", code="allow", state=state)[0], 400)
        self.handler.headers.update(Host="another.local", Cookie=previous)
        self.assertEqual(self.dispatch("finish", code="allow", state=state)[0], 400)
        self.handler.headers["Host"] = "epaper.local"
        with patch("time.monotonic", return_value=time.monotonic() + 601):
            self.assertEqual(self.dispatch("finish", code="allow", state=state)[0], 400)
        self.assertFalse(self.ha.requests)
        self.assertEqual(self.dispatch("finish", state=self.begin())[0], 400)
        status, info = self.dispatch("finish", state=self.begin(), code="denied")
        self.assertEqual(status, 422)
        self.assertNotIn("provider-private", str(info))
        self.assertEqual(self.c, self.initial)
        self.restart.assert_not_called()

    def test_loopback_setup_and_conflict_rollback(self):
        self.handler.server.local = True
        self.handler.headers = {"Host": "127.0.0.1:10885"}
        self.assertEqual(self.dispatch("start", revision="old", base_url=self.url)[0], 409)
        state = self.begin()
        self.assertEqual(self.ha.client, "http://127.0.0.1:10885/")
        self.c["display"]["interval"] += 1
        self.assertEqual(self.dispatch("finish", state=state, code="allow")[0], 409)
        self.assertEqual(self.ha.requests[-1], ("/auth/revoke", {"token": "refresh-only-here"}))
        self.assertFalse(list(self.keys.glob("ha-*.json")))
        self.restart.assert_not_called()
        self.connect()

    def test_revoke_on_replacement_and_disconnect(self):
        self.connect()
        old = paperboard.home_client(self.c)
        self.connect()
        self.assertEqual(self.ha.requests[-1][0], "/auth/revoke")
        with self.assertRaises(auth.Reconnect):
            old.get("/api/states")
        self.assertTrue(auth.retire(self.c, copy.deepcopy(self.c)))
        self.assertTrue(paperboard.home_client(self.c).get("/api/states"))
        self.ha.revoke_status = 404
        blank = studio_server.prepare(studio_server.public(self.c), self.c, ["homeassistant"])
        self.assertTrue(auth.retire(self.c, blank))
        self.assertEqual(self.ha.requests[-1][1]["action"], "revoke")
        self.assertFalse(list(self.keys.glob("ha-*.json")))
        self.assertEqual(auth._TOKENS, {})

    def test_remote_revoke_failure_and_save_failure(self):
        self.connect()
        original = copy.deepcopy(self.c)
        with patch.object(self, "save", side_effect=OSError("private")):
            status, info = self.dispatch("finish", state=self.begin(), code="allow")
        self.assertEqual(status, 422)
        self.assertNotIn("private", str(info))
        self.assertEqual(self.c, original)
        self.assertEqual(len(list(self.keys.glob("ha-*.json"))), 1)
        self.ha.revoke_status = 503
        self.assertFalse(auth.retire(self.c, self.initial))
        self.assertFalse(list(self.keys.glob("ha-*.json")))

    def test_missing_credential_does_not_retry_or_switch_hosts(self):
        self.connect()
        moved = copy.deepcopy(self.c)
        moved["integrations"]["homeassistant"]["base_url"] = "https://elsewhere.invalid"
        with self.assertRaises(auth.Reconnect):
            paperboard.home_client(moved).get("/api/states")
        self.assertEqual(len(self.ha.requests), 1)
        self.ha.valid = False
        auth._TOKENS.clear()
        for _ in range(2):
            with self.assertRaises(auth.Reconnect):
                paperboard.home_client(self.c).get("/api/states")
        self.assertEqual(len(self.ha.requests), 2)
        self.assertFalse(list(self.keys.glob("ha-*.json")))

    def test_addresses_and_legacy_token(self):
        self.assertEqual(auth._origin("homeassistant.local"), "http://homeassistant.local:8123")
        self.assertEqual(auth._origin("https://ha.example/"), "https://ha.example")
        self.assertEqual(auth._origin("192.168.1.2:8123"), "http://192.168.1.2:8123")
        for bad in (None, "", "file:///etc", "https://name:pass@ha.local", "http://ha.example",
                    "https://ha.local/?a=b", "https://ha.local/#fragment", "https://ha.local/x",
                    "//ha.local", "http://ha.local:99999", "http://ha.local\\@elsewhere",
                    "http://[::1]extra", "http://0x7f000001", "https://-invalid.local"):
            with self.assertRaises(ValueError, msg=str(bad)):
                auth._origin(bad)
        self.c["house"]["paired"] = False
        self.c["integrations"]["homeassistant"].update(base_url=self.url, token="access-first")
        self.assertIsInstance(paperboard.home_client(self.c), paperboard.TokenHome)
        self.assertTrue(paperboard.home_client(self.c).get("/api/states"))
        self.assertTrue(auth.retire(self.c, self.initial))
        self.assertFalse(self.ha.requests)

    def test_static_callback(self):
        for url in ("/ha-callback", "/ha-callback.js"):
            self.assertTrue(auth.serve_callback(self.handler, url))
            status, body, mime = self.handler.response.call_args.args
            self.assertEqual(status, 200)
            if url.endswith(".js"):
                self.assertIn("history.replaceState", body)
                self.assertIn("/api/hub/ha/finish", body)
                self.assertIn("javascript", mime)
            else:
                self.assertIn("/editor#connections", body)
        self.assertFalse(auth.serve_callback(self.handler, "/api/hub/ha/finish"))

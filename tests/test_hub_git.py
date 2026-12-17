"""Mock device authorization, repository discovery and refresh rotation."""
import copy
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from dashboard import hub_git as gh
from dashboard.access import Access


CLIENT = "Iv1.0123456789abcdef"


def revision(config):
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()


class GitHubTransportTests(unittest.TestCase):
    @patch("dashboard.hub_git.requests.Session")
    def test_provider_endpoints_and_redirects(self, factory):
        session = factory.return_value.__enter__.return_value
        session.post.return_value.status_code = 200
        session.post.return_value.json.return_value = {"error": "authorization_pending"}
        self.assertEqual(gh._request("oauth/access_token", client_id=CLIENT, device_code="private"),
                         {"error": "authorization_pending"})
        self.assertFalse(session.trust_env)
        args, options = session.post.call_args
        self.assertEqual(args[0], "https://github.com/login/oauth/access_token")
        self.assertEqual(options["data"], {"client_id": CLIENT, "device_code": "private"})
        self.assertFalse(options["allow_redirects"])
        session.get.return_value.status_code = 302
        with self.assertRaises(RuntimeError):
            gh._request("user/installations", token="ghu_private")
        args, options = session.get.call_args
        self.assertEqual(args[0], "https://api.github.com/user/installations")
        self.assertEqual(options["headers"], {"Authorization": "Bearer ghu_private"})
        self.assertFalse(options["allow_redirects"])
        session.get.return_value.status_code = 401
        with self.assertRaises(gh.Reconnect):
            gh._request("user/installations", token="ghu_private")


class GitHubAppTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.keys = Path(tmp.name)
        self.client = self.keys / "github-client-id"
        self.client.write_text(CLIENT)
        self.access = Access(self.keys)
        self.handler = SimpleNamespace(server=SimpleNamespace(local=False), response=Mock(),
                                       headers={"Host": "epaper.local", "Cookie": self.access.issue()})
        self.write = threading.Lock()
        self.restart = Mock()
        self.config = {"integrations": {"github": {"token": "", "repositories": ["org/project"]},
                                         "homeassistant": {"token": "unrelated-secret"}}}
        self.clock = Mock()
        self.clock.monotonic.return_value = 100
        self.clock.time.return_value = 1000
        self.request = Mock()
        for key, value in [("AUTH", self.keys), ("_PENDING", {}), ("time", self.clock),
                           ("_request", self.request)]:
            p = patch.object(gh, key, value)
            p.start()
            self.addCleanup(p.stop)

    def save(self, config):
        self.config = config

    def dispatch(self, action, **body):
        self.handler.response.reset_mock()
        if action != "poll":
            body.setdefault("revision", revision(self.config))
        self.assertTrue(gh.handle(self.handler, "/api/hub/github/" + action, body,
                                  self.access, self.write, lambda: self.config, revision,
                                  self.save, self.restart))
        self.handler.response.assert_called_once()
        result = self.handler.response.call_args.args
        for secret in ("unrelated-secret", "ghu_", "ghr_", "private-device", "paperboard-gh-v1:"):
            self.assertNotIn(secret, json.dumps(result))
        return result

    def begin(self):
        self.request.return_value = dict(verification_uri="https://github.com/login/device",
                                         user_code="ABCD-X123", device_code="private-device",
                                         interval=5, expires_in=900)
        status, response = self.dispatch("start")
        self.assertEqual(status, 200)
        self.assertEqual(response["user_code"], "ABCD-X123")
        self.assertEqual(response["interval"], 5)
        self.request.assert_called_with("device/code", client_id=CLIENT)
        return response["flow"]

    def connect(self):
        flow = self.begin()
        self.clock.monotonic.return_value += 5
        self.request.return_value = dict(access_token="ghu_first", refresh_token="ghr_first", expires_in=28800)
        status, r = self.dispatch("poll", flow=flow)
        self.assertEqual(status, 200)
        self.assertEqual(r, dict(ok=True, pending=False, revision=revision(self.config)))
        self.assertTrue(gh.oauth(self.config))
        self.assertEqual(self.config["integrations"]["github"]["repositories"], ["org/project"])
        self.assertNotIn("ghu_", json.dumps(self.config))
        self.assertNotIn("ghr_", json.dumps(self.config))
        return flow

    def test_disabled_and_token_fallback(self):
        self.client.unlink()
        self.assertFalse(gh.enabled())
        self.assertEqual(self.dispatch("start")[0], 422)
        self.client.write_text("https://other.example")
        self.assertFalse(gh.enabled())
        self.assertIs(gh.resolve(self.config), self.config)
        self.config["integrations"]["github"]["token"] = "github_pat_existing"
        self.assertIs(gh.resolve(self.config), self.config)
        self.request.assert_not_called()

    def test_account_binding_poll_cadence_and_one_shot(self):
        flow = self.begin()
        self.assertEqual(self.dispatch("poll", flow=flow), (200, dict(pending=True, interval=5)))
        self.assertEqual(self.request.call_count, 1)
        self.clock.monotonic.return_value += 5
        previous = self.handler.headers["Cookie"]
        self.handler.headers["Cookie"] = self.access.issue()
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 422)
        self.handler.headers["Cookie"] = previous
        self.request.return_value = {"error": "authorization_pending"}
        self.assertEqual(self.dispatch("poll", flow=flow), (200, dict(pending=True, interval=5)))
        self.request.assert_called_with("oauth/access_token", client_id=CLIENT,
                                        grant_type="urn:ietf:params:oauth:grant-type:device_code",
                                        device_code="private-device")
        self.clock.monotonic.return_value += 5
        self.request.return_value = {"error": "slow_down", "interval": 10}
        self.assertEqual(self.dispatch("poll", flow=flow), (200, dict(pending=True, interval=10)))
        self.clock.monotonic.return_value += 8
        self.assertEqual(self.dispatch("poll", flow=flow), (200, dict(pending=True, interval=2)))
        self.assertEqual(self.request.call_count, 3)
        self.clock.monotonic.return_value += 2
        self.request.return_value = {"access_token": "ghu_perpetual"}
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 200)
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 422)
        self.clock.time.return_value += 86400
        self.assertEqual(gh.resolve(self.config)["integrations"]["github"]["token"], "ghu_perpetual")
        self.assertEqual(self.request.call_count, 4)
        self.restart.assert_called_once()

    def test_rotation_and_removal(self):
        self.connect()
        snapshot = copy.deepcopy(self.config)
        self.assertEqual(gh.resolve(self.config)["integrations"]["github"]["token"], "ghu_first")
        self.clock.time.return_value += 28750
        self.request.reset_mock()
        self.request.return_value = dict(access_token="ghu_second", refresh_token="ghr_second", expires_in=28800)
        with ThreadPoolExecutor(4) as pool:
            updated = list(pool.map(gh.resolve, [self.config] * 4))
        for c in updated:
            self.assertEqual(c["integrations"]["github"]["token"], "ghu_second")
        self.request.assert_called_once_with("oauth/access_token", client_id=CLIENT,
                                             grant_type="refresh_token", refresh_token="ghr_first")
        self.assertEqual(self.config, snapshot)
        self.clock.time.return_value += 28801
        self.request.return_value = {"error": "bad_refresh_token"}
        with self.assertRaises(gh.Reconnect):
            gh.resolve(self.config)
        self.assertEqual(self.request.call_args.kwargs["refresh_token"], "ghr_second")
        self.assertFalse(list(self.keys.glob("gh-*.json")))

    def test_discovery_exposes_only_repository_names(self):
        self.connect()
        self.request.side_effect = [
            dict(total_count=2, installations=[dict(id=123), dict(id=456)]),
            dict(total_count=101, repositories=[dict(full_name="org/Z", private=True, description="hidden")]),
            dict(total_count=2, repositories=[dict(full_name="org/a"), dict(full_name="bad/<script>")]),
        ]
        self.assertEqual(self.dispatch("repos"), (200, dict(repositories=["org/a", "org/Z"], more=True)))
        self.request.assert_called_with("user/installations/456/repositories", token="ghu_first")

    def test_disconnect_and_client_change(self):
        self.connect()
        self.client.write_text("Iv1.abcdef0123456789")
        with self.assertRaises(gh.Reconnect):
            gh.resolve(self.config)
        blank = copy.deepcopy(self.config)
        blank["integrations"]["github"]["token"] = ""
        gh.retire(self.config, blank)
        self.assertFalse(list(self.keys.glob("gh-*.json")))

    def test_conflicts_expiry_and_denial(self):
        self.assertEqual(self.dispatch("start", revision="old")[0], 409)
        flow = self.begin()
        self.clock.monotonic.return_value += 900
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 422)
        flow = self.begin()
        self.clock.monotonic.return_value += 5
        self.request.return_value = {"error": "access_denied"}
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 422)
        flow = self.begin()
        self.clock.monotonic.return_value += 5
        self.config["integrations"]["github"]["repositories"] = []
        self.request.return_value = {"access_token": "ghu_changed"}
        self.assertEqual(self.dispatch("poll", flow=flow)[0], 409)
        self.assertFalse(list(self.keys.glob("gh-*.json")))
        self.restart.assert_not_called()

    def test_unexpected_login_location_and_failed_save(self):
        self.request.return_value = dict(verification_uri="https://other.invalid/login/device",
                                         user_code="ABCD-X123", device_code="private-device",
                                         interval=5, expires_in=900)
        self.assertEqual(self.dispatch("start")[0], 422)
        flow = self.begin()
        self.clock.monotonic.return_value += 5
        self.request.return_value = {"access_token": "ghu_attempt"}
        with patch.object(self, "save", side_effect=OSError("private-device")):
            self.assertEqual(self.dispatch("poll", flow=flow)[0], 422)
        self.assertFalse(list(self.keys.glob("gh-*.json")))
        self.assertFalse(gh.oauth(self.config))

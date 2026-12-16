"""Offline launcher tests. Run python -m unittest discover -s onboard."""

import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import subprocess
import tarfile
import threading
import unittest
from unittest.mock import Mock, patch

if __package__:
    from . import start
else:
    import start


def bundle(extra=None):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w:gz") as archive:
        archive.addfile(tarfile.TarInfo("device/install-device.sh"))
        if extra:
            archive.addfile(tarfile.TarInfo(extra))
    stream.seek(0)
    return stream


class LauncherTests(unittest.TestCase):
    def setUp(self):
        with patch.object(start, "identity_choices", return_value=[("Default", None)]):
            self.app = start.Launcher("ssh")
        self.request = dict(host="epaper.local", user="operator", mode="connect", key=0)

    def test_host_user_and_identity_validation(self):
        self.assertTrue(start.valid_host("epaper.local"))
        self.assertTrue(start.valid_host("192.168.1.75"))
        self.assertTrue(start.valid_host("pi-zero"))
        for invalid in ({"host": "-P"}, {"host": "pi; echo test"}, {"host": "127.0.0.1"},
                        {"host": "192.168.1.1:22"}, {"host": "host.example.com"}, {"user": "root"},
                        {"user": "-o"}, {"user": "pi@other"}, {"key": True}, {"key": -1},
                        {"key": "/tmp/key"}, {"mode": "shell"}, {"password": "never"}):
            with self.subTest(invalid=invalid), self.assertRaises(start.SetupError):
                self.app.start({**self.request, **invalid})

    def test_prebuilt_bundle_only(self):
        for name in ("../unsafe", "/absolute", "dashboard_config.json", "auth.json",
                     "sub/strava_token.json", ".ssh/identity", "saved.key"):
            with self.subTest(name=name), self.assertRaises(start.SetupError):
                start.check_bundle(bundle(name))
        archive = bundle("dashboard/widgets.py")
        self.assertEqual(start.check_bundle(archive), hashlib.sha256(archive.getvalue()).hexdigest())
        self.assertEqual(archive.tell(), 0)

    def test_key_file_path_never_served(self):
        local_key = Path(__file__).resolve()
        with patch.dict(os.environ, EPAPER_KEY=str(local_key)), patch.object(
                Path, "home", return_value=local_key.parent):
            app = start.Launcher("ssh")
        self.assertEqual(app.keys[0][1], local_key)
        self.assertNotIn(str(local_key), str(app.defaults()))
        command = start.ssh_command("ssh", "epaper.local", "operator", local_key, None)
        self.assertEqual(command[command.index("-i") + 1], str(local_key))
        self.assertIn("StrictHostKeyChecking=ask", command)
        self.assertIn("127.0.0.1:10885:127.0.0.1:10885", command)

    def flow(self, mode, output):
        archive = bundle()
        data = archive.getvalue()
        process = Mock()
        process.stdout = io.BytesIO(output)
        process.stdin = Mock(closed=False) if mode == "install" else None
        process.poll.return_value = None
        self.app.mode = mode
        states = []

        def opened(url):
            self.assertEqual(url, start.CONFIG_URL)
            self.assertEqual(self.app.phase, "ready")
            self.app.disconnect()

        update = self.app.update

        def record(*args, **kwargs):
            update(*args, **kwargs)
            states.append(self.app.state())

        with patch.object(start.socket, "getaddrinfo"), patch.object(start, "BUNDLE") as path, \
                patch.object(subprocess, "Popen", return_value=process) as launch, \
                patch.object(start, "wait_for_config"), patch.object(self.app, "update", record), \
                patch.object(start.webbrowser, "open_new_tab", side_effect=opened):
            path.open.return_value = archive
            self.app.run("epaper.local", "operator", None)
            self.assertNotIn("stderr", launch.call_args.kwargs)
            if mode == "connect":
                path.open.assert_not_called()
            elif b"upload" in output:
                process.stdin.write.assert_called_once_with(data)
                self.assertIn(hashlib.sha256(data).hexdigest(), launch.call_args.args[0][-1])
        return launch.call_args.args[0], states

    def test_connect_uses_existing_configurator(self):
        command, states = self.flow("connect", b"authenticated\nwaiting\nalive\n")
        self.assertNotIn("install-device", command[-1])
        self.assertNotIn("sudo", command[-1])
        self.assertEqual([s["phase"] for s in states][-3:], ["ready", "closing", "idle"])

    def test_install_sends_verified_archive_and_safe_progress(self):
        output = (b"authenticated\nupload\ninstall\nPrivate text\n"
                  b"PAPERBOARD_STAGE 55 Private text\nwaiting\nalive\n")
        command, states = self.flow("install", output)
        self.assertIn("sudo -n true", command[-1])
        self.assertIn("bash device/install-device.sh", command[-1])
        self.assertLess(command[-1].index("sha256sum"), command[-1].index("bash device"))
        self.assertIn(55, [state["progress"] for state in states])
        self.assertNotIn("Private text", str(states))
        self.assertIn("ready", [state["phase"] for state in states])

    def test_sudo_or_integrity_failure_cannot_open_configurator(self):
        for event in (b"sudo", b"board", b"checksum"):
            with self.subTest(event=event):
                _, states = self.flow("install", b"authenticated\n" + event + b"\n")
                self.assertEqual(states[-1]["phase"], "error")
                self.assertNotIn("ready", [state["phase"] for state in states])

    @patch.object(start.time, "sleep")
    @patch.object(http.client, "HTTPConnection")
    def test_only_open_the_local_paperboard_service(self, client, sleep):
        process = Mock()
        process.poll.return_value = None
        response = client.return_value.getresponse.return_value
        response.status = 200
        response.read.side_effect = [b"Unexpected page", b'{"local":false,"signedIn":true}',
                                     b'{"local":true,"signedIn":true}']
        start.wait_for_config(process)
        client.return_value.request.assert_called_with("GET", "/api/session")
        self.assertEqual(sleep.call_count, 2)
        process.poll.return_value = 1
        with self.assertRaises(start.SetupError):
            start.wait_for_config(process)


class BrowserBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.server = start.ThreadingHTTPServer((start.LOOPBACK, 0), start.Handler)
        with patch.object(start, "identity_choices", return_value=[]):
            self.server.app = start.Launcher("ssh")
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        self.headers = {"Origin": self.origin, "Content-Type": "application/json",
                        "X-Paperboard": self.server.app.token}

    def request(self, path, method="GET", headers=None, body=None):
        client = http.client.HTTPConnection(*self.server.server_address, timeout=2)
        self.addCleanup(client.close)
        client.request(method, path, body, headers or {})
        response = client.getresponse()
        self.addCleanup(response.close)
        return response

    def test_local_static_allowlist_and_boundaries(self):
        response = self.request("/")
        self.assertIn(self.server.app.token.encode(), response.read())
        self.assertIn("frame-ancestors 'none'", response.getheader("Content-Security-Policy"))
        self.assertEqual(self.request("/start.py").status, 404)
        self.assertEqual(self.request("/dashboard.tar.gz").status, 404)
        self.assertEqual(self.request("/", headers={"Host": "elsewhere"}).status, 403)
        self.assertEqual(self.request("/api/defaults").status, 403)
        self.assertEqual(self.request("/api/defaults", headers=self.headers).status, 200)

    def test_post_requires_exact_origin_csrf_and_json(self):
        for invalid in ({"Host": "elsewhere"}, {"Origin": "http://elsewhere"},
                        {"Origin": ""}, {"X-Paperboard": ""}, {"Sec-Fetch-Site": "cross-site"}):
            response = self.request("/api/start", "POST", {**self.headers, **invalid}, "{}")
            self.assertEqual(response.status, 403)
        wrong = {**self.headers, "Content-Type": "text/plain"}
        self.assertEqual(self.request("/api/start", "POST", wrong, "{}").status, 415)
        self.assertEqual(self.request("/api/start", "POST", self.headers, "x" * 1025).status, 400)
        with patch.object(self.server.app, "start") as start_mock:
            self.assertEqual(self.request("/api/start", "POST", self.headers, "{}").status, 200)
            start_mock.assert_called_once_with({})

    def test_live_stream(self):
        response = self.request("/api/events", headers=self.headers)
        self.assertEqual(json.loads(response.readline())["phase"], "idle")
        self.server.app.update("login")
        self.assertEqual(json.loads(response.readline())["phase"], "login")

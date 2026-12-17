"""Local editor API with a fictional HA server and a generated test pattern.

All outbound Home Assistant requests are mocked. No device account or camera
is used. The loopback web server points only at a temporary directory.
"""
import io
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests
from PIL import Image

import studio_server as web
from dashboard import hub, hub_camera as camera


ORIGIN = "https://ha.example.org"
CAMERA = "camera.test_device"
ROWS = [
    dict(entity_id=CAMERA, state="idle",
         attributes=dict(friendly_name="Back garden", access_token="hidden",
                         entity_picture="https://example.org/private")),
    dict(entity_id="camera.second", attributes=dict(friendly_name="http://example.org/private")),
    dict(entity_id="camera.third", attributes=dict(friendly_name="camera.third")),
    dict(entity_id="camera.not_available", state="unavailable"),
    dict(entity_id="camera.a/../private"), dict(entity_id="sensor.indoor"), None,
]


def response(data, mime="application/json", status=200, **headers):
    obj = requests.Response()
    obj.status_code = status
    obj.headers["Content-Type"] = mime
    obj.headers.update(headers)
    obj.raw = io.BytesIO(data if isinstance(data, bytes) else json.dumps(data).encode())
    return obj


def sample():
    out = io.BytesIO()
    Image.new("L", (48, 24), 128).save(out, "JPEG", comment=b"private metadata")
    return response(out.getvalue(), "image/jpeg")


class CameraImport(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for obj, name, value in ((web, "DATA", self.root), (web, "CONTROL", self.root),
                                 (web.paperboard, "RAM", self.root), (web, "restart", Mock())):
            p = patch.object(obj, name, value)
            p.start()
            self.addCleanup(p.stop)
        camera._TICKETS.clear()
        self.addCleanup(camera._TICKETS.clear)
        self.config = web.config()
        self.config["integrations"]["homeassistant"].update(token="test-only", base_url=ORIGIN)
        web.cfg.save_config(self.root, self.config, web.DEFAULTS)
        self.config = web.config()
        self.stamp = dict(revision=web.revision(self.config), version=hub.digest(hub.load(self.root)))
        self.server = web.Server(("127.0.0.1", 0), web.Handler, local=True)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, kwargs=dict(poll_interval=.01),
                         daemon=True).start()
        p = patch("requests.Session.request", side_effect=AssertionError("No real requests"))
        self.http = p.start()
        self.addCleanup(p.stop)

    def post(self, action, status=200, origin=None, **data):
        port = self.server.server_port
        client = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            body = json.dumps({**self.stamp, **data})
            client.request("POST", "/api/hub/"+action, body, headers={
                "Origin": origin or f"http://127.0.0.1:{port}", "Content-Type": "application/json"})
            res = client.getresponse()
            self.assertEqual(res.status, status)
            self.assertEqual(res.getheader("Cache-Control"), "no-store")
            raw = res.read()
            for secret in (b"test-only", b"private", b"hidden", b"token", b"example.org"):
                self.assertNotIn(secret, raw)
            self.assertNotRegex(raw, rb"camera\.[a-z0-9_]")
            if res.getheader("Content-Type") == "image/jpeg":
                return raw
            return json.loads(raw)
        finally:
            client.close()

    def test_list_then_one_still_with_no_persistence_or_automatic_recapture(self):
        self.http.side_effect = [response(ROWS), sample()]
        old = {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}
        options = self.post("cameras")["cameras"]
        self.assertEqual([o["label"] for o in options], ["Back garden", "Camera 2", "Camera 3"])
        self.assertEqual(self.http.call_count, 1)
        data = self.post("camera", id=options[0]["id"])
        with Image.open(io.BytesIO(data)) as image:
            self.assertEqual(image.size, (48, 24))
            self.assertFalse(image.getexif())
        self.post("camera", status=422, id=options[0]["id"])
        self.post("camera", status=422, id=options[1]["id"])
        self.assertEqual(self.http.call_count, 2)
        for call, path in zip(self.http.call_args_list, ("/api/states", "/api/camera_proxy/"+CAMERA)):
            self.assertEqual(call.args[:2], ("GET", ORIGIN+path))
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertTrue(call.kwargs["stream"])
        self.assertEqual(old, {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()})
        self.assertFalse(web.restart.called)

    def test_origin_session_version_and_ticket_required(self):
        self.post("cameras", status=403, origin="https://wrong.example.org")
        self.post("cameras", status=409, revision="outdated")
        self.post("cameras", status=409, version="outdated")
        self.post("camera", status=400, id="x"*32, url="https://example.org/ignored")
        self.post("camera", status=422, id=CAMERA)
        self.post("camera", status=422, id="a"*32)
        self.server.local = False
        with patch.object(web.ACCESS, "valid", return_value=False):
            self.post("cameras", status=401, origin=f"https://127.0.0.1:{self.server.server_port}")
        self.http.assert_not_called()

    def test_choices_expire_and_do_not_cross_sessions_or_revisions(self):
        with patch.object(camera.time, "monotonic", return_value=10):
            key = camera._list(ROWS, "one", "current")["cameras"][0]["id"]
            with self.assertRaises(camera._InputError):
                camera._consume("two", "current", key)
            with self.assertRaises(camera._InputError):
                camera._consume("one", "old", key)
        with patch.object(camera.time, "monotonic", return_value=131):
            with self.assertRaises(camera._InputError):
                camera._consume("one", "current", key)

    def test_refuse_redirect_media_stream_invalid_image_and_oversize(self):
        failures = [
            response({}, status=302, Location="https://example.org/private"),
            response({}, status=401), response(b"private", "multipart/x-mixed-replace"),
            response(b"<svg/>", "image/svg+xml"), response(b"broken", "image/jpeg"),
            response(b"", "image/jpeg", **{"Content-Length": str(camera._LIMIT+1)}),
            response(b"z"*(camera._LIMIT+1), "image/jpeg"),
            requests.Timeout("private address"),
        ]
        for failure in failures:
            self.http.side_effect = [response(ROWS), failure]
            ticket = self.post("cameras")["cameras"][0]["id"]
            self.post("camera", status=422, id=ticket)
        self.assertEqual(self.http.call_count, len(failures)*2)

    def test_oauth_and_paired_clients_use_authorized_origin_only(self):
        self.config["integrations"]["homeassistant"]["token"] = "paperboard-ha-v1:"+"0"*32
        self.http.side_effect = [response(ROWS), response(ROWS)]
        with patch.object(hub.hub_auth.Home, "_access", return_value="test-only") as access:
            self.assertEqual(camera._read(web, self.config), ROWS)
            access.assert_called_once()
        self.config["house"]["paired"] = True
        session = requests.Session()
        session.trust_env = False
        session.verify = "fictional-ca.pem"
        def get(path):
            self.assertEqual(path, "/api/")
            reply = response({})
            reply.url = ORIGIN + path
            for callback in session.hooks["response"]:
                callback(reply)
        home = SimpleNamespace(r=session, get=get)
        with patch.object(web.paperboard, "paired", return_value=True), \
             patch.object(web.paperboard, "home_client", return_value=home):
            self.assertEqual(camera._read(web, self.config), ROWS)
        self.assertEqual(self.http.call_args.args[:2], ("GET", ORIGIN+"/api/states"))
        self.assertFalse(session.hooks["response"])


if __name__ == "__main__":
    unittest.main()

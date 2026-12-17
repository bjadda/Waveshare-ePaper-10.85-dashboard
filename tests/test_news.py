"""RSS and Atom contract tests. No access to the internet or a real device."""
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from xml.etree.ElementTree import ParseError

from dashboard import dashboard_config, dashboard_defaults, hub, news


NOW = 1767225600
FEED = "https://news.example.org/local.xml"
RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>City &amp; County</title>
  <item><title><![CDATA[<b>New park</b> opens]]></title>
    <pubDate>Wed, 31 Dec 2025 23:55:00 GMT</pubDate><category>Outdoors</category>
    <link>https://example.org/a?utm_source=feed&amp;page=1</link>
    <enclosure url="https://example.org/ignored.jpg"/><description>Private text</description>
  </item>
  <item><title>Article without a date</title><link>/local</link></item>
  <item><title>Not an article</title><guid>opaque-id</guid></item>
  <item><title>Unsafe</title><link>javascript:alert(1)</link></item>
  <item><title>Unsafe</title><link>https://localhost/index</link></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Science</title>
  <entry><title>Comet visible</title><category term="Sky"/>
    <updated>2025-12-31T23:59:59Z</updated>
    <link rel="self" href="https://example.org/internal"/><link rel="alternate" href="/comet"/>
  </entry>
  <entry><title>Different headline</title>
    <link href="https://example.org/a?page=1"/><updated>2025-12-31T23:40:00Z</updated></entry>
  <entry><title>Expired headline</title>
    <link href="/old"/><updated>2024-01-01T12:00:00Z</updated></entry>
</feed>"""


def dns(ip):
    af = socket.AF_INET6 if ":" in ip else socket.AF_INET
    return af, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 443)


class News(unittest.TestCase):
    def setUp(self):
        for name in ("socket.socket.connect", "socket.getaddrinfo"):
            p = patch(name, side_effect=AssertionError("Network blocked"))
            p.start()
            self.addCleanup(p.stop)

    def test_no_subscriptions_by_default_or_after_removal(self):
        with patch.object(news, "_download") as fetch:
            cache = news.FeedCache()
            self.assertEqual(cache.sample(news.DEFAULT, NOW),
                             {"newsStatus": {"state": "disconnected", "ts": 0}, "news": []})
            self.assertIsNone(cache.worker)
            self.assertEqual(news.validate([], "old filter"), news.DEFAULT)
            self.assertEqual(news.validate([FEED, FEED], "  Sky  "), {"feeds": [FEED], "topic": "Sky"})
            fetch.assert_not_called()

    def test_reject_local_credentials_and_invalid_feed_settings(self):
        for url in ("http://example.org/feed", "file:///etc/hosts", "https://localhost/",
                    "https://router.local/", "https://u:p@example.org/", "https://example.org:8443/",
                    "https://127.0.0.1/", "https://[::1]/", "https://2130706433/", "https://127.1/",
                    "https://news.example.org\\@private/", FEED+"?token=a", FEED+"?%61pi_key=b",
                    FEED+"?auth=c", FEED+"\r\nBad: hello", FEED+"#fragment", None):
            with self.assertRaises(ValueError, msg=str(url)):
                news.validate([url])
        for feeds, topic in (([FEED]*7, ""), (None, ""), (FEED, ""), ([FEED], "x"*65)):
            with self.assertRaises(ValueError):
                news.validate(feeds, topic)

    def test_mixed_dns_and_reserved_addresses_are_blocked_before_connect(self):
        for address in ("10.0.0.1", "192.168.2.4", "127.0.0.1", "169.254.169.254",
                        "100.64.0.1", "224.0.0.1", "0.0.0.0", "192.0.2.1", "::1", "fc00::1",
                        "64:ff9b::a00:1", "::ffff:a00:1", "2002:c0a8:0101::"):
            with patch("socket.getaddrinfo", return_value=[dns("1.1.1.1"), dns(address)]):
                with self.assertRaises(ValueError, msg=address):
                    news._download(FEED)

    def test_tls_host_and_address_are_pinned_and_redirect_revalidated(self):
        with patch("socket.getaddrinfo", side_effect=[[dns("1.1.1.1")], [dns("10.1.1.1")]]) as lookups, \
             patch("socket.socket") as sockets, patch("ssl.create_default_context") as ctx, \
             patch("http.client.HTTPResponse") as response:
            response.return_value.status = 302
            response.return_value.getheader.return_value = "/rebound"
            with self.assertRaises(ValueError):
                news._download(FEED)
            raw = sockets.return_value.__enter__.return_value
            sockets.return_value.connect.assert_called_once_with(("1.1.1.1", 443))
            tls = ctx.return_value.wrap_socket
            tls.assert_called_once_with(raw, server_hostname="news.example.org")
            message = tls.return_value.__enter__.return_value.sendall.call_args.args[0]
            self.assertIn(b"Host: news.example.org\r\n", message)
            self.assertNotIn(b"Authorization", message)
            self.assertEqual(lookups.call_count, 2)

    def test_deadline_redirect_depth_and_size(self):
        with self.assertRaises(TimeoutError):
            news._remaining(time.monotonic()-1)
        with patch.object(news, "_request", return_value=(FEED, None)) as req:
            with self.assertRaises(ValueError):
                news._download(FEED)
            self.assertEqual(req.call_count, 4)
        with patch.object(news, "_resolve", return_value=[(socket.AF_INET, "1.1.1.1")]), \
             patch("socket.socket"), patch("ssl.create_default_context"), \
             patch("http.client.HTTPResponse") as response:
            response.return_value.status = 200
            response.return_value.length = None
            response.return_value.getheader.return_value = "identity"
            response.return_value.read.return_value = b"x"*(news.MAX_BYTES+1)
            with self.assertRaises(ValueError):
                news._download(FEED)
            response.return_value.read.assert_called_once_with(news.MAX_BYTES+1)

    def test_connect_falls_back_to_pinned_ipv6_address(self):
        v6 = "2606:4700:4700::1111"
        first, second = Mock(), Mock()
        first.connect.side_effect = TimeoutError
        with patch("socket.getaddrinfo", return_value=[dns("1.1.1.1"), dns("1.0.0.1"), dns(v6)]), \
             patch("socket.socket", side_effect=[first, second]):
            self.assertIs(news._connect("example.org", time.monotonic()+12), second)
        first.close.assert_called_once()
        second.connect.assert_called_once_with((v6, 443))

    def test_xml_types_text_dates_tracking_and_topic(self):
        entries = news.parse(FEED, RSS) + news.parse(FEED, ATOM)
        rows = news._headlines(entries, "", NOW)
        self.assertEqual([x["title"] for x in rows], ["Comet visible", "New park opens",
                                                     "Article without a date"])
        self.assertEqual(rows[1], dict(title="New park opens", source="City & County",
                                       url="https://example.org/a?page=1", ts=NOW-300))
        self.assertEqual(rows[2]["ts"], 0)
        self.assertEqual(rows[2]["url"], "https://news.example.org/local")
        self.assertNotIn("Private text", json.dumps(rows))
        self.assertNotIn("ignored.jpg", json.dumps(rows))
        self.assertEqual(news._headlines(entries, "Sky, OUTDOORS", NOW), rows[:2])
        self.assertEqual(news._headlines(entries, "park", NOW), rows[1:2])
        self.assertEqual(news._headlines(entries, "no match", NOW), [])

    def test_unsafe_or_malformed_xml_rejected(self):
        for xml in (b"<!DOCTYPE rss [<!ENTITY x 'test'>]><rss>&x;</rss>", RSS.replace(b"x", b"\0"),
                    b"<html/>", b"<feed><entry>", b"x"*(news.MAX_BYTES+1),
                    b"<rss>"+b"<b>"*35+b"</b>"*35+b"</rss>"):
            with self.assertRaises((ValueError, ParseError)):
                news.parse(FEED, xml)

    def test_poll_throttle_fallback_expiry_and_disconnect(self):
        cache = news.FeedCache()
        settings = news.validate([FEED], "park")
        with patch("time.time", return_value=NOW) as clock, \
             patch.object(news, "_download", return_value=(FEED, RSS)) as fetch:
            first = cache.sample(settings, NOW)
            self.assertEqual(first["newsStatus"]["state"], "pending")
            cache.worker.join(1)
            self.assertEqual(cache.sample(settings, NOW)["newsStatus"], dict(state="live", ts=NOW))
            self.assertEqual(cache.sample(news.validate([FEED], "unmatched"), NOW+1)["news"], [])
            cache.sample(settings, NOW+news.REFRESH-1)
            self.assertEqual(fetch.call_count, 1)
            fetch.side_effect = TimeoutError("private")
            clock.return_value += news.REFRESH
            cache.sample(settings, clock.return_value)
            cache.worker.join(1)
            fallback = cache.sample(settings, clock.return_value)
            self.assertEqual(fallback["newsStatus"], dict(state="cached", ts=NOW))
            self.assertEqual(len(fallback["news"]), 1)
            clock.return_value = NOW+news.EXPIRE
            expired = cache.sample(settings, clock.return_value)
            cache.worker.join(1)
            self.assertEqual(expired["news"], [])
            self.assertEqual(expired["newsStatus"]["state"], "unavailable")
            cache.sample(news.DEFAULT, clock.return_value)
            self.assertFalse(cache.entries)

    def test_hub_uses_versioning_and_keeps_settings_out_of_profile(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(news, "_download") as fetch:
            root = Path(folder)
            config = dashboard_config.load_config(root, dashboard_defaults.dashboard_config_defaults())
            app = SimpleNamespace(DATA=root, CONTROL=root, WRITE=threading.Lock(), ACCESS=Mock(),
                                  config=lambda: config, revision=lambda c: "r", restart=Mock(),
                                  paperboard=SimpleNamespace(cached=lambda name: {}, paired=lambda: False))
            handler = Mock()
            doc = hub.load(root)
            doc["started"] = 123
            hub.save(root, doc)
            req = dict(feeds=[FEED], topic="park", revision="r", version=hub.digest(doc))
            hub.post(app, handler, "/api/hub/news", req)
            status, output = handler.response.call_args.args
            self.assertEqual(status, 200)
            self.assertEqual(output["news"]["state"], "pending")
            self.assertEqual(output["news"]["feeds"], [FEED])
            self.assertNotIn(FEED, json.dumps(output["project"]))
            self.assertEqual(output["started"], 123)
            self.assertTrue((root/"hub-refresh.request").exists())
            hub.post(app, handler, "/api/hub/news", req)
            self.assertEqual(handler.response.call_args.args[0], 409)
            req.update(version=output["version"], feeds=[])
            hub.post(app, handler, "/api/hub/news", req)
            self.assertEqual(hub.load(root), doc)
            fetch.assert_not_called()
            app.restart.assert_not_called()


if __name__ == "__main__":
    unittest.main()

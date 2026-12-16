"""Exercise the modular display readers without credentials, hardware or I/O."""
import json
import unittest
from datetime import datetime
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import requests

from dashboard import board_sources as src

NOW = int(datetime(2025, 1, 16, 13, 10).timestamp())
HOUR = NOW - 600


def state(raw, unit="", **attrs):
    return dict(state=raw, attributes=dict(unit_of_measurement=unit, **attrs))


def response(payload, code=200):
    return Mock(status_code=code, json=Mock(return_value=payload))


class TestBoardSources(unittest.TestCase):
    def setUp(self):
        src._CACHE.clear()
        self.addCleanup(src._CACHE.clear)
        self.clock = self.guard("time.time", return_value=NOW)
        self.guard("requests.Session.request", side_effect=AssertionError("No network in tests"))
        self.guard("dashboard.board_sources._system", return_value={})
        self.home = Mock()
        self.home.get.return_value = None

    def guard(self, path, **kwargs):
        guard = patch(path, **kwargs)
        self.addCleanup(guard.stop)
        return guard.start()

    def test_named_sensor_deduplication_and_opt_in(self):
        config = dict(profiles={"mine": {"tiles": [{"sensor": "sensor.air"}]}},
                      sources=dict(lab=["sensor.air"], air=["sensor.air", "sensor.missing"]),
                      integrations=dict(homeassistant=dict(entities=[
                          dict(entity_id="sensor.air", label="Test room", unit="ppm"),
                          dict(entity_id="sensor.other", label="Do not fetch")])))
        self.home.get.side_effect = [state(752, private="never echo this"), state("unknown")]
        readings = src.fetch(self.home, config, {})
        self.assertEqual(self.home.get.call_count, 2)
        self.assertEqual(readings["air"], [{"label": "Test room", "value": "752", "unit": "ppm"}])
        self.assertEqual(readings["air"], readings["lab"])
        self.assertEqual(readings["sensors"], {"sensor.air": readings["air"][0]})
        self.assertNotIn("never echo this", json.dumps(readings, allow_nan=False))

    def test_services_gap_unknown_and_same_minute_repoll(self):
        config = dict(sources=dict(services=["binary_sensor.network"]))
        self.home.get.side_effect = [state(v) for v in ("on", "off", "on", "unavailable")]
        one = src.fetch(self.home, config, {})
        self.clock.return_value += 120
        two = src.fetch(self.home, config, {}, one)
        self.assertEqual(two["services"][0]["history"][-3:], [100, None, 0])
        again = src.fetch(self.home, config, {}, two)
        self.assertEqual(again["services"][0]["history"][-3:], [100, None, 100])
        self.clock.return_value += 60
        last = src.fetch(self.home, config, {}, again)
        self.assertEqual(last["services"][0]["value"], "—")
        self.assertEqual(last["services"][0]["history"], [None] * 26 + [100, None, 100, None])
        self.assertEqual(one["services"][0]["history"], [None] * 29 + [100])

    def test_reject_paths_throttle_transport_failures(self):
        self.home.get.side_effect = TimeoutError("Private address")
        config = dict(sources=dict(services=["../../invalid", "sensor.name?bad",
                                             "switch.control", "sensor.a", "sensor.b", "sensor.c"]))
        result = src.fetch(self.home, config, {})
        self.assertEqual([args.args[0] for args in self.home.get.call_args_list],
                         ["/api/states/sensor.a", "/api/states/sensor.b"])
        self.assertEqual(result["services"], [])
        self.assertNotIn("Private address", json.dumps(result))

    def test_calendar_deduplication_and_cached_event_expiration(self):
        config = dict(widgets=dict(calendar=True), sources=dict(events=["calendar.work"]))
        title = "Morning work"
        soon, later = src._iso(NOW+30), src._iso(NOW+120)
        self.home.get.side_effect = [
            state("off", start_time=soon, message=title),
            [dict(start=dict(dateTime=soon), summary=title, description="Private"),
             dict(start=later, summary="Lunch")],
            state("off", start_time=later, message="Lunch")]
        stock = dict(calendar=dict(last_success=src._iso(NOW), events=[
            dict(start=soon, title=title), dict(start=src._iso(NOW-30), title="Ended"),
            dict(start=src._iso(NOW+240), title="Call", location="Private")]))
        result = src.fetch(self.home, config, stock)
        self.assertEqual([e["title"] for e in result["events"]], [title, "Lunch", "Call"])
        self.assertNotIn("Private", json.dumps(result))
        self.clock.return_value += 60
        stock["calendar"]["stale"] = True
        self.assertEqual(src.fetch(self.home, config, stock)["events"],
                         [{"ts": NOW+120, "title": "Lunch"}])
        self.assertEqual(self.home.get.call_count, 3)

    def test_disabled_integrations_cannot_use_old_data(self):
        config = dict(integrations={"github": {"repositories": ["test/repo"]}})
        stock = {"calendar": {"last_success": src._iso(NOW),
                              "events": [dict(start=src._iso(NOW+60), title="Test")]},
                 "openai": {"updated_at": src._iso(NOW),
                            "primary_window": {"used_percent": 45, "reset_at": src._iso(NOW+600)}}}
        sample = src.fetch(None, config, stock)
        for key in ("events", "codex", "github"):
            self.assertFalse(sample[key])
        self.home.get.assert_not_called()

    def test_ha_weekly_only_and_codex_limit_reset(self):
        self.home.get.return_value = state("45", "%")
        config = dict(sources={"codex": ["", "sensor.week"]}, widgets={"openai": True})
        stock = {"openai": {"updated_at": src._iso(NOW),
                            "primary_window": {"used_percent": 0, "reset_at": src._iso(NOW+30)}}}
        self.assertEqual(src.fetch(self.home, config, stock)["codex"], dict(short=0, weekly=45))
        self.clock.return_value += 60
        self.assertEqual(src.fetch(self.home, config, stock)["codex"], dict(weekly=45))
        self.home.get.return_value = state("103", "%")
        self.assertFalse(src.fetch(self.home, config, stock)["codex"])

    def test_quarter_hour_price_schedule_averaged_and_sorted(self):
        values = [100, 0, -100, 60, 140, 220, 100, 40]
        rates = [dict(start=src._iso(HOUR+i*900), value=v) for i, v in enumerate(values)]
        self.home.get.return_value = state("100", "øre/kWh", raw_today=rates[::-1])
        config = dict(sources=dict(prices=["sensor.tariff"]))
        out = src.fetch(self.home, config, {})
        self.assertFalse(out["price_history"])
        self.assertEqual(out["prices"], [dict(ts=HOUR, price=.15), dict(ts=HOUR+3600, price=1.25)])
        self.home.get.assert_called_once_with("/api/states/sensor.tariff")

    def test_bare_daily_arrays_do_not_repeat_a_stale_day(self):
        data = state(1, "NOK/kWh", today=list(range(24)), tomorrow=[0.0]*24)
        rows = src._schedule(data, NOW)
        self.assertEqual([row["price"] for row in rows], list(range(13, 24)) + [0])
        data["last_updated"] = src._iso(NOW - 86400*3)
        self.assertFalse(src._schedule(data, NOW))

    def test_history_time_weighted_and_filtered_to_the_inherited_price(self):
        config = dict(house=dict(sensors={"price": "sensor.price"}))
        history = [[dict(last_changed=src._iso(HOUR-7200), state="2"),
                    dict(last_changed=src._iso(HOUR-6300), state="4"),
                    dict(last_changed=src._iso(HOUR-2000), state="unavailable")]]
        self.home.get.side_effect = [state(1.55, "kr/kWh"), history, state(1.25, "kr/kWh")]
        result = src.fetch(self.home, config, {})
        self.assertTrue(result["price_history"])
        self.assertEqual(result["prices"], [dict(ts=HOUR-7200, price=3.5), dict(ts=HOUR, price=1.55)])
        path = urlsplit(self.home.get.call_args.args[0])
        self.assertTrue(path.path.startswith("/api/history/period/"))
        self.assertEqual(parse_qs(path.query)["filter_entity_id"], ["sensor.price"])
        self.assertEqual(src.fetch(self.home, config, {})["prices"][-1]["price"], 1.25)
        self.assertEqual(self.home.get.call_count, 3)

    @patch("requests.Session.get")
    def test_github_first_repository_only_and_request_budget(self, get):
        get.side_effect = [response({"total_count": 0}), response({"total_count": 3}),
                           response([dict(commit=dict(committer={"date": src._iso(NOW-60)},
                                                       message="Fix a test\nPrivate details"))])]
        config = dict(widgets={"github": True}, integrations=dict(github=dict(
            repositories=["testing/widget", "testing/another"], token="Private")))
        expected = dict(repository="testing/widget", prs=0, issues=3,
                        commit="Fix a test", ts=NOW-60)
        sample = src.fetch(None, config, {})
        self.assertEqual(sample["github"], expected)
        self.assertNotIn("Private", json.dumps(sample))
        self.clock.return_value += 600
        self.assertEqual(src.fetch(None, config, {})["github"], expected)
        self.assertEqual(get.call_count, 3)
        for call in get.call_args_list:
            self.assertTrue(call.args[0].startswith("https://api.github.com/"))
            self.assertFalse(call.kwargs["allow_redirects"])

    @patch("requests.Session.get")
    def test_github_unavailable_requires_fresh_matching_stock(self, get):
        get.side_effect = requests.RequestException("Private")
        config = dict(widgets={"github": True}, integrations=dict(github=dict(
            repositories=["testing/widget"])))
        stock = dict(github=dict(last_success=src._iso(NOW),
                                 repos=[dict(repo="testing/other", pulls=1, issues=2)]))
        self.assertFalse(src.fetch(None, config, stock)["github"])
        stock["github"]["repos"].append(dict(repo="testing/widget", pulls=3, issues=7))
        self.assertEqual(src.fetch(None, config, stock)["github"],
                         dict(repository="testing/widget", prs=3, issues=7))
        stock["github"]["stale"] = True
        self.assertFalse(src.fetch(None, config, stock)["github"])
        self.assertEqual(get.call_count, 3)


class TestSystem(unittest.TestCase):
    @patch("dashboard.board_sources.Path.read_text",
           side_effect=["MemTotal: 1000 kB\nMemAvailable: 400 kB\n", "42.1 16.34", "45700"])
    @patch("dashboard.board_sources._ticks", return_value=(100, 20))
    def test_linux_stats(self, ticks, read_text):
        with patch.dict(src._CACHE, {"cpu": (50, 10)}):
            self.assertEqual(src._system(), dict(cpu=80, ram=60, uptime=42, temp=45.7))

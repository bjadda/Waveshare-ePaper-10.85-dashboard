"""Offline cross-provider regressions. All devices and readings are fictional."""

import json
import unittest
from unittest.mock import Mock, patch

from dashboard import board_sources, house_readings, hub_sources as hub


NOW = 1767225600


def sensor(value, unit, at=NOW):
    return {"state": str(value), "attributes": {"unit_of_measurement": unit},
            "last_updated": at, "last_reported": at}


class Portability(unittest.TestCase):
    def setUp(self):
        for target, options in [
            ("time.time", {"return_value": NOW}),
            ("socket.socket.connect", {"side_effect": AssertionError("Network blocked")}),
            ("requests.Session.request", {"side_effect": AssertionError("HTTP blocked")}),
            ("dashboard.hub_sources._ha_client", {"side_effect": AssertionError("No device client")}),
            ("dashboard.board_sources._system", {"return_value": {}}),
        ]:
            guard = patch(target, **options)
            guard.start()
            self.addCleanup(guard.stop)
        hub._GITHUB_CACHE.clear()
        self.addCleanup(hub._GITHUB_CACHE.clear)
        self.home = Mock()
        self.samples = {
            "extras": {"ts": NOW, "pi": {"cpu": 32}},
            "weather": {"ts": NOW, "temp": 7.5},
        }

    def test_explicit_bindings_survive_ha_disconnect(self):
        bindings = {"cpu1": "sensor.nas_cpu", "outside": "sensor.probe_temperature",
                    "p1pct": "sensor.other_printer_progress", "p1remain": "sensor.layers_left"}
        report = {"p1pct": 99, "p1layer": 3, "p1total": 7}
        with patch.object(hub, "test_bambu", return_value=report):
            data = hub.fetch({"hub_bambu": True}, bindings, samples=self.samples)
        self.assertTrue(bindings.keys().isdisjoint(data["fields"]))
        self.assertEqual(data["fields"]["piCPU"]["value"], 32)
        self.assertEqual(data["fields"]["p1total"]["value"], 7)
        self.assertEqual(data["providers"]["homeassistant"]["state"], "disconnected")

    def test_ha_printer_does_not_hide_lan_reconnect(self):
        self.home.get.return_value = sensor(60, "%")
        with patch.object(hub, "test_bambu", side_effect=hub._Reconnect("private message")):
            data = hub.fetch({"hub_bambu": True}, {"p2pct": "sensor.printer_progress"},
                             samples=self.samples, client=self.home)
        self.assertEqual(data["fields"]["p2pct"]["value"], 60)
        self.assertEqual(data["providers"]["bambu"], dict(count=0, state="reconnect", ts=0))
        self.assertEqual(data["providers"]["homeassistant"]["count"], 1)
        self.assertNotIn("private message", json.dumps(data))

    def test_failed_ha_request_is_not_hidden_by_earlier_results(self):
        self.home.get.side_effect = [sensor(15, "°C"), type("Reconnect", (RuntimeError,), {})()]
        data = hub.fetch({}, {"outside": "sensor.probe", "cpu1": "sensor.server"},
                         samples=self.samples, client=self.home)
        self.assertEqual(data["fields"]["outside"]["value"], 15)
        self.assertIsNone(data["fields"]["cpu1"]["value"])
        self.assertEqual(data["providers"]["homeassistant"]["state"], "reconnect")

    def test_old_print_progress_is_not_live(self):
        for ts in ("2001-02-02T00:00:00+00:00", NOW-601, NOW+61, None):
            self.home.get.return_value = sensor(60, "%", at=ts)
            data = hub.fetch({}, {"p2pct": "sensor.printer_progress"}, samples=self.samples,
                             client=self.home)
            field = data["fields"]["p2pct"]
            self.assertEqual(field["state"], "stale", ts)
            self.assertIsNone(field["value"])

    def test_recent_house_poll_does_not_reset_age_of_inherited_signals(self):
        self.home.get.side_effect = [sensor(60, "%", NOW-601), sensor(18, "°C", NOW-601)]
        entities = {"p3c_progress": "sensor.print_progress", "living_c": "sensor.probe"}
        cfg = {"house": {"paired": True, "sensors": entities}}
        home = house_readings.fetch(self.home, entities)
        fields = hub.fetch(cfg, samples={"home": home})["fields"]
        self.assertEqual(fields["p1pct"]["state"], "stale")
        self.assertEqual(fields["living"]["value"], 18)
        self.assertEqual(fields["living"]["ts"], NOW-601)
        self.assertEqual(self.home.get.call_count, 2)

    def test_milli_and_mega_are_distinct(self):
        for key, suffix in (("grid", "W"), ("daily", "Wh")):
            self.assertEqual(hub._converted(key, 1000, "m" + suffix), .001)
            self.assertEqual(hub._converted(key, 1000, suffix), 1)
            self.assertEqual(hub._converted(key, 1000, "M" + suffix), 1_000_000)
        self.assertEqual(hub._converted("grid", 1, "mW"), .000001)
        self.assertIsNone(hub._converted("grid", 1, "mWh"))
        self.assertEqual(house_readings._value("today_kwh", sensor(1000, "mWh")), .001)
        self.assertEqual(house_readings._value("today_kwh", sensor(1, "MWh")), 1000)

    def test_price_currency_reaches_calculated_costs(self):
        self.home.get.side_effect = [sensor(50, "EUR/MWh"), sensor(10, "kWh"),
                                     sensor(2, "kW"), sensor(125, "EUR")]
        bindings = {"rate": "sensor.tariff", "daily": "sensor.today",
                    "grid": "sensor.power", "monthCost": "sensor.cost"}
        fields = hub.fetch({}, bindings, samples=self.samples, client=self.home)["fields"]
        for key, value, unit in [("rate", .05, "EUR/kWh"), ("cost", .5, "EUR"),
                                 ("hourCost", .1, "EUR/h"), ("monthCost", 125, "EUR")]:
            self.assertEqual((fields[key]["value"], fields[key]["unit"]), (value, unit))

    def test_managed_modes_share_one_github_poll_and_keep_their_formats(self):
        repo = "owner/project"
        config = {"widgets": {"github": True}, "integrations": {"github": {"repositories": [repo]}}}
        session = Mock()
        def response(value):
            return Mock(status_code=200, json=Mock(return_value=value))
        session.get.side_effect = [
            response({"full_name": repo}), response([]),
            *[response({"total_count": n}) for n in (1, 2, 3)],
            response([{"commit": {"message": "Change\nprivate notes", "committer": {"date": NOW-120}}}]),
            response({"workflow_runs": [{"name": "Tests", "conclusion": "success"}]})]
        with patch("requests.Session") as http:
            http.return_value.__enter__.return_value = session
            classic = hub.classic_github(repo, "", NOW)
            board = board_sources.fetch(None, config, {}, shared_github=hub.modular_github)
            current = hub.fetch(config, samples=self.samples)
        self.assertEqual(http.call_count, 1)
        self.assertEqual(session.get.call_count, 7)
        self.assertEqual((classic["pulls"], classic["issues"], classic["workflow_status"]),
                         (1, 2, "success"))
        self.assertEqual(board["github"], dict(repository=repo, commit="Change", ts=NOW-120,
                                                prs=1, issues=2))
        self.assertEqual(current["fields"]["reviews"]["value"], 3)
        self.assertEqual(current["fields"]["build"]["value"], "Passed")
        self.assertNotIn("commit_ts", current["fields"])
        self.assertNotIn("private", json.dumps([classic, board, current]))

    def test_failed_adapter_does_not_stop_other_readers_or_echo_details(self):
        adapter = Mock(side_effect=RuntimeError("sensitive address"))
        with patch.dict(hub.ADAPTERS, weather=adapter), self.assertLogs(level="WARNING") as log:
            data = hub.fetch({}, samples=self.samples)
        self.assertEqual(data["providers"]["weather"]["state"], "unavailable")
        self.assertEqual(data["fields"]["piCPU"]["value"], 32)
        self.assertNotIn("sensitive address", json.dumps([log.output, data]))


if __name__ == "__main__":
    unittest.main()

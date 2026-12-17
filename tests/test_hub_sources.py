"""Offline Integration Hub contract and isolation tests. No device or network."""
import json
import ssl
import unittest
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock, patch

from dashboard import hub_sources as hub


NOW = int(datetime(2026, 1, 6, 12, 30).timestamp())


def sensor(entity, value, unit="", at=NOW, **attrs):
    return dict(entity_id=entity, state=value, last_updated=at,
                attributes=dict(unit_of_measurement=unit, **attrs))


def config():
    return dict(house=dict(paired=True, labels={"p3c": "A", "a1": "B", "ev": "Car"},
                           sensors={"living_c": "sensor.deck", "p3c_progress": "sensor.a_print_progress",
                                    "a1_bed": "sensor.b_bed_temperature", "grid_w": "sensor.power"}),
                integrations=dict(homeassistant={"token": "", "base_url": ""}), widgets={})


class HubSources(unittest.TestCase):
    def setUp(self):
        self.clock = self.guard("time.time", return_value=NOW)
        self.home = Mock()
        self.guard("dashboard.hub_sources._ha_client", return_value=self.home)
        self.guard("requests.Session.request", side_effect=AssertionError("No network"))
        self.guard("dashboard.board_sources._system", return_value={})
        hub._GITHUB_CACHE.clear()
        self.addCleanup(hub._GITHUB_CACHE.clear)
        hub.board_sources._CACHE.clear()
        self.addCleanup(hub.board_sources._CACHE.clear)

    def guard(self, path, **options):
        p = patch(path, **options)
        self.addCleanup(p.stop)
        return p.start()

    def test_discovery_maps_known_printers_vehicle_vacuum_and_filters_private_values(self):
        self.home.get.return_value = [
            sensor("sensor.a_print_progress", "45", "%", friendly_name="Printer A progress"),
            sensor("sensor.b_bed_temperature", 52, "°C"),
            sensor("sensor.a_nozzle_temperature", 200, "°C"),
            sensor("sensor.b_print_status", "running"),
            sensor("sensor.deck", 23, "°C"),
            sensor("sensor.enyaq_battery_level", 51, "%"),
            sensor("vacuum.downstairs", "cleaning", battery_level=66, private="REDACTED"),
            sensor("sensor.downstairs_cleaned_area", 12, "m²"),
            sensor("sensor.living_room_co2", "unavailable", "ppm"),
            sensor("sensor.api_token", "REDACTED"),
            sensor("sensor.phone_geocoded_location", "REDACTED"),
            sensor("person.someone", "REDACTED"),
            sensor("text.door_code", "REDACTED"),
            sensor("sensor.secret", 3, "m", friendly_name="REDACTED"),
            sensor("sensor.foo", "REDACTED"),
            sensor("sensor.last_status", "https://example.com/REDACTED"),
            sensor("sensor.label", 3, "m", friendly_name="REDACTED@example.org"),
            sensor("sensor.private", 2, "m", friendly_name="Access code REDACTED"),
            sensor("sensor.value", "NaN", "%"),
            sensor("sensor.bad", "24", "m", private="REDACTED"),
            {"state": 2, "entity_id": []}, None]
        result = hub.discover(config())
        self.home.get.assert_called_once_with("/api/states")
        self.assertNotIn("REDACTED", json.dumps(result, allow_nan=False))
        rows = {r["id"]: r for r in result}
        for entity, key in {
            "sensor.a_print_progress": "p1pct", "sensor.b_bed_temperature": "p2bed",
            "sensor.a_nozzle_temperature": "p1nozzle", "sensor.b_print_status": "p2status",
            "sensor.deck": "living", "sensor.enyaq_battery_level": "charge",
            "vacuum.downstairs": "robotStatus", "vacuum.downstairs#battery_level": "robotBattery",
            "sensor.downstairs_cleaned_area": "robotArea", "sensor.living_room_co2": "co2"
        }.items():
            self.assertEqual(rows[entity]["hint"], key, entity)
        self.assertEqual(rows["sensor.living_room_co2"]["state"], "unavailable")
        self.assertEqual(rows["sensor.value"]["state"], "unavailable")
        self.assertEqual(rows["sensor.b_print_status"]["value"], "Running")
        self.assertEqual(rows["vacuum.downstairs#battery_level"]["value"], 66)

    def test_validate_bindings_rejects_control_domains_secret_keys_and_prototype_names(self):
        for bad in (None, [], {"__proto__": "sensor.a"}, {"constructor": "sensor.a"},
                    {"prototype": "sensor.a"}, {"grid": "sensor.key"},
                    {"living": "sensor.path?a=2"}, {"living": "sensor.a#bad"},
                    {"grid": "vacuum.rob#name"}, {"grid": "lock.front"},
                    {"grid": "sensor.secret_key"}, {"grid": False},
                    {"custom_x" + str(i): "sensor.a" for i in range(97)}):
            with self.assertRaises(ValueError, msg=str(bad)):
                hub.validate(bad)
        self.assertEqual(hub.validate({"custom_1": " sensor.a ", "grid": ""}),
                         {"custom_1": "sensor.a", "grid": ""})
        hub.catalog()["p1left"].clear()
        self.assertEqual(hub.catalog()["p1left"]["unit"], "min")

    def test_inherited_samples_do_not_repeat_ha_fetch_or_report_stale_grid(self):
        c = config()
        c["house"]["sensors"].update(p3c_hours="sensor.a_remaining_time",
                                     bed_c="sensor.bedroom", cable="binary_sensor.plugged_in")
        home = dict(ts=NOW, living_c=25, bed_c=22, grid_w=3500, cable="off",
                    p3c_progress=0, p3c_hours=1.5, a1_bed=23)
        data = hub.fetch(c, samples={"home": home})
        fields = data["fields"]
        for key, expected in dict(p1left=90, p1pct=0, p2bed=23, grid=3.5,
                                  watts=3500, cable=False, meanTemp=23.5, roomSpan=3).items():
            self.assertEqual(fields[key]["value"], expected)
        self.assertEqual(fields["p1pct"]["device"], "A")
        self.assertEqual(data["providers"]["bambu"]["count"], 3)
        self.home.get.assert_not_called()
        home.update(grid_w=None, grid_stale=True)
        out = hub.fetch(c, samples={"home": home})["fields"]
        self.assertEqual(out["grid"]["state"], "stale")
        self.assertNotIn("watts", out)
        self.assertNotIn("living", hub.fetch(c, {"living": ""}, {"home": home})["fields"])

    def test_override_and_custom_readings_deduplicate_and_convert(self):
        states = {r["entity_id"]: r for r in [
            sensor("sensor.temperature", "68", "°F", friendly_name="Workshop"),
            sensor("sensor.power", "4100", "W"),
            sensor("sensor.printing_remaining_time", 120, "s"),
            sensor("sensor.broken", 12, "kg"),
            sensor("binary_sensor.motion", "off"),
            sensor("vacuum.dusty", "docked", battery_level=90),
            sensor("sensor.price", 165, "øre/kWh")]}
        self.home.get.side_effect = lambda path: states[path.split("/")[-1]]
        out = hub.fetch({}, dict(living="sensor.temperature", grid="sensor.power",
                                  p1left="sensor.printing_remaining_time", co2="sensor.broken",
                                  motionUp="binary_sensor.motion", robotStatus="vacuum.dusty",
                                  robotBattery="vacuum.dusty#battery_level", rate="sensor.price",
                                  custom_t="sensor.temperature"), client=self.home)
        self.assertEqual(self.home.get.call_count, 7)
        fields = out["fields"]
        self.assertEqual(fields["living"]["value"], 20)
        self.assertEqual(fields["custom_t"]["value"], 68)
        self.assertEqual(fields["custom_t"]["label"], "Workshop")
        self.assertEqual(fields["motionUp"]["value"], False)
        self.assertEqual(fields["p1left"]["value"], 2)
        self.assertEqual(fields["co2"]["state"], "unavailable")
        self.assertEqual(fields["grid"]["value"], 4.1)
        self.assertEqual(fields["rate"]["value"], 1.65)
        self.assertEqual(fields["robotBattery"]["value"], 90)
        self.assertEqual(fields["robotStatus"]["value"], "Docked")
        self.assertEqual(out["providers"]["roborock"]["count"], 2)

    def test_many_selected_fields_use_one_batch_and_ignore_unselected_rows(self):
        self.home.get.return_value = [sensor("sensor.t" + str(k), k, "°C") for k in range(20)]
        self.home.get.return_value.append(sensor("sensor.token", "SECRET"))
        result = hub.fetch({}, {"custom_" + str(i): "sensor.t" + str(i) for i in range(12)}, client=self.home)
        self.home.get.assert_called_once_with("/api/states")
        self.assertEqual(len(result["fields"]), 12)
        self.assertNotIn("SECRET", json.dumps(result, allow_nan=False))

    def test_unitless_inherited_readings_use_same_units_before_first_house_sample(self):
        c = config()
        c["house"]["sensors"] = {"grid_w": "sensor.meter", "p3c_hours": "sensor.printer"}
        self.home.get.side_effect = [sensor("sensor.meter", 2450), sensor("sensor.printer", .5)]
        out = hub.fetch(c)["fields"]
        self.assertEqual(out["grid"]["value"], 2.45)
        self.assertEqual(out["p1left"]["value"], 30)

    def test_unsupported_automatic_match_keeps_discoverable_native_unit(self):
        self.home.get.return_value = [
            sensor("sensor.grid_import", 15, "kWh"),
            sensor("sensor.grid_import_power", 815, "W"),
            sensor("sensor.roborock_vacuum_error", "none"),
            sensor("sensor.printer_print_progress", 400, "%")]
        by_id = {item["id"]: item for item in hub.discover(config())}
        self.assertEqual(by_id["sensor.grid_import"]["hint"], "")
        self.assertEqual(by_id["sensor.grid_import"]["unit"], "kWh")
        self.assertEqual(by_id["sensor.grid_import_power"]["hint"], "grid")
        self.assertEqual(by_id["sensor.roborock_vacuum_error"]["value"], "None")
        self.assertEqual(by_id["sensor.printer_print_progress"]["hint"], "")

    def test_robot_suggestions_prefer_distinct_sensors_without_confusing_lifetime_totals(self):
        self.home.get.return_value = [
            sensor("vacuum.roborock_s7", "docked", battery_level=72),
            sensor("sensor.roborock_s7_status", "charging"),
            sensor("sensor.roborock_s7_battery", 73, "%"),
            sensor("sensor.roborock_s7_cleaning_area", 17, "m²"),
            sensor("sensor.roborock_s7_total_cleaning_area", 240, "m²")]
        rows = hub.discover(config())
        self.assertEqual(len(rows), 6)
        hints = {r["hint"]: r["value"] for r in rows if r["hint"]}
        self.assertEqual(hints, {"robotStatus": "Charging", "robotBattery": 73,
                                 "robotArea": 17, "robotTotalArea": 240})

    def test_stock_readers_require_timestamps_and_suppress_offline_progress(self):
        c = dict(widgets=dict(bambu=True, roborock=True))
        stock = dict(printer=dict(status="Running", percentage=44, layers="50/100", ts=NOW),
                     roborock=dict(status="Clean", current_area=20, battery=34, ts=NOW))
        live = hub.fetch(c, samples={"stock": stock})["fields"]
        self.assertEqual(live["robotBattery"]["value"], 34)
        self.assertEqual(live["p1remain"]["value"], 50)
        stock["printer"]["status"] = "OFFLINE"
        stock["roborock"]["ts"] -= 181
        offline = hub.fetch(c, samples={"stock": stock})["fields"]
        self.assertFalse(offline["p1online"]["value"])
        self.assertNotIn("robotBattery", offline)
        self.assertNotIn("p1pct", offline)

    def test_ha_disconnect_and_revocation_never_resurrect_values(self):
        c = config()
        old = hub.fetch(c, samples={"home": dict(ts=NOW, living_c=21, grid_w=0, p3c_progress=12, a1_bed=20)})
        self.home.get.side_effect = type("Reconnect", (RuntimeError,), {})("private")
        current = hub.fetch(c, previous=old)
        self.assertEqual(current["providers"]["homeassistant"]["state"], "reconnect")
        self.assertIsNone(current["fields"]["grid"]["value"])
        self.assertNotIn("private", json.dumps(current))
        c["house"]["paired"] = False
        out = hub.fetch(c, samples={"home": dict(ts=NOW, living_c=21)}, previous=old)
        self.assertEqual(out["fields"], {})
        self.assertEqual(out["providers"]["homeassistant"]["state"], "disconnected")

    def test_weather_system_calendar_and_derived_use_actual_samples(self):
        weather = dict(temp=3, humidity=88, feels=-2, code=71, ts=NOW, sunrise=NOW-3600, sunset=NOW+7200,
                       hourly=[dict(ts=NOW+3600, rain=90, temp=1, code=71, location="private")])
        extras = dict(ts=NOW, pi=dict(cpu=10, ram=20, uptime=7200),
                      events=[dict(title="Meeting", ts=NOW+600, private="private")], codex=dict(short=0))
        c = dict(widgets=dict(calendar=True, openai=True))
        result = hub.fetch(c, samples=dict(weather=weather, extras=extras))
        self.assertNotIn("private", json.dumps(result))
        for key, value in dict(outside=3, feels=-2, humidity=88, rain=90, weather="Snow",
                               event="Meeting", skyPhase="Daylight", sunLeft=120, daylight=180,
                               shortFree=100, piUptime=2, cpu1=10).items():
            self.assertEqual(result["fields"][key]["value"], value)
        self.assertEqual(result["series"]["hourly"][0]["rain"], 90)
        self.clock.return_value += 7200
        result = hub.fetch(c, samples=dict(weather=weather, extras=extras))
        self.assertEqual(result["providers"]["weather"]["state"], "stale")
        self.assertNotIn("event", result["fields"])
        self.assertNotIn("outside", result["fields"])

    def test_ha_calendar_only_retrieves_selected_title_and_time(self):
        self.home.get.side_effect = [
            sensor("calendar.agenda", "off"),
            [dict(start=NOW+300, summary="Sync", location="private", description="private")]]
        data = hub.fetch({}, dict(event="calendar.agenda"), client=self.home)
        self.assertNotIn("private", json.dumps(data))
        self.assertEqual(data["fields"]["event"]["value"], "Sync")
        self.assertEqual(data["series"]["events"], [{"ts": NOW+300, "title": "Sync"}])

    def test_github_reads_real_fields_and_caches_by_repository_and_token(self):
        def response(data):
            return Mock(status_code=200, json=Mock(return_value=data))
        repo = "owner/my-project"
        session = self.guard("requests.Session").return_value.__enter__.return_value
        days = NOW // 86400
        weeks = [dict(week=(days-i)*86400, days=[0, 1, 2, 3, 4, 5, 6]) for i in range(0, 98, 7)]
        session.get.side_effect = [
            response({"full_name": repo, "default_branch": "dev"}),
            Mock(status_code=202),
            *[response(dict(total_count=i)) for i in (0, 4, 9)],
            response([dict(commit=dict(message="Latest change\nprivate"))]),
            response(dict(workflow_runs=[dict(id=22, conclusion="success", run_started_at=NOW-180, updated_at=NOW+9999)])),
            response(dict(total_count=2, jobs=[dict(completed_at=NOW-60), dict(completed_at=NOW)])),
            response(weeks), Mock(status_code=401)]
        gh = dict(token="private", repositories=[repo])
        c = dict(integrations={"github": gh}, widgets={"github": True})
        old = hub.fetch(c)
        self.assertEqual(old["providers"]["github"]["state"], "live")
        self.assertNotIn("private", json.dumps(old))
        for key, value in dict(branch="dev", prs=0, issues=4, reviews=9, commit="Latest change",
                               build="Passed", buildTime=3, commits=0).items():
            self.assertEqual(old["fields"][key]["value"], value)
        self.assertEqual(len(old["series"]["commits"]), 91)
        self.assertFalse(session.trust_env)
        self.assertFalse(session.get.call_args.kwargs["allow_redirects"])
        self.clock.return_value += 120
        self.assertEqual(hub.fetch(c)["providers"]["github"]["ts"], NOW)
        self.assertEqual(session.get.call_count, 9)
        gh["token"] = "new token"
        result = hub.fetch(c)
        self.assertEqual(result["providers"]["github"]["state"], "reconnect")
        self.assertNotIn("repo", result["fields"])
        c["widgets"]["github"] = False
        self.assertEqual(hub.fetch(c)["providers"]["github"]["state"], "disconnected")

    def test_github_check_is_bounded_and_does_not_echo_failed_credentials(self):
        for invalid in ("owner/..", "../repo", "https://example.org", "owner/repo?key"):
            with self.assertRaises(ValueError):
                hub.test_github(invalid)
        session = self.guard("requests.Session").return_value.__enter__.return_value
        session.get.return_value = Mock(status_code=404, text="credential")
        with self.assertRaises(ValueError) as err:
            hub.test_github("owner/repo", "credential")
        self.assertNotIn("credential", str(err.exception))
        session.get.return_value = Mock(status_code=200, json=Mock(return_value={"full_name": "owner/repo"}))
        self.assertEqual(hub.test_github("owner/repo")["repo"], "owner/repo")
        self.assertEqual(session.get.call_count, 2)

    def test_bambu_probe_uses_verified_lan_tls_and_only_status_messages(self):
        for addr in ("127.0.0.1", "8.8.8.8", "0.0.0.0", "169.254.0.1", "example.org", "[::1]"):
            with self.assertRaises(ValueError):
                hub.test_bambu(addr, "12345678", "abcdef99")
        serial = "A01PRINTERXX"
        topic = "device/" + serial + "/"
        conn = Mock()
        conn.connect.side_effect = lambda *args, **kwargs: conn.on_connect(conn, {}, {}, 0)
        def loop(timeout):
            data = dict(print=dict(gcode_state="RUNNING", mc_percent=25, mc_remaining_time=10,
                                    bed_temper=48, nozzle_temper=220, print_error=0, file="private"))
            conn.on_message(conn, {}, SimpleNamespace(topic=topic+"report", payload=json.dumps(data).encode()))
            return 0
        conn.loop.side_effect = loop
        mqtt = SimpleNamespace(Client=Mock(return_value=conn), MQTTv311=4)
        modules = {"paho": SimpleNamespace(mqtt=SimpleNamespace(client=mqtt)),
                   "paho.mqtt": SimpleNamespace(client=mqtt), "paho.mqtt.client": mqtt}
        with patch.dict("sys.modules", modules):
            values = hub.test_bambu("192.168.10.23", serial, "pass1234")
        ctx = conn.tls_set_context.call_args.args[0]
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertGreaterEqual(ctx.cert_store_stats()["x509_ca"], 5)
        conn.subscribe.assert_called_once_with(topic+"report")
        conn.publish.assert_called_once()
        self.assertEqual(json.loads(conn.publish.call_args.args[1])["pushing"]["command"], "pushall")
        self.assertEqual(values["p1pct"], 25)
        self.assertEqual(values["p1nozzle"], 220)
        self.assertFalse(values["p1error"])
        self.assertNotIn("private", json.dumps(values))
        self.assertNotIn("pass1234", json.dumps(values))
        conn.disconnect.assert_called_once()

    def test_direct_printer_is_explicit_and_cannot_overwrite_explicit_ha_bindings(self):
        probe = self.guard("dashboard.hub_sources.test_bambu", return_value={"p1pct": 99, "p1status": "Idle"})
        c = {"integrations": {"bambu": dict(ip="192.168.1.23", serial="12345678", access_code="abcdef99")}}
        self.assertNotIn("p1pct", hub.fetch(c)["fields"])
        probe.assert_not_called()
        c["hub_bambu"] = True
        self.home.get.return_value = sensor("sensor.progress", 74, "%")
        data = hub.fetch(c, {"p1pct": "sensor.progress"}, client=self.home)
        self.assertEqual(data["fields"]["p1pct"]["value"], 74)
        self.assertEqual(data["fields"]["p1status"]["value"], "Idle")
        self.assertNotIn("abcdef99", json.dumps(data))


if __name__ == "__main__":
    unittest.main()

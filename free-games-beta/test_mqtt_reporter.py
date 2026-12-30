# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from datetime import datetime, timezone, timedelta
from mqtt_reporter import fresh_report, discovery, states, STORES, installed_extension_version, update_status, ReleaseMonitor

NOW = datetime.now(timezone.utc)
def report(age=0):
    return {"schema": 1, "reportedAt": (NOW-timedelta(seconds=age)).isoformat(timespec="seconds"),
            "lastCheckAt": None, "nextCheckAt": None, "confirmedCount": 2, "libraryHistory": [],
            "stores": {s: {"enabled": s=="epic", "login": "signed_in",
                           "check": {"state": "ok", "lastOkAt": None, "lastErrorAt": None},
                           "claim": {"state": "unknown", "lastOkAt": None, "lastErrorAt": None}}
                       for s in STORES}}

class ReporterTests(unittest.TestCase):
    def test_freshness_and_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.json"
            self.assertIsNone(fresh_report(p, NOW))
            for age in (30, 181, -30):
                p.write_text(json.dumps(report(age)))
                self.assertEqual(fresh_report(p, NOW) is not None, age == 30)
            legacy = report()
            del legacy["stores"]["fab"]
            p.write_text(json.dumps(legacy))
            self.assertIsNone(fresh_report(p, NOW))
            p.write_text("{}")
            self.assertIsNone(fresh_report(p, NOW))
    def test_discovery(self):
        configs = list(discovery("test"))
        self.assertEqual(len(configs), 27)
        self.assertEqual(len({p["unique_id"] for _, p in configs}), 27)
        self.assertTrue(all(p["expire_after"] == 90 for _, p in configs))
    def test_states(self):
        values, attrs = states(report())
        self.assertEqual(values["epic_login"], "signed_in")
        self.assertEqual(values["steam_login"], "disabled")
        self.assertEqual(values["fab_login"], "disabled")
        self.assertEqual(attrs, {"games": []})
        active = report()
        active["stores"]["fab"]["enabled"] = True
        active["stores"]["fab"]["login"] = "signed_out"
        active["stores"]["fab"]["claim"]["state"] = "error"
        active["libraryHistory"] = [{"store":"fab","title":"Asset","recordedAt":NOW.isoformat(timespec="seconds")}]
        values, attrs = states(active)
        self.assertEqual(values["fab_login"], "signed_out")
        self.assertEqual(values["fab_check"], "ok")
        self.assertEqual(values["fab_claim"], "error")
        self.assertEqual(values["confirmed_count"], 2)
        self.assertEqual(attrs["games"][0]["store"], "fab")
        configs = {p["default_entity_id"] for _, p in discovery("test")}
        for stage in ("login","check","claim"):
            self.assertIn("sensor.free_games_beta_fab_"+stage, configs)
        self.assertEqual(values["confirmed_count"], 2)


    def test_version_monitor(self):
        self.assertEqual(update_status("4.4.0", "4.4.1"), "available")
        self.assertEqual(update_status("4.10.0", "4.9.0"), "current")
        self.assertEqual(update_status("4.4.0", "4.4.0"), "current")
        self.assertEqual(update_status(None, "4.4.0"), "unknown")
        self.assertEqual(update_status("4.4.0", "broken"), "unknown")
        with tempfile.TemporaryDirectory() as d:
            manifest = Path(d) / "manifest.json"
            manifest.write_text('{"version":"4.4.0"}')
            self.assertEqual(installed_extension_version(manifest), "4.4.0")
            manifest.write_text('{"version":"4.4.1.10","version_name":"4.4.1"}')
            self.assertEqual(installed_extension_version(manifest), "4.4.1")
            manifest.write_text('{"version":"4.4.1.10","version_name":"5.0.0"}')
            self.assertIsNone(installed_extension_version(manifest))
            manifest.write_text('{"version":"garbage"}')
            self.assertIsNone(installed_extension_version(manifest))
        with patch("mqtt_reporter.installed_extension_version", return_value="4.4.0"), patch("mqtt_reporter.latest_extension_version", side_effect=["4.4.1", None]) as fetch:
            monitor = ReleaseMonitor()
            self.assertEqual(monitor.values(0)["extension_update"], "available")
            self.assertEqual(monitor.values(60)["upstream_version"], "4.4.1")
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(monitor.values(21600)["extension_update"], "unknown")
            self.assertEqual(monitor.values(21601)["extension_update"], "unknown")
            self.assertEqual(fetch.call_count, 2)


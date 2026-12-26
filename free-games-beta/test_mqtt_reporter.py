# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone, timedelta
from mqtt_reporter import fresh_report, discovery, states, STORES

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
            p.write_text("{}")
            self.assertIsNone(fresh_report(p, NOW))
    def test_discovery(self):
        configs = list(discovery("test"))
        self.assertEqual(len(configs), 21)
        self.assertEqual(len({p["unique_id"] for _, p in configs}), 21)
        self.assertTrue(all(p["expire_after"] == 90 for _, p in configs))
    def test_states(self):
        values, attrs = states(report())
        self.assertEqual(values["epic_login"], "signed_in")
        self.assertEqual(values["steam_login"], "disabled")
        self.assertEqual(values["confirmed_count"], 2)
        self.assertEqual(attrs, {"games": []})


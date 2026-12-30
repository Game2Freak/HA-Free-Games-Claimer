# SPDX-License-Identifier: GPL-3.0-only
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from claim_history import ClaimHistory

NOW = datetime(2026, 12, 30, 18, 5, tzinfo=timezone.utc)

def row(seq, store, title, at="2026-12-30T18:00:00Z"):
    return {"sequence": seq, "store": store, "title": title, "recordedAt": at}

def report(rows=None):
    out = {"reportedAt":"2026-12-30T18:05:00Z", "confirmedCount":99,
           "libraryHistory":[{"title":"Previously owned", "store":"epic"}]}
    if rows is not None:
        out["confirmedClaims"] = rows
    return out

class HistoryTests(unittest.TestCase):
    def test_persist_and_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"history.sqlite3"
            history = ClaimHistory(path)
            r = report([row(7,"epic","Game"),row(8,"fab","Asset"),row(9,"gog",None)])
            result = history.observe(r,NOW)
            self.assertEqual(result["total"],3)
            self.assertEqual(result["month"],3)
            self.assertEqual(result["total_attributes"]["stores"]["fab"],1)
            self.assertEqual(result["total_attributes"]["stores"]["steam"],0)
            self.assertEqual(result["total_attributes"]["recent"][0]["title"],None)
            self.assertNotIn("Previously owned",str(result))
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            # Subsequent reports and a new process/connection do not increment.
            self.assertEqual(history.observe(r,NOW)["total"],3)
            self.assertEqual(ClaimHistory(path).observe(r,NOW)["total"],3)
            # New confirmations after a reset use a different timestamp.
            reset = report([row(1,"epic","Game","2026-12-30T18:01:00Z")])
            self.assertEqual(ClaimHistory(path).observe(reset,NOW)["total"],4)
            older = report([row(7,"epic","Game","2026-12-30T18:00:00+00:00")])
            self.assertEqual(history.observe(older,NOW)["total"],4)

    def test_month_boundary_legacy_and_future(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"history.sqlite3"
            history=ClaimHistory(path)
            self.assertIsNone(history.observe(None,NOW))
            self.assertFalse(path.exists())
            legacy = history.observe(report(),NOW)
            self.assertEqual(legacy["status"],"legacy_report")
            self.assertEqual(legacy["total"],0)
            r=report([row(1,"steam","Nov game","2026-11-30T23:59:59Z"),
                      row(2,"prime","Dec offer","2026-12-01T00:00:00Z"),
                      row(3,"fab","Future","2026-12-31T00:00:00Z")])
            data=history.observe(r,NOW)
            self.assertEqual(data["status"],"ready")
            self.assertEqual(data["total"],2)
            self.assertEqual(data["month"],1)
            self.assertEqual(data["month_attributes"]["month"],"2026-12")
            january=history.observe(report([]),datetime(2027,1,1,tzinfo=timezone.utc))
            self.assertEqual(january["total"],2)
            self.assertEqual(january["month"],0)
            self.assertEqual(history.observe(report(),NOW)["total"],2)

    def test_bounds_and_unsupported_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"history.sqlite3"
            history=ClaimHistory(path)
            r=report([row(i,"epic",f"Game {i}") for i in range(1,51)])
            data=history.observe(r,NOW)
            self.assertEqual(data["total"],50)
            self.assertEqual(len(data["total_attributes"]["recent"]),20)
            self.assertEqual(data["total_attributes"]["recent"][0]["title"],"Game 50")
            with sqlite3.connect(path) as db:
                db.execute("PRAGMA user_version=99")
            with self.assertRaises(ValueError):
                history.observe(report([]),NOW)
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM confirmations").fetchone()[0],50)

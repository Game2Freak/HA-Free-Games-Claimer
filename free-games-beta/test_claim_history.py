# SPDX-License-Identifier: GPL-3.0-only
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from claim_history import ClaimHistory, RunHistory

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
            self.assertEqual(result["total_attributes"]["latest_by_store"]["fab"]["title"],"Asset")
            self.assertIsNone(result["total_attributes"]["latest_by_store"]["steam"])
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


    def test_utc_day_and_week_preserve_existing_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"history.sqlite3"
            history=ClaimHistory(path)
            data=history.observe(report([
                row(1,"epic","Sunday","2026-12-27T23:59:59Z"),
                row(2,"steam","Monday","2026-12-28T00:00:00Z"),
                row(3,"fab","Tuesday","2026-12-29T23:59:59Z"),
                row(4,"gog","Today","2026-12-30T00:00:00Z"),
            ]),NOW)
            self.assertEqual((data["total"],data["month"],data["week"],data["day"]),(4,4,3,1))
            self.assertEqual(data["day_attributes"]["stores"]["gog"],1)
            self.assertEqual(data["week_attributes"]["week_start"],"2026-12-28")
            self.assertEqual(data["week_attributes"]["stores"]["steam"],1)
            # January 1 belongs to the same ISO week, but not the same UTC month.
            jan=ClaimHistory(path).observe(report([]),datetime(2027,1,1,tzinfo=timezone.utc))
            self.assertEqual((jan["total"],jan["month"],jan["week"],jan["day"]),(4,0,3,0))
            with sqlite3.connect(path) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0],1)


class RunHistoryTests(unittest.TestCase):
    def test_start_then_finish_and_persist(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"runs.sqlite3"
            history=RunHistory(path)
            start="2026-12-30T18:00:00.000Z"
            end="2026-12-30T18:01:00.000Z"
            self.assertIsNone(history.observe(None,NOW))
            self.assertFalse(path.exists())
            data=history.observe(dict(report(),runEvents={"lastStart":start,"lastFinish":None}),NOW)
            self.assertEqual(data["total"],1)
            self.assertEqual(data["attributes"]["counts"]["start_only"],1)
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            finish={"startedAt":start,"endedAt":end,"status":"finished","observedClaims":1,
                    "stores":[{"store":"epic","result":"ok"}],"claims":[{"store":"epic","title":"PRIVATE"}]}
            r=dict(report(),runEvents={"lastStart":start,"lastFinish":finish})
            data=RunHistory(path).observe(r,NOW)
            self.assertEqual(data["attributes"]["counts"],{"total":1,"start_only":0,"finished":1,"ended_with_error":0})
            self.assertEqual(data["attributes"]["periods"]["day"]["finished"],1)
            self.assertEqual(data["attributes"]["recent"][0]["stores"],[{"store":"epic","result":"ok"}])
            self.assertNotIn("PRIVATE",str(data))
            self.assertEqual(RunHistory(path).observe(r,NOW)["total"],1)
            # A repeated older start cannot revert an already completed record.
            old=history.observe(dict(report(),runEvents={"lastStart":start,"lastFinish":None}),NOW)
            self.assertEqual(old["attributes"]["counts"]["finished"],1)
            legacy=history.observe(report(),NOW)
            self.assertEqual(legacy["status"],"legacy_report")
            self.assertEqual(legacy["total"],1)

    def test_short_run_error_start_only_and_future(self):
        with tempfile.TemporaryDirectory() as tmp:
            history=RunHistory(Path(tmp)/"runs.sqlite3")
            start="2026-12-28T00:00:00.000Z"
            end="2026-12-28T00:01:00.000Z"
            finish={"startedAt":start,"endedAt":end,"status":"ended_with_error","observedClaims":0,"stores":[],"claims":[]}
            data=history.observe(dict(report(),runEvents={"lastStart":"2026-12-30T18:00:00.000Z","lastFinish":finish}),NOW)
            self.assertEqual(data["total"],2)
            self.assertEqual(data["attributes"]["counts"]["start_only"],1)
            self.assertEqual(data["attributes"]["counts"]["ended_with_error"],1)
            self.assertEqual(data["attributes"]["periods"]["week"]["total"],2)
            self.assertEqual(data["attributes"]["periods"]["day"]["total"],1)
            future="2026-12-31T00:00:00.000Z"
            data=history.observe(dict(report(),runEvents={"lastStart":future,"lastFinish":None}),NOW)
            self.assertEqual(data["total"],2)
            jan=history.observe(report(),datetime(2027,1,1,tzinfo=timezone.utc))
            self.assertEqual(jan["attributes"]["periods"]["week"]["total"],2)
            self.assertEqual(jan["attributes"]["periods"]["month"]["total"],0)
            with sqlite3.connect(history.path) as db:
                db.execute("PRAGMA user_version=99")
            with self.assertRaises(ValueError):
                history.observe(report(),NOW)

    def test_recent_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            history=RunHistory(Path(tmp)/"runs.sqlite3")
            for n in range(25):
                start=f"2026-12-30T17:{n:02d}:00.000Z"
                history.observe(dict(report(),runEvents={"lastStart":start,"lastFinish":None}),NOW)
            data=history.observe(report(),NOW)
            self.assertEqual(data["total"],25)
            self.assertEqual(len(data["attributes"]["recent"]),20)
            self.assertEqual(data["attributes"]["counts"]["start_only"],25)

    def test_reliability_explicit_results_only(self):
        from datetime import timedelta
        with tempfile.TemporaryDirectory() as tmp:
            history=RunHistory(Path(tmp)/"runs.sqlite3")
            for index, result in enumerate(("ok","network","captcha","not_free","signed_out","changed")):
                start=(NOW-timedelta(minutes=20-index*3)).isoformat()
                end=(NOW-timedelta(minutes=19-index*3)).isoformat()
                finished={"startedAt":start,"endedAt":end,"status":"finished",
                          "observedClaims":0,"stores":[{"store":"epic","result":result}],"claims":[]}
                r=dict(report(),runEvents={"lastStart":start,"lastFinish":finished})
                data=history.observe(r,NOW)
                history.observe(r,NOW)
            stats=data["reliability"]["epic"]
            self.assertEqual((stats["observations"],stats["ok"],stats["not_free"],stats["attention"],stats["attention_streak"]),(6,1,1,4,2))
            self.assertEqual(stats["ok_percent"],20.0)
            self.assertIsNone(data["reliability"]["steam"]["ok_percent"])
            self.assertEqual(data["reliability"]["steam"]["observations"],0)
            self.assertEqual(history.observe(report(),NOW+timedelta(days=31))["reliability"]["epic"]["observations"],0)

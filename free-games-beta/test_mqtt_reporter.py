# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
from datetime import datetime, timezone, timedelta
from claim_history import ClaimHistory, RunHistory
from mqtt_reporter import fresh_report, inspect_report, publish_cycle, discovery, states, STORES, installed_extension_version, update_status, ReleaseMonitor, ClaimBatch, latest_source_commit, local_storage, worker_status, schedule_status, reliability_state, health_summary

NOW = datetime.now(timezone.utc).replace(microsecond=0)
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
        self.assertEqual(len(configs), 49)
        self.assertEqual(len({p["unique_id"] for _, p in configs}), 49)
        self.assertTrue(all(p["expire_after"] == 90 for _, p in configs))
        rows = {p["default_entity_id"]: p for _, p in configs}
        for key in ("reporting_status","extension_version","upstream_version","extension_update","upstream_source_status","local_storage_status"):
            self.assertNotIn("availability_topic", rows["sensor.free_games_beta_"+key])
        for key in ("heartbeat","confirmed_count","epic_claim","fab_login"):
            self.assertEqual(rows["sensor.free_games_beta_"+key]["availability_topic"],"free_games_beta/test/availability")
        self.assertEqual(rows["sensor.free_games_beta_reporting_status"]["entity_category"],"diagnostic")
        self.assertEqual(rows["sensor.free_games_beta_extension_version"]["json_attributes_topic"],"free_games_beta/test/extension_version_attributes")
        for key in ("confirmed_count","epic_check","fab_claim"):
            self.assertEqual(rows["sensor.free_games_beta_"+key]["json_attributes_topic"],"free_games_beta/test/"+key+"_attributes")
    def test_diagnostic_status_and_feed_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.json"
            monitor = Mock()
            monitor.values.return_value = {"extension_version":"4.4.1","upstream_version":"4.4.0","extension_update":"current"}
            cases = [(None,"missing"),(report(180),"healthy"),(report(181),"stale"),
                     (report(-15),"healthy"),(report(-16),"clock_skew"),({"PRIVATE":"secret"},"invalid"),(report(),"healthy")]
            for contents, expected in cases:
                if contents is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_text(json.dumps(contents))
                self.assertEqual(inspect_report(p, NOW)[1],expected)
                with patch("mqtt_reporter.publish") as send:
                    self.assertEqual(publish_cycle(Mock(),"root",monitor,p,NOW),expected)
                    messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                    self.assertEqual(messages["root/reporting_status"],expected)
                    self.assertEqual(messages["root/extension_version"],"4.4.1")
                    from upstream_lock import load_lock
                    pin=load_lock()
                    self.assertEqual(messages["root/extension_version_attributes"]["pinned_source_commit"],pin["commit"])
                    self.assertEqual(messages["root/extension_version_attributes"]["published_upstream_version"],"4.4.0")
                    self.assertEqual(messages["root/availability"],"online" if expected=="healthy" else "offline")
                    self.assertEqual("root/confirmed_count" in messages,expected=="healthy")
                    self.assertEqual("root/recent_games_attributes" in messages,expected=="healthy")
                    self.assertEqual("root/confirmed_count_attributes" in messages,expected=="healthy")
                    self.assertEqual("root/fab_claim_attributes" in messages,expected=="healthy")
                    self.assertNotIn("PRIVATE",str(messages))
                    self.assertNotIn("secret",str(messages))
                    self.assertFalse(send.call_args_list[-2].kwargs.get("retain",False))
                    self.assertTrue(send.call_args_list[-1].kwargs.get("retain",False))
            p.write_bytes(b"x"*262145)
            self.assertEqual(inspect_report(p, NOW)[1],"invalid")
            with patch.object(Path,"open", side_effect=PermissionError("PRIVATE")):
                self.assertEqual(inspect_report(p,NOW),(None,"read_error",None))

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


    def test_claim_batch_only_matches_new_confirmations(self):
        tracker = ClaimBatch()
        old = report(60)
        self.assertEqual(tracker.update(old)["claims"], [])
        new = report()
        new["confirmedCount"] = 6
        new["libraryHistory"] = [{"title":"Already owned","store":"epic","recordedAt":new["reportedAt"]}]
        def row(seq, title, store="epic", at=None):
            return {"sequence":seq,"store":store,"title":title,"recordedAt":at or (NOW-timedelta(seconds=5)).isoformat()}
        new["confirmedClaims"] = [row(1,"Old"),row(3,"New"),row(4,None,"fab"),
                                  row(5,"Ambiguous"),row(5,"Other"),row(6,"Old timestamp",at=old["reportedAt"]),
                                  row(8,"Future sequence")]
        batch = tracker.update(new)
        self.assertEqual((batch["from_count"],batch["to_count"]),(2,6))
        self.assertEqual(batch["claims"],[{"store":"epic","title":"New"},{"store":"fab","title":None}])
        self.assertEqual(tracker.update(new)["claims"],[])
        reset = dict(new,confirmedCount=0,reportedAt=(NOW+timedelta(seconds=1)).isoformat())
        self.assertEqual(tracker.update(reset)["claims"],[])
        next_report = dict(new,confirmedCount=1,reportedAt=(NOW+timedelta(seconds=2)).isoformat())
        self.assertEqual(tracker.update(next_report)["claims"],[])
        tracker.update(None)
        self.assertEqual(tracker.update(new)["claims"],[])
        self.assertEqual(ClaimBatch().update(new)["claims"],[])

    def test_publish_attributes_before_count_and_preserve_store_dates(self):
        tracker = ClaimBatch()
        tracker.update(report(60))
        new = report()
        new["confirmedCount"] = 3
        new["confirmedClaims"] = [{"sequence":3,"store":"epic","title":"New","recordedAt":new["reportedAt"]}]
        new["stores"]["epic"]["check"]["lastOkAt"] = new["reportedAt"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.json"
            p.write_text(json.dumps(new))
            monitor = Mock()
            monitor.values.return_value = {}
            with patch("mqtt_reporter.publish") as send:
                publish_cycle(Mock(),"root",monitor,p,NOW,tracker)
                topics = [call.args[1] for call in send.call_args_list]
                self.assertLess(topics.index("root/confirmed_count_attributes"),topics.index("root/confirmed_count"))
                messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/confirmed_count_attributes"]["claims"],[{"store":"epic","title":"New"}])
                self.assertEqual(messages["root/epic_check_attributes"]["last_success_at"],new["reportedAt"])
                self.assertIsNone(messages["root/fab_check_attributes"]["last_success_at"])

    def test_history_failure_does_not_break_feed(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.json"
            new = report()
            new["confirmedClaims"] = [{"sequence":2,"store":"fab","title":"Asset","recordedAt":new["reportedAt"]}]
            p.write_text(json.dumps(new))
            monitor = Mock()
            monitor.values.return_value = {}
            history = ClaimHistory(Path(d)/"history.sqlite3")
            with patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,p,NOW,claim_history=history),"healthy")
                messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/history_total"],"1")
                self.assertEqual(messages["root/history_status"],"ready")
                self.assertEqual(messages["root/confirmed_count"],"2")
                self.assertEqual(messages["root/history_total_attributes"]["stores"]["fab"],1)
            with patch.object(history,"observe",side_effect=OSError("PRIVATE")), patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,p,NOW,claim_history=history),"healthy")
                messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/history_status"],"storage_error")
                self.assertEqual(messages["root/history_total"],"None")
                self.assertEqual(messages["root/confirmed_count"],"2")
                self.assertNotIn("PRIVATE",str(messages))
                self.assertEqual(messages["root/availability"],"online")
            p.write_text(json.dumps(report(181)))
            with patch.object(history,"observe") as collect, patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,p,NOW,claim_history=history),"stale")
                collect.assert_not_called()
                self.assertNotIn("root/history_total",{call.args[1] for call in send.call_args_list})

    def test_worker_revision(self):
        from prepare import OVERLAY_REVISION
        self.assertEqual(worker_status(report())[0],"legacy_report")
        self.assertEqual(worker_status(dict(report(), reportSource="background", workerRevision=10))[0],"outdated")
        self.assertEqual(worker_status(dict(report(), reportSource="background", workerRevision=OVERLAY_REVISION))[0],"current")
        self.assertEqual(worker_status(dict(report(), reportSource="manual", workerRevision=None))[0],"unknown")
        self.assertEqual(worker_status(dict(report(), reportSource="manual", workerRevision=10))[1]["background_revision"],10)

        upgrade = {"version":f"4.4.1.{OVERLAY_REVISION}", "result":"refresh_requested","checkedAt":"2026-12-30T08:00:00.000Z"}
        report_with_upgrade = dict(report(),workerRevision=OVERLAY_REVISION,reportSource="background",upgradeCheck=upgrade)
        status, attrs = worker_status(report_with_upgrade,"4.4.1")
        self.assertEqual(status,"current")
        self.assertEqual(attrs["upgrade_result"],"refresh_requested")
        self.assertEqual(attrs["upgrade_checked_at"],upgrade["checkedAt"])
        self.assertIsNone(worker_status(report_with_upgrade,"4.4.0")[1]["upgrade_result"])
        self.assertIsNone(worker_status(dict(report_with_upgrade,upgradeCheck=dict(upgrade,version="4.4.1.14")),"4.4.1")[1]["upgrade_result"])
        self.assertIsNone(worker_status(report(),"4.4.1")[1]["upgrade_result"])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"status.json"
            path.write_text(json.dumps(report_with_upgrade))
            monitor = Mock()
            monitor.values.return_value = {"extension_version":"4.4.1"}
            with patch("mqtt_reporter.installed_extension_version", return_value="4.4.1"), patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW),"healthy")
                messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/worker_status_attributes"]["upgrade_result"],"refresh_requested")
                self.assertEqual(messages["root/worker_status"],"current")
                self.assertEqual(messages["root/confirmed_count"],"2")
                self.assertEqual(messages["root/availability"],"online")

    def test_run_activity_read_only(self):
        from prepare import OVERLAY_REVISION
        activity = {"state":"running","activeStores":["epic","steam"],"observedStores":["fab"],"batch":{"store":"epic","current":2,"total":3}}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"status.json"
            monitor = Mock()
            monitor.values.return_value = {"extension_version":"4.4.1"}
            for payload, expected in [
                (dict(report(),reportSource="background",workerRevision=OVERLAY_REVISION,runActivity=activity),"running"),
                (dict(report(),reportSource="manual",workerRevision=OVERLAY_REVISION,runActivity=activity),"unknown"),
                (dict(report(),reportSource="background",workerRevision=15,runActivity=activity),"unknown"),
                (report(),"unknown")]:
                path.write_text(json.dumps(payload))
                with patch("mqtt_reporter.publish") as send:
                    self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW),"healthy")
                    messages = {call.args[1]:call.args[2] for call in send.call_args_list}
                    self.assertEqual(messages["root/run_activity"],expected)
                    self.assertEqual(messages["root/run_activity_attributes"]["active_stores"],["epic","steam"] if expected=="running" else [])
                    self.assertEqual(messages["root/run_activity_attributes"]["batch_current"],2 if expected=="running" else None)
                    self.assertEqual(messages["root/confirmed_count"],"2")
                    self.assertEqual(messages["root/availability"],"online")

    def test_run_events_published(self):
        from prepare import OVERLAY_REVISION
        start="2026-12-30T08:00:00.000Z"
        end="2026-12-30T08:01:00.000Z"
        finish={"startedAt":start,"endedAt":end,"status":"finished","observedClaims":1,"stores":[{"store":"epic","result":"ok"}],"claims":[{"store":"fab","title":"Asset"}]}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"status.json"
            monitor=Mock()
            monitor.values.return_value={"extension_version":"4.4.1"}
            for events, expected in [(None,"unknown"),({"lastStart":None,"lastFinish":None},"not_recorded"),({"lastStart":start,"lastFinish":finish},start)]:
                payload=dict(report(),reportSource="background",workerRevision=OVERLAY_REVISION)
                if events is not None: payload["runEvents"]=events
                path.write_text(json.dumps(payload))
                with patch("mqtt_reporter.publish") as send:
                    self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW),"healthy")
                    messages={call.args[1]:call.args[2] for call in send.call_args_list}
                    self.assertEqual(messages["root/scheduled_run_started"],expected)
                    self.assertEqual(messages["root/scheduled_run_finished"],end if expected==start else expected)
                    self.assertEqual(messages["root/scheduled_run_finished_attributes"]["observed_claims"],1 if expected==start else None)
                    self.assertEqual(messages["root/confirmed_count"],"2")
                    topics=[call.args[1] for call in send.call_args_list]
                    self.assertLess(topics.index("root/scheduled_run_finished_attributes"),topics.index("root/scheduled_run_finished"))

    def test_run_history_storage_isolation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"status.json"
            payload=dict(report(),runEvents={"lastStart":NOW.isoformat(timespec="milliseconds").replace("+00:00","Z"),"lastFinish":None})
            path.write_text(json.dumps(payload))
            monitor=Mock()
            monitor.values.return_value={"extension_version":"4.4.1"}
            claims=ClaimHistory(Path(d)/"claims.sqlite3")
            runs=RunHistory(Path(d)/"runs.sqlite3")
            with patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW,claim_history=claims,run_history=runs),"healthy")
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/run_history_total"],"1")
                self.assertEqual(messages["root/history_day"],"0")
                self.assertEqual(messages["root/history_week"],"0")
            with patch.object(runs,"observe",side_effect=OSError("PRIVATE")),patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW,claim_history=claims,run_history=runs),"healthy")
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/run_history_status"],"storage_error")
                self.assertEqual(messages["root/history_day"],"0")
                self.assertEqual(messages["root/availability"],"online")
                self.assertEqual(messages["root/confirmed_count"],"2")
                self.assertNotIn("PRIVATE",str(messages))
            with patch.object(claims,"observe",side_effect=OSError("PRIVATE")),patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW,claim_history=claims,run_history=runs),"healthy")
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/history_status"],"storage_error")
                self.assertEqual(messages["root/run_history_total"],"1")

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
        with patch("mqtt_reporter.installed_extension_version", return_value="4.4.0"), patch("mqtt_reporter.latest_extension_version", side_effect=["4.4.1", None]) as fetch, patch("mqtt_reporter.latest_source_commit", return_value=None):
            monitor = ReleaseMonitor()
            self.assertEqual(monitor.values(0)["extension_update"], "available")
            self.assertEqual(monitor.values(60)["upstream_version"], "4.4.1")
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual(monitor.values(21600)["extension_update"], "unknown")
            self.assertEqual(monitor.values(21601)["extension_update"], "unknown")
            self.assertEqual(fetch.call_count, 2)



class ScheduleTests(unittest.TestCase):
    def test_schedule_diagnostic(self):
        from prepare import OVERLAY_REVISION
        r = dict(report(), reportSource="background", workerRevision=OVERLAY_REVISION,
                 runActivity={"state":"idle"}, nextCheckAt=(NOW + timedelta(minutes=1)).isoformat())
        self.assertEqual(schedule_status(r,"current",NOW)[0],"waiting")
        for minutes, expected in [(0,"due"),(29,"due"),(30,"overdue")]:
            r["nextCheckAt"] = (NOW - timedelta(minutes=minutes)).isoformat()
            self.assertEqual(schedule_status(r,"current",NOW)[0],expected)
        r["lastCheckAt"] = NOW.isoformat()
        self.assertEqual(schedule_status(r,"current",NOW)[0],"awaiting_schedule")
        r["lastCheckAt"] = None
        self.assertEqual(schedule_status(r,"outdated",NOW)[0],"unknown")
        r["nextCheckAt"] = None
        self.assertEqual(schedule_status(r,"current",NOW)[0],"no_alarm_reported")
        r["runActivity"] = {"state":"running"}
        start = (NOW - timedelta(hours=1)).isoformat()
        r["runEvents"] = {"lastStart":start,"lastFinish":None}
        self.assertEqual(schedule_status(r,"current",NOW)[0],"running_long")
        r["runEvents"]["lastFinish"] = {"startedAt":start}
        self.assertEqual(schedule_status(r,"current",NOW)[0],"running")
        r["runActivity"] = {"state":"uncertain"}
        self.assertEqual(schedule_status(r,"current",NOW)[0],"unknown")
        r["stores"]["epic"]["enabled"] = False
        self.assertEqual(schedule_status(r,"current",NOW)[0],"no_enabled_stores")

    def test_new_sensor_discovery(self):
        rows = {p["default_entity_id"]:p for _,p in discovery("test")}
        for key in ("schedule_status", *(s+"_reliability" for s in STORES)):
            row = rows["sensor.free_games_beta_"+key]
            self.assertEqual(row["json_attributes_topic"],"free_games_beta/test/"+key+"_attributes")
            self.assertEqual(row["availability_topic"],"free_games_beta/test/availability")

    def test_reliability_state_and_publication(self):
        from prepare import OVERLAY_REVISION
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"report.json"
            runs = RunHistory(Path(d)/"runs.sqlite3")
            monitor = Mock()
            monitor.values.return_value = {}
            for minutes in (5,2):
                r = dict(report(),reportSource="background",workerRevision=OVERLAY_REVISION,
                         runActivity={"state":"idle","activeStores":[],"observedStores":[],"batch":None})
                start = (NOW-timedelta(minutes=minutes)).isoformat(timespec="milliseconds").replace("+00:00","Z")
                finish = (NOW-timedelta(minutes=minutes-1)).isoformat(timespec="milliseconds").replace("+00:00","Z")
                # Native report uses ISO-Z timestamps for run events.
                r["runEvents"] = {"lastStart":start,"lastFinish":{"startedAt":start,"endedAt":finish,
                    "status":"finished","observedClaims":0,"stores":[{"store":"epic","result":"network"}],"claims":[]}}
                path.write_text(json.dumps(r))
                with patch("mqtt_reporter.publish") as send:
                    self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW,run_history=runs),"healthy")
                    messages={call.args[1]:call.args[2] for call in send.call_args_list}
                    self.assertEqual(messages["root/epic_reliability"],"ready" if minutes==5 else "attention")
                    self.assertEqual(messages["root/steam_reliability"],"disabled")
                    self.assertEqual(messages["root/availability"],"online")
            with patch.object(runs,"observe",side_effect=OSError("PRIVATE")),patch("mqtt_reporter.publish") as send:
                publish_cycle(Mock(),"root",monitor,path,NOW,run_history=runs)
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/epic_reliability"],"unknown")
                self.assertEqual(messages["root/availability"],"online")

class HealthSummaryTests(unittest.TestCase):
    def test_ready_unknown_and_errors(self):
        r=report()
        state, attrs=health_summary(r,"healthy","current","waiting","ready","ready")
        self.assertEqual(state,"healthy")
        self.assertEqual(attrs["stores"]["claim_unknown"],["epic"])
        self.assertEqual(attrs["stores"]["disabled"],list(STORES[1:]))
        r["stores"]["epic"]["login"]="signed_out"
        self.assertEqual(health_summary(r,"healthy","current","waiting","ready","ready")[1]["reasons"],["login_required"])
        r["stores"]["epic"]["login"]="signed_in"
        self.assertEqual(health_summary(r,"healthy","current","unknown","ready","ready")[0],"incomplete")
        self.assertEqual(health_summary(r,"healthy","current","waiting","storage_error","ready")[0],"attention")
        self.assertEqual(health_summary(r,"healthy","current","no_alarm_reported","ready","ready")[0],"attention")
        r["stores"]["epic"]["enabled"]=False
        self.assertEqual(health_summary(r,"healthy","current","no_enabled_stores","ready","ready")[0],"no_enabled_stores")
        state, attrs=health_summary(None,"stale")
        self.assertEqual(state,"feed_unavailable")
        self.assertIsNone(attrs["stores"])
        self.assertEqual(attrs["reasons"],["feed_stale"])

    def test_discovery_offline_no_stale_content(self):
        rows={p["default_entity_id"]:p for _,p in discovery("test")}
        summary=rows["sensor.free_games_beta_health_summary"]
        self.assertNotIn("availability_topic",summary)
        self.assertEqual(summary["expire_after"],90)
        self.assertEqual(summary["json_attributes_topic"],"free_games_beta/test/health_summary_attributes")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"report.json"
            stale=report(181)
            stale["libraryHistory"]=[{"title":"PRIVATE","store":"epic","recordedAt":stale["reportedAt"]}]
            path.write_text(json.dumps(stale))
            monitor=Mock()
            monitor.values.return_value={}
            with patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW),"stale")
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/health_summary"],"feed_unavailable")
                self.assertIsNone(messages["root/health_summary_attributes"]["stores"])
                self.assertNotIn("PRIVATE",str(messages))
                self.assertEqual(messages["root/availability"],"offline")

    def test_live_summary_and_storage_failure(self):
        from prepare import OVERLAY_REVISION
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"report.json"
            data=dict(report(), reportSource="background", workerRevision=OVERLAY_REVISION,
                      runActivity={"state":"idle","activeStores":[],"observedStores":[],"batch":None},
                      runEvents={"lastStart":None,"lastFinish":None}, confirmedClaims=[],
                      nextCheckAt=(NOW+timedelta(hours=1)).isoformat())
            path.write_text(json.dumps(data))
            monitor=Mock()
            monitor.values.return_value={}
            claims=ClaimHistory(Path(d)/"claims.sqlite3")
            runs=RunHistory(Path(d)/"runs.sqlite3")
            with patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(),"root",monitor,path,NOW,claim_history=claims,run_history=runs),"healthy")
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/health_summary"],"healthy")
                self.assertEqual(messages["root/health_summary_attributes"]["claim_history"],"ready")
            with patch.object(claims,"observe",side_effect=OSError("PRIVATE")),patch("mqtt_reporter.publish") as send:
                publish_cycle(Mock(),"root",monitor,path,NOW,claim_history=claims,run_history=runs)
                messages={call.args[1]:call.args[2] for call in send.call_args_list}
                self.assertEqual(messages["root/health_summary"],"attention")
                self.assertIn("claim_history_storage_error",messages["root/health_summary_attributes"]["reasons"])
                self.assertEqual(messages["root/availability"],"online")
                self.assertNotIn("PRIVATE",str(messages))



class SourceAndRecoveryTests(unittest.TestCase):
    def test_commit_api_validation(self):
        for payload, expected in [([{"sha":"a"*40}], "a"*40), ([{"sha":"bad"}], None),
                                  ([], None), ({}, None), ([{"sha":"a"*40},{}], None)]:
            with patch("mqtt_reporter.urlopen") as fetch:
                fetch.return_value.__enter__.return_value.read.return_value = json.dumps(payload).encode()
                self.assertEqual(latest_source_commit(), expected)
        with patch("mqtt_reporter.urlopen", side_effect=OSError("offline")):
            self.assertIsNone(latest_source_commit())

    def test_source_and_release_independent(self):
        from upstream_lock import load_lock
        pin = load_lock()["commit"]
        changed = "b"*40 if pin != "b"*40 else "c"*40
        with patch("mqtt_reporter.installed_extension_version", return_value="4.4.2"), \
             patch("mqtt_reporter.latest_extension_version", return_value="4.4.0"), \
             patch("mqtt_reporter.latest_source_commit", side_effect=[pin, changed, None, changed]) as fetch:
            monitor = ReleaseMonitor()
            self.assertEqual(monitor.values(0)["upstream_source_status"], "current")
            self.assertEqual(monitor.values(60)["upstream_source_status"], "current")
            info = monitor.values(21600)
            self.assertEqual(info["upstream_source_status"], "review_required")
            self.assertEqual(info["extension_update"], "current")
            info = monitor.values(43200)
            self.assertEqual(info["upstream_source_status"], "unknown")
            self.assertIsNone(info["upstream_source_status_attributes"]["latest_source_commit"])
            self.assertEqual(info["upstream_source_status_attributes"]["last_successful_source_commit"], changed)
            self.assertEqual(monitor.values(44100)["upstream_source_status"], "review_required")
            self.assertEqual(fetch.call_count, 4)

    def test_storage_metadata_no_profile_read(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            with patch("mqtt_reporter.shutil.disk_usage") as usage:
                usage.return_value.free = 1024*1024*1024
                self.assertEqual(local_storage(path)[0], "profile_missing")
                (path/"home/chromium").mkdir(parents=True)
                (path/"home/chromium/private").write_text("PRIVATE")
                (path/"confirmed-claim-history.sqlite3").write_text("PRIVATE")
                (path/"ha-extension-started-version").write_text("4.4.2.24")
                status, attrs = local_storage(path)
                self.assertEqual(status, "ready")
                self.assertTrue(attrs["profile_present"])
                self.assertTrue(attrs["claim_history_present"])
                self.assertFalse(attrs["run_history_present"])
                self.assertEqual(attrs["last_started_bundle"], "4.4.2.24")
                self.assertNotIn("PRIVATE", str(attrs))
                usage.return_value.free = 100*1024*1024
                self.assertEqual(local_storage(path)[0], "low_space")
                usage.side_effect = OSError("private path")
                self.assertEqual(local_storage(path)[0], "unknown")

    def test_independent_diagnostics_publish_when_feed_missing(self):
        with tempfile.TemporaryDirectory() as d:
            monitor = Mock()
            monitor.values.return_value = {"upstream_source_status":"review_required",
                "upstream_source_status_attributes":{"pinned_commit":"a"*40,"latest_source_commit":"b"*40}}
            with patch("mqtt_reporter.local_storage", return_value=("low_space", {"free_mib":100})), patch("mqtt_reporter.publish") as send:
                self.assertEqual(publish_cycle(Mock(), "root", monitor, Path(d)/"missing", NOW), "missing")
                messages = [(call.args[1],call.args[2]) for call in send.call_args_list]
                keys = [key for key,_ in messages]
                self.assertLess(keys.index("root/upstream_source_status_attributes"), keys.index("root/upstream_source_status"))
                self.assertEqual(dict(messages)["root/local_storage_status"], "low_space")
                self.assertEqual(dict(messages)["root/availability"], "offline")

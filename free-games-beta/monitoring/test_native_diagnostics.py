import io
import json
import struct
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import native_host as host

class DiagnosticTests(unittest.TestCase):
    def call(self, data, origin=host.ORIGIN, uid=1000, write_error=None):
        with patch.object(host.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(data))), \
             patch.object(host.sys, "argv", ["native_host.py", origin]), \
             patch.object(host.os, "getuid", return_value=uid), \
             patch.object(host, "write_report", side_effect=write_error):
            return host.receive()

    def test_rejections(self):
        self.assertEqual(self.call(b"", uid=0)["reason"], "unexpected_caller")
        self.assertEqual(self.call(b"", origin="other")["reason"], "unexpected_caller")
        self.assertEqual(self.call(b"")["reason"], "invalid_frame")
        self.assertEqual(self.call(struct.pack("<I",host.MAX+1))["reason"], "invalid_frame")
        self.assertEqual(self.call(struct.pack("<I",5)+b"{}")["reason"], "invalid_frame")
        for packet, reason in [(b"PRIVATE","invalid_report"),(b"{}","report_fields_mismatch")]:
            self.assertEqual(self.call(struct.pack("<I",len(packet))+packet)["reason"], reason)

    def test_accept_and_write_failure(self):
        stage = {"state":"unknown","lastOkAt":None,"lastErrorAt":None}
        report = {"schema":1,"reportedAt":"2026-12-30T08:00:00Z","lastCheckAt":None,"nextCheckAt":None,
                  "confirmedCount":0,"libraryHistory":[],"stores":{s:{"enabled":False,"login":"unknown","check":stage,"claim":stage} for s in host.STORES}}
        payload = json.dumps(report).encode()
        frame = struct.pack("<I",len(payload))+payload
        self.assertEqual(self.call(frame), {"accepted":True})
        self.assertEqual(self.call(frame, write_error=OSError("PRIVATE")), {"accepted":False,"reason":"write_failed"})
        def reason(value):
            payload = json.dumps(value).encode()
            return self.call(struct.pack("<I",len(payload))+payload)["reason"]
        self.assertEqual(reason(dict(report, schema=2)), "unsupported_schema")
        self.assertEqual(reason(dict(report, reportedAt="PRIVATE")), "invalid_timestamp")
        self.assertEqual(reason(dict(report, confirmedCount=-1)), "invalid_count")
        self.assertEqual(reason(dict(report, stores={k:v for k,v in report["stores"].items() if k!="fab"})), "legacy_store_set")
        self.assertEqual(reason(dict(report, stores={"PRIVATE":{}})), "store_set_mismatch")
        for source, revision in [("background",14),("manual",None),("manual",10)]:
            new=dict(report,reportSource=source,workerRevision=revision)
            self.assertEqual(host.validate(new),new)
        for source, revision in [("background",None),("manual",True),("manual",65536),("other",14)]:
            self.assertEqual(reason(dict(report,reportSource=source,workerRevision=revision)),"invalid_worker_revision")
        self.assertEqual(reason(dict(report,workerRevision=14)),"report_fields_mismatch")
        upgrade = {"version":"4.4.1.15","result":"refresh_requested","checkedAt":"2026-12-30T08:00:00.000Z"}
        self.assertEqual(host.validate(dict(report, upgradeCheck=upgrade))["upgradeCheck"], upgrade)
        for invalid in [None, dict(upgrade,version="4.4.1.65536"),dict(upgrade,result="PRIVATE"),
                        dict(upgrade, extra="PRIVATE"),dict(upgrade,checkedAt="2026-02-30T08:00:00.000Z"),dict(upgrade,checkedAt=None)]:
            self.assertEqual(reason(dict(report,upgradeCheck=invalid)),"invalid_upgrade_check")
        activity = {"state":"running","activeStores":["epic","steam"],"observedStores":["fab"],"batch":{"store":"epic","current":2,"total":3}}
        self.assertEqual(host.validate(dict(report,runActivity=activity))["runActivity"],activity)
        for invalid in [None,dict(activity,state="PRIVATE"),dict(activity,activeStores=["epic","epic"]),dict(activity,observedStores=["PRIVATE"]),dict(activity,state="idle"),dict(activity,batch=dict(activity["batch"],current=True)),dict(activity,batch=dict(activity["batch"],store="gog")),dict(activity,batch=dict(activity["batch"],total=100001)),dict(activity,extra="PRIVATE")]:
            self.assertEqual(reason(dict(report,runActivity=invalid)),"invalid_run_activity")
        start="2026-12-30T08:00:00.000Z"
        end="2026-12-30T08:01:00.000Z"
        finish={"startedAt":start,"endedAt":end,"status":"finished","observedClaims":1,"stores":[{"store":"epic","result":"ok"}],"claims":[{"store":"fab","title":"Asset"}]}
        events={"lastStart":start,"lastFinish":finish}
        self.assertEqual(host.validate(dict(report,runEvents=events))["runEvents"],events)
        self.assertEqual(host.validate(dict(report,runEvents={"lastStart":None,"lastFinish":None}))["runEvents"]["lastStart"],None)
        for invalid in [None,dict(events,lastStart=None),dict(events,lastStart="PRIVATE"),dict(events,lastFinish=dict(finish,endedAt="2026-12-30T07:59:00.000Z")),dict(events,lastFinish=dict(finish,observedClaims=True)),dict(events,lastFinish=dict(finish,stores=[{"store":"epic","result":"PRIVATE"}])),dict(events,lastFinish=dict(finish,claims=[{"store":"fab","title":"x"*201}]))]:
            self.assertEqual(reason(dict(report,runEvents=invalid)),"invalid_run_events")
        row = {"sequence":1,"store":"fab","title":"Asset","recordedAt":report["reportedAt"]}
        self.assertEqual(host.validate(dict(report, confirmedClaims=[row]))["confirmedClaims"], [row])
        self.assertEqual(host.validate(dict(report, confirmedClaims=[dict(row,title=None)]))["confirmedClaims"][0]["title"], None)
        for invalid in [dict(row,seq=2),dict(row,sequence=True),dict(row,store="other"),dict(row,title="x"*201)]:
            self.assertEqual(reason(dict(report,confirmedClaims=[invalid])), "invalid_confirmed_claims")
        self.assertEqual(reason(dict(report,confirmedClaims=[row]*51)), "invalid_confirmed_claims")

if __name__ == "__main__":
    unittest.main()


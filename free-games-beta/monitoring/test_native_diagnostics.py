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
        for packet in [b"PRIVATE", b"{}"]:
            self.assertEqual(self.call(struct.pack("<I",len(packet))+packet)["reason"], "invalid_report")

    def test_accept_and_write_failure(self):
        stage = {"state":"unknown","lastOkAt":None,"lastErrorAt":None}
        report = {"schema":1,"reportedAt":"2026-12-30T08:00:00Z","lastCheckAt":None,"nextCheckAt":None,
                  "confirmedCount":0,"libraryHistory":[],"stores":{s:{"enabled":False,"login":"unknown","check":stage,"claim":stage} for s in host.STORES}}
        payload = json.dumps(report).encode()
        frame = struct.pack("<I",len(payload))+payload
        self.assertEqual(self.call(frame), {"accepted":True})
        self.assertEqual(self.call(frame, write_error=OSError("PRIVATE")), {"accepted":False,"reason":"write_failed"})

if __name__ == "__main__":
    unittest.main()

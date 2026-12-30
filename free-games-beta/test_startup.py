"""Regression tests for the desktop maintenance changes; no store access."""
import os
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).parent / "monitoring"))
import start
from fix_chromium_shm import fix, PROBE, CONDITION

class StartupTests(unittest.TestCase):
    def test_shared_memory_probe(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "probe.sh"
            p.write_text(PROBE + "\n" + CONDITION + "; then echo fallback; else echo normal; fi\n")
            self.assertTrue(fix(p))
            self.assertFalse(fix(p))
            for value, expected in [("4091576320", "normal"), ("64000000", "fallback"), ("", "fallback")]:
                df = Path(tmp) / "df"
                df.write_text("#!/bin/sh\nprintf '%s\\n' Avail " + repr(value) + "\n")
                df.chmod(0o755)
                output = subprocess.run(["sh", str(p)], env={**os.environ, "PATH": tmp + ":" + os.environ["PATH"]},
                                        check=True, capture_output=True, text=True)
                self.assertEqual(output.stdout.strip(), expected)
                self.assertEqual(output.stderr, "")

    def test_direct_vnc_ipv4_and_auth_preserved(self):
        args = start.direct_vnc_args({"direct_vnc": True, "vnc_password": "AbCd1234"})
        for flag in ("-no6", "-noipv6", "-rfbportv6", "-httpportv6", "-noremote", "-passwdfile"):
            self.assertIn(flag, args)
        self.assertEqual(args[args.index("-rfbportv6")+1], "0")
        self.assertEqual(args[args.index("-httpportv6")+1], "0")
        self.assertNotIn("-nopw", args)
        self.assertNotIn("AbCd1234", args)
        self.assertIsNone(start.direct_vnc_args({"direct_vnc": False}))

    def test_upgrade_check_once_per_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp)/"manifest.json"
            marker = Path(tmp)/"marker"
            manifest.write_text(json.dumps({"version":"4.4.1.14"}))
            url = start.upgrade_check_url({"refresh_extension_on_update":True},manifest,marker)
            self.assertEqual(url,f"chrome-extension://{start.ID}/ha-upgrade-check.html")
            self.assertIsNone(start.upgrade_check_url({"refresh_extension_on_update":True},manifest,marker))
            manifest.write_text(json.dumps({"version":"4.4.1.15"}))
            self.assertIsNone(start.upgrade_check_url({"refresh_extension_on_update":False},manifest,marker))
            self.assertIsNone(start.upgrade_check_url({"refresh_extension_on_update":True},manifest,marker))
            manifest.write_text("{}")
            self.assertIsNone(start.upgrade_check_url({"refresh_extension_on_update":True},manifest,marker))

    def test_shutdown_browser_before_bus(self):
        bus = Mock(pid=12)
        browser = Mock(pid=13)
        bus.poll.return_value = browser.poll.return_value = None
        events = []
        browser.terminate.side_effect = lambda: events.append("browser terminate")
        browser.wait.side_effect = lambda **kw: events.append("browser wait")
        with patch.object(start, "children", [("browser session bus", bus), (start.CHROMIUM, browser)]), \
             patch.object(start.os, "killpg", side_effect=lambda pid, sig: events.append(f"group {pid}")):
            start.cleanup()
        self.assertEqual(events, ["browser terminate", "browser wait", "group 12"])

    @unittest.skipUnless(shutil.which("dbus-daemon") and shutil.which("dbus-send"), "D-Bus tools unavailable")
    def test_real_session_bus(self):
        with tempfile.TemporaryDirectory() as tmp:
            sock = Path(tmp) / "bus"
            address = "unix:path=" + str(sock)
            with patch.object(start, "SESSION_SOCKET", sock), patch.object(start, "SESSION_ADDRESS", address), \
                 patch.object(start, "RUNTIME", Path(tmp)), patch.object(start, "children", []), patch.object(start, "unprivileged", side_effect=lambda args: args):
                try:
                    start.start_session_bus()
                    self.assertIsNone(start.children[0][1].poll())
                finally:
                    start.cleanup()

if __name__ == "__main__":
    unittest.main()

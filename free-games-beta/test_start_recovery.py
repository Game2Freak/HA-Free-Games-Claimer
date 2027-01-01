# SPDX-License-Identifier: GPL-3.0-only
"""Container-native, mocked process tests; no real browser or account access."""
import importlib.util
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from datetime import datetime, timezone, timedelta

spec = importlib.util.spec_from_file_location("desktop_start", "/usr/local/bin/start-desktop.py")
desktop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desktop)


class RecoveryTests(unittest.TestCase):
    def test_restart_budget_is_bounded(self):
        b = desktop.ReporterRestartBudget()
        now = 0
        for delay in (30, 60, 120):
            self.assertTrue(b.schedule(now))
            self.assertTrue(b.schedule(now+1))
            self.assertFalse(b.take(now+delay-1))
            self.assertTrue(b.take(now+delay))
            self.assertFalse(b.take(now+delay))
            now += delay
        self.assertEqual(b.attempts, 3)
        self.assertFalse(b.schedule(now))

    def test_only_reporter_restarts(self):
        dead = Mock()
        dead.poll.return_value = 1
        browser = Mock()
        browser.poll.return_value = None
        processes = [(desktop.CHROMIUM,browser),(desktop.MQTT_REPORTER,dead)]
        b = desktop.ReporterRestartBudget()
        with patch.object(desktop,"children",processes), patch.object(desktop,"launch_reporter") as launch, patch.object(desktop,"log"):
            desktop.maintain_reporter(b,0)
            self.assertEqual(processes, [(desktop.CHROMIUM,browser)])
            launch.assert_not_called()
            desktop.maintain_reporter(b,29)
            launch.assert_not_called()
            desktop.maintain_reporter(b,30)
            launch.assert_called_once()
            browser.terminate.assert_not_called()

    def test_spawn_failure_retries_with_backoff(self):
        b = desktop.ReporterRestartBudget()
        b.schedule(0)
        with patch.object(desktop,"children",[]), patch.object(desktop,"launch_reporter",side_effect=OSError), patch.object(desktop,"log"):
            desktop.maintain_reporter(b,30)
            self.assertEqual(b.deadline,90)
            desktop.maintain_reporter(b,90)
            self.assertEqual(b.deadline,210)
            desktop.maintain_reporter(b,210)
            self.assertIsNone(b.deadline)
            self.assertEqual(b.attempts,3)

    def test_previous_start_snapshot_rejected_even_if_recent(self):
        start = datetime.now(timezone.utc)
        self.assertFalse(desktop.snapshot_from_start(start-timedelta(seconds=1),start))
        self.assertTrue(desktop.snapshot_from_start(start,start))
        self.assertTrue(desktop.snapshot_from_start(start+timedelta(milliseconds=5),start))
        self.assertFalse(desktop.snapshot_from_start(start,None))

    def test_background_readiness_is_not_assumed_from_manual_or_stale(self):
        current = {"reportSource":"background","workerRevision":desktop.OVERLAY_REVISION}
        self.assertIn("worker current",desktop.snapshot_readiness(current,0))
        self.assertIn("stale",desktop.snapshot_readiness(current,181))
        self.assertIn("waiting",desktop.snapshot_readiness(dict(current,reportSource="manual"),0))
        self.assertIn("differs",desktop.snapshot_readiness(dict(current,workerRevision=1),0))
        self.assertIn("unavailable",desktop.snapshot_readiness(dict(current,workerRevision=None),0))

    def test_vnc_logging_and_auth_preserved(self):
        opts={"direct_vnc":True,"vnc_password":"abc12345"}
        args=desktop.direct_vnc_args(opts)
        self.assertIn("-quiet",args)
        self.assertIn("-passwdfile",args)
        self.assertNotIn(opts["vnc_password"],args)
        self.assertNotIn("-quiet",desktop.direct_vnc_args(dict(opts,verbose_vnc_logs=True)))
        self.assertIsNone(desktop.direct_vnc_args(dict(opts,direct_vnc=False)))
        self.assertEqual(desktop.vnc_log_args({}),["-quiet"])
        self.assertEqual(desktop.vnc_log_args({"verbose_vnc_logs":True}),[])

    def test_font_environment_and_files(self):
        env=desktop.browser_env()
        self.assertEqual(env["FONTCONFIG_FILE"],"/etc/fonts/fonts.conf")
        self.assertTrue(Path(env["FONTCONFIG_FILE"]).is_file())
        self.assertTrue(Path("/var/lib/openbox/debian-menu.xml").is_file())
        self.assertNotIn("SUPERVISOR_TOKEN",env)

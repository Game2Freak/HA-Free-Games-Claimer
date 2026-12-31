# SPDX-License-Identifier: GPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path
from upstream_lock import load_lock,validate_source,validate_release
from prepare import PUBLIC_KEY,OVERLAY_REVISION
from verify_bundle import verify_bundle


class UpstreamLockTests(unittest.TestCase):
    def test_lock_and_release(self):
        lock=load_lock()
        self.assertEqual(lock["overlay_revision"],OVERLAY_REVISION)
        validate_release(f"0.2.0-beta.{OVERLAY_REVISION}",lock)
        for version in ("latest","0.2.0",f"0.2.0-beta.{OVERLAY_REVISION-1}"):
            with self.assertRaises(ValueError):
                validate_release(version,lock)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"lock.json"
            for changes in ({"commit":"main"},{"version":"04.4.2"},{"version":"4.4.65536"},
                            {"overlay_revision":True},{"overlay_revision":0},{"extra":"x"}):
                p.write_text(json.dumps(dict(lock,**changes)))
                with self.assertRaises(ValueError):
                    load_lock(p)

    def test_source_match(self):
        lock=load_lock()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"wxt-dev-wxt"
            p.mkdir()
            (p/"package.json").write_text(json.dumps({"version":lock["version"]}))
            validate_source(d,lock)
            (p/"package.json").write_text('{"version":"0.0.1"}')
            with self.assertRaises(ValueError):
                validate_source(d,lock)

    def test_bundle_contract(self):
        lock=load_lock()
        worker=f"background-ha-{OVERLAY_REVISION}.js"
        version=f'{lock["version"]}.{OVERLAY_REVISION}'
        manifest={"manifest_version":3,"key":PUBLIC_KEY,"version":version,
                  "version_name":lock["version"],"optional_permissions":["notifications","nativeMessaging"],
                  "background":{"service_worker":worker}}
        with tempfile.TemporaryDirectory() as d:
            e,s=Path(d)/"ext",Path(d)/"source"
            e.mkdir();s.mkdir()
            for p in (e/worker,e/"ha-upgrade-check.html",e/"ha-upgrade-check.js",
                      s/"upstream-modified-source.tar.gz",s/"LICENSE"):
                p.write_text("test")
            (s/"upstream-revision.txt").write_text(lock["commit"]+"\n")
            p=e/"manifest.json"
            p.write_text(json.dumps(manifest))
            self.assertEqual(verify_bundle(e,s,lock,f"0.2.0-beta.{OVERLAY_REVISION}"),version)
            for changes in ({"key":"wrong"},{"version_name":"4.0.0"},
                            {"version":"4.4.2.1"},{"optional_permissions":[]},
                            {"permissions":["nativeMessaging"]},{"background":{"service_worker":"background.js"}}):
                p.write_text(json.dumps(dict(manifest,**changes)))
                with self.assertRaises(ValueError):
                    verify_bundle(e,s,lock)
            p.write_text(json.dumps(manifest))
            (s/"upstream-revision.txt").write_text("0"*40)
            with self.assertRaises(ValueError):
                verify_bundle(e,s,lock)
            (s/"upstream-revision.txt").write_text(lock["commit"])
            (e/worker).unlink()
            with self.assertRaises(ValueError):
                verify_bundle(e,s,lock)

import unittest
import tempfile
import json
from pathlib import Path
from prepare import PUBLIC_KEY, OVERLAY_REVISION, with_native_permission
from version_manifest import version_manifest, package

class PackagingTests(unittest.TestCase):
    def test_upgrade_identity_preserved(self):
        old = {"manifest_version":3,"version":"4.4.1","key":PUBLIC_KEY,
               "background":{"service_worker":"background.js"},
               "optional_permissions":["notifications","nativeMessaging"]}
        new = version_manifest(old)
        self.assertGreater(tuple(map(int,new["version"].split("."))), (4,4,1,0))
        self.assertEqual(new["version"], f"4.4.1.{OVERLAY_REVISION}")
        self.assertEqual(new["version_name"], "4.4.1")
        self.assertEqual({k:v for k,v in new.items() if k not in ("version","version_name","background")},
                         {k:v for k,v in old.items() if k not in ("version","background")})
        self.assertEqual(old["version"], "4.4.1")
        self.assertEqual(old["background"]["service_worker"], "background.js")
        self.assertEqual(new["background"]["service_worker"],f"background-ha-{OVERLAY_REVISION}.js")

    def test_packaged_worker_and_local_page(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"manifest.json"
            path.write_text(json.dumps({"manifest_version":3,"version":"4.4.1","key":PUBLIC_KEY,
                                        "background":{"service_worker":"background.js","type":"module"}}))
            (path.parent/"background.js").write_text("worker content")
            m=package(path)
            self.assertEqual((path.parent/m["background"]["service_worker"]).read_text(),"worker content")
            self.assertEqual(m["background"]["type"],"module")
            self.assertTrue((path.parent/"ha-upgrade-check.html").is_file())
            self.assertTrue((path.parent/"ha-upgrade-check.js").is_file())
            self.assertFalse((path.parent/"background.js").exists())
    def test_bad_manifest_rejected(self):
        old = {"manifest_version":3,"version":"4.4.1","key":PUBLIC_KEY}
        for change in [{"key":"wrong"},{"version":"4.4.1.10"},{"version":"4.4.65536"},{"version_name":"other"},{"manifest_version":2}]:
            with self.assertRaises(ValueError):
                version_manifest(dict(old,**change))

    def test_upstream_442_upgrade_and_permission_contract(self):
        old = {"manifest_version":3,"version":"4.4.2","key":PUBLIC_KEY,
               "background":{"service_worker":"background.js"},
               "optional_permissions":["notifications","nativeMessaging"]}
        new = version_manifest(old)
        self.assertEqual(new["version"], f"4.4.2.{OVERLAY_REVISION}")
        self.assertGreater(tuple(map(int,new["version"].split("."))), (4,4,1,20))
        self.assertEqual(new["key"],PUBLIC_KEY)
        self.assertEqual(new["optional_permissions"],old["optional_permissions"])
        plain="optional_permissions: ['notifications'],"
        conditional="...(browser !== 'safari' && { optional_permissions: ['notifications'] }),"
        self.assertEqual(with_native_permission(plain),"optional_permissions: ['notifications', 'nativeMessaging'],")
        self.assertEqual(with_native_permission(conditional)," ...(browser !== 'safari' && { optional_permissions: ['notifications', 'nativeMessaging'] }),".strip())
        for invalid in ("",plain+plain,plain+conditional,"optional_permissions: ['tabs'],"):
            with self.assertRaises(ValueError):
                with_native_permission(invalid)

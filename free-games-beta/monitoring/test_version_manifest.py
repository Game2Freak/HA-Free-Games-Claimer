import unittest
from prepare import PUBLIC_KEY, OVERLAY_REVISION
from version_manifest import version_manifest

class PackagingTests(unittest.TestCase):
    def test_upgrade_identity_preserved(self):
        old = {"manifest_version":3,"version":"4.4.1","key":PUBLIC_KEY,
               "background":{"service_worker":"background.js"},
               "optional_permissions":["notifications","nativeMessaging"]}
        new = version_manifest(old)
        self.assertGreater(tuple(map(int,new["version"].split("."))), (4,4,1,0))
        self.assertEqual(new["version"], f"4.4.1.{OVERLAY_REVISION}")
        self.assertEqual(new["version_name"], "4.4.1")
        self.assertEqual({k:v for k,v in new.items() if k not in ("version","version_name")},
                         {k:v for k,v in old.items() if k != "version"})
        self.assertEqual(old["version"], "4.4.1")
    def test_bad_manifest_rejected(self):
        old = {"manifest_version":3,"version":"4.4.1","key":PUBLIC_KEY}
        for change in [{"key":"wrong"},{"version":"4.4.1.10"},{"version":"4.4.65536"},{"version_name":"other"},{"manifest_version":2}]:
            with self.assertRaises(ValueError):
                version_manifest(dict(old,**change))

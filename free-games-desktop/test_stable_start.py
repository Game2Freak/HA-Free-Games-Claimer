import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

spec=importlib.util.spec_from_file_location("stable_start","/usr/local/bin/start-desktop.py")
desktop=importlib.util.module_from_spec(spec)
spec.loader.exec_module(desktop)

class DesktopTests(unittest.TestCase):
    def test_profile_and_official_store_retained(self):
        self.assertEqual(str(desktop.PROFILE),"/data/home/chromium")
        self.assertIn("mndghaafpgiinfecbbbcppppiblmjepk",desktop.STORE)
        self.assertNotIn("--load-extension",Path(spec.origin).read_text())

    def test_fonts_and_token_isolation(self):
        with patch.dict(desktop.os.environ,{"SUPERVISOR_TOKEN":"private","HASSIO_TOKEN":"private"}):
            env=desktop.browser_env()
            self.assertNotIn("SUPERVISOR_TOKEN",env)
            self.assertNotIn("HASSIO_TOKEN",env)
            self.assertTrue(Path(env["FONTCONFIG_FILE"]).is_file())
            self.assertTrue(Path("/var/lib/openbox/debian-menu.xml").is_file())

    def test_vnc_auth_and_verbosity(self):
        opts={"direct_vnc":True,"vnc_password":"abc12345"}
        args=desktop.direct_vnc_args(opts)
        self.assertIn("-quiet",args)
        self.assertIn("-passwdfile",args)
        self.assertIn("-noipv6",args)
        self.assertNotIn(opts["vnc_password"],args)
        self.assertNotIn("-quiet",desktop.direct_vnc_args(dict(opts,verbose_vnc_logs=True)))
        self.assertIsNone(desktop.direct_vnc_args(dict(opts,direct_vnc=False)))

if __name__ == "__main__":
    unittest.main()

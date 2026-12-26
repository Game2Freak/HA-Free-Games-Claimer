import ast
import importlib.util
import json
import tempfile
import pathlib
import unittest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDON = ROOT / "free-games-desktop"

class RepositoryTests(unittest.TestCase):
    def test_yaml(self):
        for path in (ROOT / "repository.yaml", ADDON / "config.yaml",
                     ADDON / "build.yaml", ROOT / ".github/workflows/build.yaml"):
            self.assertIsInstance(yaml.safe_load(path.read_text()), dict)

    def test_config(self):
        cfg = yaml.safe_load((ADDON / "config.yaml").read_text())
        build = yaml.safe_load((ADDON / "build.yaml").read_text())
        self.assertEqual(set(cfg["arch"]), {"amd64", "aarch64"})
        self.assertEqual(set(cfg["arch"]), set(build["build_from"]))
        self.assertTrue(cfg["ingress"])
        self.assertTrue(cfg["panel_admin"])
        self.assertEqual(cfg["ingress_port"], 8099)
        self.assertEqual(cfg["ports"], {"5901/tcp": None})
        self.assertFalse(cfg["options"]["direct_vnc"])
        self.assertEqual(cfg["options"]["vnc_password"], "")
        for key in ("host_network", "privileged", "full_access", "docker_api"):
            self.assertFalse(cfg.get(key))

    def test_source(self):
        source = (ADDON / "start.py").read_text()
        ast.parse(source)
        self.assertIn('HOME = Path("/data/home")', source)
        self.assertIn("127.0.0.1:6080", source)
        self.assertIn("127.0.0.1:5900", source)
        self.assertNotIn("--no-sandbox", source)
        nginx = (ADDON / "nginx.conf").read_text()
        self.assertIn("allow 172.30.32.2;", nginx)
        self.assertIn("deny all;", nginx)
        self.assertIn("proxy_http_version 1.1;", nginx)

    def test_direct_vnc_options(self):
        spec = importlib.util.spec_from_file_location("desktop", ADDON / "start.py")
        desktop = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(desktop)
        self.assertIsNone(desktop.direct_vnc_args({"direct_vnc": False}))
        for password in ("", "short", "__EMPTY__", "abcdefgh9", "abc\\ndefg", "é1234567"):
            self.assertIsNone(desktop.direct_vnc_args(
                {"direct_vnc": True, "vnc_password": password}))
        args = desktop.direct_vnc_args({"direct_vnc": True, "vnc_password": "Ab3dE6gH"})
        self.assertIn("-passwdfile", args)
        self.assertIn("5901", args)
        self.assertNotIn("-nopw", args)
        self.assertNotIn("Ab3dE6gH", " ".join(args))
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "options.json"
            self.assertEqual(desktop.read_options(path)["desktop_width"], 1280)
            path.write_text(json.dumps({"desktop_width": 1024, "desktop_height": 768}))
            self.assertEqual(desktop.read_options(path)["desktop_height"], 768)
            path.write_text(json.dumps({"desktop_width": 99}))
            with self.assertRaises(ValueError):
                desktop.read_options(path)

    def test_license(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (ADDON / "LICENSE").read_bytes())
        self.assertIn("GNU GENERAL PUBLIC LICENSE", (ROOT / "LICENSE").read_text())

if __name__ == "__main__":
    unittest.main()

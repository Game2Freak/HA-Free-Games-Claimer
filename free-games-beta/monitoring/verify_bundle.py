#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Verify the pinned source provenance and generated Chromium bundle, without launching it."""
import argparse
import json
from pathlib import Path
from prepare import PUBLIC_KEY
from upstream_lock import load_lock, validate_release


def verify_bundle(extension, source, lock, release=None):
    extension, source = Path(extension), Path(source)
    if release is not None:
        validate_release(release,lock)
    manifest = json.loads((extension/"manifest.json").read_text())
    expected_version = f'{lock["version"]}.{lock["overlay_revision"]}'
    worker = f'background-ha-{lock["overlay_revision"]}.js'
    if (manifest.get("manifest_version") != 3 or manifest.get("key") != PUBLIC_KEY
            or manifest.get("version") != expected_version or manifest.get("version_name") != lock["version"]
            or (manifest.get("background") or {}).get("service_worker") != worker
            or "nativeMessaging" not in manifest.get("optional_permissions",[])
            or "nativeMessaging" in manifest.get("permissions",[])):
        raise ValueError("Bundled extension contract does not match reviewed lock")
    for path in (extension/worker,extension/"ha-upgrade-check.html",extension/"ha-upgrade-check.js",
                 source/"upstream-modified-source.tar.gz",source/"LICENSE"):
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError("Required bundle artifact missing")
    if (source/"upstream-revision.txt").read_text().strip() != lock["commit"]:
        raise ValueError("Packaged source commit does not match reviewed lock")
    return expected_version


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--release")
    args=p.parse_args()
    print("Verified Chromium bundle:", verify_bundle("/opt/free-games-monitor/extension",
          "/usr/share/doc/free-games-monitor",load_lock(),args.release))

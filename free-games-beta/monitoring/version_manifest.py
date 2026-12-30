#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Version the generated Chromium manifest without changing its extension identity."""
import json
import re
import sys
import shutil
from pathlib import Path
from prepare import PUBLIC_KEY, OVERLAY_REVISION

def version_manifest(manifest):
    version = manifest.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}", version):
        raise ValueError("Review upstream manifest version")
    parts = [int(x) for x in version.split(".")]
    if max(parts) > 65535 or not any(parts) or not 1 <= OVERLAY_REVISION <= 65535:
        raise ValueError("Invalid Chromium version components")
    if manifest.get("key") != PUBLIC_KEY or manifest.get("manifest_version") != 3:
        raise ValueError("Extension identity or manifest type changed")
    if manifest.get("version_name") not in (None, version):
        raise ValueError("Review upstream version_name")
    background = manifest.get("background")
    if not isinstance(background, dict) or background.get("service_worker") != "background.js":
        raise ValueError("Review upstream service worker entry")
    return dict(manifest, version=f"{version}.{OVERLAY_REVISION}", version_name=version,
                background=dict(background, service_worker=f"background-ha-{OVERLAY_REVISION}.js"))

def package(path):
    manifest = version_manifest(json.loads(path.read_text()))
    worker = path.parent / "background.js"
    target = path.parent / manifest["background"]["service_worker"]
    if not worker.is_file() or target.exists():
        raise ValueError("Missing or conflicting bundled background worker")
    # A new script URL for each overlay revision prevents reuse of a previous
    # registration by URL. Keep the extension key, ID and script directory.
    worker.rename(target)
    for filename in ("ha-upgrade-check.html", "ha-upgrade-check.js"):
        shutil.copyfile(Path(__file__).resolve().parent / filename, path.parent / filename)
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest

if __name__ == "__main__":
    path = Path(sys.argv[1])
    manifest = package(path)
    print("Bundled extension version:", manifest["version"])

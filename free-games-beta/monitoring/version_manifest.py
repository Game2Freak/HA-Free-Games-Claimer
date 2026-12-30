#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Version the generated Chromium manifest without changing its extension identity."""
import json
import re
import sys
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
    return dict(manifest, version=f"{version}.{OVERLAY_REVISION}", version_name=version)

if __name__ == "__main__":
    path = Path(sys.argv[1])
    manifest = version_manifest(json.loads(path.read_text()))
    path.write_text(json.dumps(manifest, indent=2) + "\n")
    print("Bundled extension version:", manifest["version"])

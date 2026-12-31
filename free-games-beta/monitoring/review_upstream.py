#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Read-only compatibility review of a clean upstream Git checkout.

Never applies the overlay, runs upstream code, changes the lock or publishes.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

from prepare import plan
from upstream_lock import load_lock, validate_source


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def review(root, lock, *, baseline=False):
    root = Path(root)
    result = {"pinned_version": lock["version"], "pinned_commit": lock["commit"],
              "overlay_revision": lock["overlay_revision"], "mode": "baseline" if baseline else "review",
              "source_version": None, "source_commit": None, "same_commit": None,
              "status": "review_required", "reason": None, "planned_files": 0}
    try:
        if git(root, "status", "--porcelain"):
            result["reason"] = "checkout_not_clean"
            return result
        commit = git(root, "rev-parse", "HEAD")
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("invalid commit")
        result["source_commit"] = commit
        result["same_commit"] = commit == lock["commit"]
        package = json.loads((root / "wxt-dev-wxt/package.json").read_text())
        version = package.get("version")
        if not isinstance(version, str) or not re.fullmatch(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}", version) or max(map(int, version.split("."))) > 65535 or version == "0.0.0":
            result["reason"] = "unsupported_package_version"
            return result
        result["source_version"] = version
        if baseline or result["same_commit"]:
            if not result["same_commit"]:
                result["reason"] = "baseline_commit_mismatch"
                return result
            validate_source(root, lock)
        changes = plan(root)
        if git(root, "status", "--porcelain"):
            result["reason"] = "checkout_modified"
            return result
        result["planned_files"] = len(changes)
        result["status"] = "anchors_pass"
        result["reason"] = "pinned_source" if result["same_commit"] else "different_source_requires_review"
    except (OSError, ValueError, AttributeError, TypeError, subprocess.SubprocessError):
        result["reason"] = "source_or_overlay_contract_failed"
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    outcome = review(args.checkout, load_lock(), baseline=args.baseline)
    print(json.dumps(outcome, indent=2))
    raise SystemExit(0 if outcome["status"] == "anchors_pass" else 1)

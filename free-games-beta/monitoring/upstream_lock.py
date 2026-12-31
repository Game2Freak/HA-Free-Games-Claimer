#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Single reviewed source of truth for upstream and overlay versions."""
import argparse
import json
import re
from pathlib import Path

LOCK_PATH = Path(__file__).resolve().with_name("upstream-lock.json")


def load_lock(path=LOCK_PATH):
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or set(data) != {"version","commit","overlay_revision"}:
        raise ValueError("Invalid upstream lock fields")
    version, commit, revision = (data[k] for k in ("version","commit","overlay_revision"))
    if (not isinstance(version,str) or not re.fullmatch(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}",version)
            or max(map(int,version.split("."))) > 65535 or version == "0.0.0"):
        raise ValueError("Invalid upstream version")
    if not isinstance(commit,str) or not re.fullmatch(r"[0-9a-f]{40}",commit):
        raise ValueError("Upstream must use a full commit SHA")
    if type(revision) is not int or not 1 <= revision <= 65535:
        raise ValueError("Invalid overlay revision")
    return data


def validate_source(root, lock):
    package = json.loads((Path(root)/"wxt-dev-wxt/package.json").read_text())
    if package.get("version") != lock["version"]:
        raise ValueError("Upstream source package does not match reviewed version")


def validate_release(version, lock):
    match = re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)-beta\.([1-9][0-9]*)",version)
    if not match or int(match[1]) != lock["overlay_revision"]:
        raise ValueError("Intended release does not match reviewed overlay revision")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("commit","version","validate-source","validate-release"))
    parser.add_argument("value",nargs="?")
    args = parser.parse_args()
    lock = load_lock()
    if args.command == "validate-source":
        validate_source(args.value,lock)
    elif args.command == "validate-release":
        validate_release(args.value,lock)
    else:
        print(lock[args.command])

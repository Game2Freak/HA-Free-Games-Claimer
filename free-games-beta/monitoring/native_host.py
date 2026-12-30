#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Local native messaging receiver; runs as the browser user, never root."""
import base64
import hashlib
import json
import os
import re
from pathlib import Path
import struct
import sys
import tempfile
from datetime import datetime
from prepare import PUBLIC_KEY

HOST = "org.hafreegames.monitor"
ID = "".join(chr(ord("a")+int(n,16)) for n in hashlib.sha256(base64.b64decode(PUBLIC_KEY)).hexdigest()[:32])
ORIGIN = f"chrome-extension://{ID}/"
STORES = {"epic","steam","gog","indiegala","prime","fab"}
MAX = 256 * 1024

class ReportValidationError(ValueError):
    """Only fixed, allowlisted codes, never data or paths."""
    def __init__(self, code):
        super().__init__(code)
        self.code = code

def fields(value, expected, code="report_fields_mismatch"):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ReportValidationError(code)

def stamp(value, optional=True):
    if value is None and optional: return
    if not isinstance(value,str) or len(value)>32:
        raise ReportValidationError("invalid_timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z","+00:00"))
    except (ValueError, OverflowError):
        raise ReportValidationError("invalid_timestamp") from None
    if parsed.tzinfo is None: raise ReportValidationError("invalid_timestamp")

def validate(value):
    expected = ["schema","reportedAt","lastCheckAt","nextCheckAt","confirmedCount","libraryHistory","stores"]
    # A beta.11 worker/report remains safe to consume, with no title metadata.
    if isinstance(value, dict) and "confirmedClaims" in value:
        expected.append("confirmedClaims")
    if isinstance(value, dict) and ("workerRevision" in value or "reportSource" in value):
        expected.extend(["workerRevision", "reportSource"])
    if isinstance(value, dict) and "upgradeCheck" in value:
        expected.append("upgradeCheck")
    if isinstance(value, dict) and "runActivity" in value:
        expected.append("runActivity")
    if isinstance(value, dict) and "runEvents" in value:
        expected.append("runEvents")
    fields(value, expected)
    if "runEvents" in value:
        events = value["runEvents"]
        fields(events, ["lastStart", "lastFinish"], "invalid_run_events")
        def event_stamp(at, optional=False):
            try:
                stamp(at, optional)
                if at is not None and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z", at):
                    raise ReportValidationError("invalid_run_events")
            except ReportValidationError:
                raise ReportValidationError("invalid_run_events") from None
        event_stamp(events["lastStart"], True)
        finish = events["lastFinish"]
        if finish is not None:
            fields(finish, ["startedAt", "endedAt", "status", "observedClaims", "stores", "claims"], "invalid_run_events")
            event_stamp(finish["startedAt"]); event_stamp(finish["endedAt"])
            count = finish["observedClaims"]
            if (events["lastStart"] is None or finish["startedAt"] > events["lastStart"] or finish["endedAt"] < finish["startedAt"]
                    or finish["status"] not in ("finished", "ended_with_error") or type(count) is not int or not 0 <= count <= 50
                    or not isinstance(finish["stores"], list) or len(finish["stores"]) > 6
                    or not isinstance(finish["claims"], list) or len(finish["claims"]) > min(10,count)):
                raise ReportValidationError("invalid_run_events")
            seen = set()
            for row in finish["stores"]:
                fields(row, ["store", "result"], "invalid_run_events")
                if (not isinstance(row["store"],str) or row["store"] not in STORES or row["store"] in seen
                        or row["result"] not in ("ok","signed_out","network","changed","captcha","action","unfinished","not_free")):
                    raise ReportValidationError("invalid_run_events")
                seen.add(row["store"])
            for row in finish["claims"]:
                fields(row, ["store", "title"], "invalid_run_events")
                if (not isinstance(row["store"],str) or row["store"] not in STORES
                        or (row["title"] is not None and (not isinstance(row["title"],str) or not 1 <= len(row["title"]) <= 200))):
                    raise ReportValidationError("invalid_run_events")
    if "runActivity" in value:
        activity = value["runActivity"]
        fields(activity, ["state", "activeStores", "observedStores", "batch"], "invalid_run_activity")
        if activity["state"] not in ("running", "idle", "uncertain"):
            raise ReportValidationError("invalid_run_activity")
        for key in ("activeStores", "observedStores"):
            rows = activity[key]
            if (not isinstance(rows, list) or len(rows) > len(STORES)
                    or any(not isinstance(row, str) or row not in STORES for row in rows)
                    or len(set(rows)) != len(rows) or (activity["state"] != "running" and rows)):
                raise ReportValidationError("invalid_run_activity")
        batch = activity["batch"]
        if batch is not None:
            fields(batch, ["store", "current", "total"], "invalid_run_activity")
            if (activity["state"] != "running" or batch["store"] not in activity["activeStores"]
                    or type(batch["current"]) is not int or type(batch["total"]) is not int
                    or not 1 <= batch["current"] <= batch["total"] <= 100000 or batch["total"] < 2):
                raise ReportValidationError("invalid_run_activity")
    if "upgradeCheck" in value:
        check = value["upgradeCheck"]
        fields(check, ["version", "result", "checkedAt"], "invalid_upgrade_check")
        version = check["version"]
        if (not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){3}", version)
                or any(int(part) > 65535 for part in version.split("."))
                or check["result"] not in ("already_current", "refresh_requested", "already_attempted", "claim_in_progress", "error")):
            raise ReportValidationError("invalid_upgrade_check")
        try:
            if not isinstance(check["checkedAt"], str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z", check["checkedAt"]):
                raise ReportValidationError("invalid_upgrade_check")
            stamp(check["checkedAt"], False)
        except ReportValidationError:
            raise ReportValidationError("invalid_upgrade_check") from None
    if "workerRevision" in value:
        revision = value["workerRevision"]
        if (value["reportSource"] not in ("background", "manual")
                or (revision is not None and (type(revision) is not int or not 1 <= revision <= 65535))
                or (value["reportSource"] == "background" and revision is None)):
            raise ReportValidationError("invalid_worker_revision")
    if type(value["schema"]) is not int or value["schema"] != 1: raise ReportValidationError("unsupported_schema")
    stamp(value["reportedAt"],False)
    for key in ("lastCheckAt","nextCheckAt"): stamp(value[key])
    number=value["confirmedCount"]
    if number is not None and (type(number) is not int or not 0 <= number <= 9007199254740991): raise ReportValidationError("invalid_count")
    if isinstance(value["stores"],dict) and set(value["stores"]) == STORES - {"fab"}:
        raise ReportValidationError("legacy_store_set")
    fields(value["stores"], STORES, "store_set_mismatch")
    for row in value["stores"].values():
        fields(row,["enabled","login","check","claim"], "invalid_store")
        if type(row["enabled"]) is not bool or row["login"] not in ("signed_in","signed_out","unknown"): raise ReportValidationError("invalid_store")
        for status in (row["check"],row["claim"]):
            fields(status,["state","lastOkAt","lastErrorAt"], "invalid_status")
            if status["state"] not in ("ok","error","unknown"): raise ReportValidationError("invalid_status")
            stamp(status["lastOkAt"]); stamp(status["lastErrorAt"])
    hist = value["libraryHistory"]
    if not isinstance(hist,list) or len(hist)>200: raise ReportValidationError("invalid_history")
    for row in hist:
        fields(row,["store","title","recordedAt"], "invalid_history")
        if row["store"] not in STORES or not isinstance(row["title"],str) or not 1 <= len(row["title"]) <= 200: raise ReportValidationError("invalid_history")
        stamp(row["recordedAt"],False)
    confirmed = value.get("confirmedClaims", [])
    if not isinstance(confirmed, list) or len(confirmed) > 50:
        raise ReportValidationError("invalid_confirmed_claims")
    for row in confirmed:
        fields(row, ["sequence", "store", "title", "recordedAt"], "invalid_confirmed_claims")
        if (type(row["sequence"]) is not int or not 1 <= row["sequence"] <= 9007199254740991
                or row["store"] not in STORES
                or (row["title"] is not None and (not isinstance(row["title"], str) or not 1 <= len(row["title"]) <= 200))):
            raise ReportValidationError("invalid_confirmed_claims")
        stamp(row["recordedAt"], False)
    return value

def write_report(data, directory):
    directory.mkdir(parents=True, mode=0o700, exist_ok=True)
    directory.chmod(0o700)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=directory,delete=False) as tmp:
        name = Path(tmp.name)
        try:
            json.dump(validate(data),tmp,allow_nan=False,ensure_ascii=False)
            tmp.flush()
            os.fsync(tmp.fileno())
            name.replace(directory/"status.json")
        finally:
            name.unlink(missing_ok=True)

def framed_reply(message):
    encoded=json.dumps(message).encode()
    sys.stdout.buffer.write(struct.pack("<I",len(encoded)) + encoded)
    sys.stdout.buffer.flush()

def receive():
    # Only fixed diagnostic codes leave this process; never include report contents
    # or exception text (which can include private paths or data).
    if os.getuid() == 0 or len(sys.argv)<2 or sys.argv[1] != ORIGIN:
        return {"accepted":False, "reason":"unexpected_caller"}
    header=sys.stdin.buffer.read(4)
    if len(header)!=4: return {"accepted":False, "reason":"invalid_frame"}
    size=struct.unpack("<I",header)[0]
    if not 1 <= size <= MAX: return {"accepted":False, "reason":"invalid_frame"}
    packet=sys.stdin.buffer.read(size)
    if len(packet)!=size: return {"accepted":False, "reason":"invalid_frame"}
    try:
        report=validate(json.loads(packet))
    except ReportValidationError as error:
        return {"accepted":False, "reason":error.code}
    except (ValueError, TypeError, OverflowError):
        return {"accepted":False, "reason":"invalid_report"}
    try:
        write_report(report,Path.home()/".local/share/ha-free-games-monitor")
    except (OSError, ValueError, TypeError):
        return {"accepted":False, "reason":"write_failed"}
    return {"accepted":True}

def respond():
    try:
        reply = receive()
    except Exception:
        reply = {"accepted":False, "reason":"host_error"}
    if not reply["accepted"]:
        print("HA native monitoring: " + reply["reason"], file=sys.stderr, flush=True)
    framed_reply(reply)

def install():
    if os.getuid()==0: raise ValueError("Install as the desktop user, never root")
    script=Path(__file__).resolve()
    if not os.access(script,os.X_OK): raise ValueError("Native host script must be executable")
    config=Path.home()/".config/chromium/NativeMessagingHosts"
    config.mkdir(parents=True,exist_ok=True)
    manifest=config/(HOST+".json")
    payload={"name":HOST,"description":"Local read-only HA monitor","path":str(script),"type":"stdio","allowed_origins":[ORIGIN]}
    with manifest.open("x",encoding="utf-8") as f: json.dump(payload,f,indent=2)
    print("Installed host for extension ID",ID)

if __name__=="__main__":
    if sys.argv[1:] == ["--install"]:
        install()
    else:
        respond()



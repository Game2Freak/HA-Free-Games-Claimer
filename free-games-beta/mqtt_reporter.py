#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Optional read-only MQTT discovery adapter, isolated from the desktop."""
import hashlib
import json
import os
import re
import signal
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import paho.mqtt.client as mqtt
from native_host import validate
from prepare import OVERLAY_REVISION
from upstream_lock import load_lock
from claim_history import ClaimHistory, RunHistory, RELIABILITY_DAYS, ATTENTION_STREAK

REPORT = Path("/usr/share/novnc/monitor-status.json")
FRESH_SECONDS = 180
SCHEDULE_GRACE_SECONDS = 30 * 60
LONG_RUN_SECONDS = 60 * 60
# These values describe the publisher itself, not the extension feed.
INDEPENDENT = {"reporting_status", "extension_version", "upstream_version", "extension_update", "health_summary", "upstream_source_status", "local_storage_status"}
TOPIC = "free_games_beta"
STORES = ("epic", "steam", "gog", "indiegala", "prime", "fab")
LABELS = {"epic": "Epic Games", "steam": "Steam", "gog": "GOG",
          "indiegala": "IndieGala", "prime": "Prime Gaming", "fab": "Fab"}
STOP = False
EXTENSION_MANIFEST = Path("/opt/free-games-monitor/extension/manifest.json")
RELEASE_URL = "https://api.github.com/repos/spin311/epic-free-games-claim/releases/latest"
SOURCE_URL = "https://api.github.com/repos/spin311/epic-free-games-claim/commits?per_page=1"
LOW_SPACE_MIB = 512
RELEASE_INTERVAL = 6 * 60 * 60
RELEASE_RETRY = 15 * 60


def version_tuple(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}", value):
        return None
    return tuple(int(part) for part in value.split("."))


def installed_extension_version(path=EXTENSION_MANIFEST):
    try:
        manifest = json.loads(path.read_text())
        version = manifest["version"]
        if version_tuple(version) is not None:
            return version
        # New bundles have a fourth overlay revision component; version_name
        # must exactly match the upstream portion, not an arbitrary label.
        if isinstance(version, str):
            upstream, separator, revision = version.rpartition(".")
            if (separator and version_tuple(upstream) is not None
                    and re.fullmatch(r"[1-9][0-9]{0,4}", revision)
                    and int(revision) <= 65535 and manifest.get("version_name") == upstream):
                return upstream
        return None
    except (OSError, ValueError, TypeError, KeyError):
        return None


def latest_extension_version():
    try:
        req = Request(RELEASE_URL, headers={"Accept": "application/vnd.github+json",
                                            "User-Agent": "Free-Games-Browser-HA"})
        with urlopen(req, timeout=5) as reply:
            data = json.loads(reply.read(262145))
        tag = data.get("tag_name")
        if data.get("draft") or data.get("prerelease") or not isinstance(tag, str):
            return None
        value = tag.removeprefix("v")
        return value if version_tuple(value) is not None else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def latest_source_commit():
    """Public default-branch HEAD only; never fetch or execute extension code."""
    try:
        req = Request(SOURCE_URL, headers={"Accept": "application/vnd.github+json",
                                           "User-Agent": "Free-Games-Browser-HA"})
        with urlopen(req, timeout=5) as reply:
            raw = reply.read(262145)
        if len(raw) > 262144:
            return None
        data = json.loads(raw)
        if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
            return None
        sha = data[0].get("sha")
        return sha if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{40}", sha) else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def local_storage(data=Path("/data")):
    """Read metadata only; never open browser profiles or repair/delete databases."""
    attrs = {"free_mib": None, "low_space_threshold_mib": LOW_SPACE_MIB,
             "profile_present": None, "claim_history_present": None,
             "run_history_present": None, "last_started_bundle": None}
    try:
        data = Path(data)
        attrs["free_mib"] = shutil.disk_usage(data).free // (1024 * 1024)
        attrs["profile_present"] = (data / "home/chromium").is_dir()
        attrs["claim_history_present"] = (data / "confirmed-claim-history.sqlite3").is_file()
        attrs["run_history_present"] = (data / "scheduled-run-history.sqlite3").is_file()
        try:
            with (data / "ha-extension-started-version").open("r") as marker:
                value = marker.read(65).strip()
            if re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){3}", value):
                attrs["last_started_bundle"] = value
        except (OSError, UnicodeError):
            pass
        if attrs["free_mib"] < LOW_SPACE_MIB:
            return "low_space", attrs
        return ("ready" if attrs["profile_present"] else "profile_missing"), attrs
    except (OSError, ValueError):
        return "unknown", attrs


def update_status(installed, latest):
    a, b = version_tuple(installed), version_tuple(latest)
    if a is None or b is None:
        return "unknown"
    return "available" if b > a else "current"


class ReleaseMonitor:
    def __init__(self):
        self.installed = installed_extension_version()
        self.latest = None
        self.next_check = 0
        self.source_next_check = 0
        self.source_current = None
        self.source_last_success = None
        self.source_checked_at = None

    def values(self, now=None):
        now = time.monotonic() if now is None else now
        if now >= self.next_check:
            self.latest = latest_extension_version()
            self.next_check = now + (RELEASE_INTERVAL if self.latest else RELEASE_RETRY)
        if now >= self.source_next_check:
            self.source_current = latest_source_commit()
            self.source_checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
            if self.source_current:
                self.source_last_success = self.source_current
            self.source_next_check = now + (RELEASE_INTERVAL if self.source_current else RELEASE_RETRY)
        pinned = load_lock()["commit"]
        source_status = ("unknown" if not self.source_current else
                         "current" if self.source_current == pinned else "review_required")
        return {"extension_version": self.installed,
                "upstream_version": self.latest,
                "extension_update": update_status(self.installed, self.latest),
                "upstream_source_status": source_status,
                "upstream_source_status_attributes": {
                    "pinned_commit": pinned, "latest_source_commit": self.source_current,
                    "last_successful_source_commit": self.source_last_success,
                    "last_attempt_at": self.source_checked_at}}



def stop(*_):
    global STOP
    STOP = True


def inspect_report(path=REPORT, now=None):
    """Return a fresh report (only if valid), a safe status and a validated timestamp."""
    try:
        with path.open("rb") as stream:
            data = stream.read(262145)
    except FileNotFoundError:
        return None, "missing", None
    except OSError:
        return None, "read_error", None
    try:
        if len(data) > 262144:
            return None, "invalid", None
        report = validate(json.loads(data))
        reported = datetime.fromisoformat(report["reportedAt"].replace("Z", "+00:00"))
        age = ((now or datetime.now(timezone.utc)) - reported).total_seconds()
    except (ValueError, TypeError, OverflowError):
        return None, "invalid", None
    stamp = report["reportedAt"]
    if age < -15:
        return None, "clock_skew", stamp
    if age > FRESH_SECONDS:
        return None, "stale", stamp
    return report, "healthy", stamp


def fresh_report(path=REPORT, now=None):
    return inspect_report(path, now)[0]


def definitions():
    result = {
        "heartbeat": ("Heartbeat", "mdi:heart-pulse", None),
        "reporting_status": ("Reporting status", "mdi:connection", None),
        "extension_version": ("Extension version", "mdi:puzzle", None),
        "upstream_version": ("Latest upstream version", "mdi:source-branch", None),
        "extension_update": ("Extension update", "mdi:update", None),
        "upstream_source_status": ("Upstream source status", "mdi:source-commit", None),
        "local_storage_status": ("Local storage status", "mdi:harddisk", None),
        "confirmed_count": ("Confirmed count", "mdi:gamepad-variant", None),
        "last_report": ("Last report", "mdi:clock-outline", "timestamp"),
        "last_check": ("Last check", "mdi:clock-check-outline", "timestamp"),
        "next_check": ("Next check", "mdi:clock-start", "timestamp"),
        "recent_games": ("Recent games", "mdi:format-list-bulleted", None),
        "history_status": ("Claim history status", "mdi:database-check-outline", None),
        "worker_status": ("Background worker status", "mdi:puzzle-check-outline", None),
        "run_activity": ("Claim run activity", "mdi:progress-clock", None),
        "scheduled_run_started": ("Scheduled run started", "mdi:clock-start", None),
        "scheduled_run_finished": ("Scheduled run finished", "mdi:clock-check-outline", None),
        "history_total": ("Recorded claims total", "mdi:archive-outline", None),
        "history_month": ("Recorded claims this month", "mdi:calendar-month-outline", None),
        "history_day": ("Recorded claims today", "mdi:calendar-today", None),
        "history_week": ("Recorded claims this week", "mdi:calendar-week", None),
        "run_history_status": ("Scheduled run history status", "mdi:database-check-outline", None),
        "run_history_total": ("Recorded scheduled runs", "mdi:history", None),
        "schedule_status": ("Check schedule status", "mdi:calendar-clock", None),
        "health_summary": ("Health summary", "mdi:clipboard-pulse-outline", None),
    }
    for key, label in LABELS.items():
        result[f"{key}_reliability"] = (f"{label} recorded reliability", "mdi:chart-line", None)
        for stage, icon in (("login", "mdi:account-check"), ("check", "mdi:check-circle-outline"),
                            ("claim", "mdi:gift-outline")):
            result[f"{key}_{stage}"] = (f"{label} {stage}", icon, None)
    return result


def discovery(node):
    root = f"{TOPIC}/{node}"
    for key, (name, icon, device_class) in definitions().items():
        payload = {
            "name": name, "unique_id": f"{node}_{key}",
            "default_entity_id": f"sensor.free_games_beta_{key}",
            "state_topic": f"{root}/{key}",
            "expire_after": 90, "icon": icon,
            "device": {"identifiers": [node], "name": "Free Games Beta",
                       "manufacturer": "Game2Freak", "model": "Free Games Browser (Beta)"},
        }
        # Independent publisher metadata stays visible during extension feed loss.
        # Its unretained messages and expire_after still mark it unavailable if
        # the publisher stops. Preserve the existing feed LWT for all other sensors.
        if key not in INDEPENDENT:
            payload["availability_topic"] = f"{root}/availability"
        if key in ("history_status", "worker_status", "run_history_status", "schedule_status", "health_summary", "upstream_source_status", "local_storage_status"):
            payload["entity_category"] = "diagnostic"
        if key in ("upstream_source_status", "local_storage_status"):
            payload["json_attributes_topic"] = f"{root}/{key}_attributes"
        if key == "extension_version":
            payload["json_attributes_topic"] = f"{root}/extension_version_attributes"
        if key == "reporting_status":
            payload["entity_category"] = "diagnostic"
            payload["json_attributes_topic"] = f"{root}/reporting_status_attributes"
        if device_class:
            payload["device_class"] = device_class
        if key == "recent_games":
            payload["json_attributes_topic"] = f"{root}/recent_games_attributes"
        if key in ("confirmed_count", "history_total", "history_month", "history_day", "history_week", "run_history_total", "worker_status", "run_activity", "scheduled_run_finished") or key in ("schedule_status", "health_summary") or (key.rsplit("_", 1)[0] in STORES and key.endswith(("_check", "_claim", "_reliability"))):
            payload["json_attributes_topic"] = f"{root}/{key}_attributes"
        yield f"homeassistant/sensor/{node}/{key}/config", payload


def states(report):
    out = {
        "heartbeat": "healthy", "confirmed_count": report["confirmedCount"],
        "last_report": report["reportedAt"], "last_check": report["lastCheckAt"],
        "next_check": report["nextCheckAt"],
    }
    rows = sorted(report["libraryHistory"], key=lambda row: row["recordedAt"], reverse=True)[:10]
    out["recent_games"] = len(rows)
    for store in STORES:
        row = report["stores"][store]
        for key in ("login", "check", "claim"):
            out[f"{store}_{key}"] = (
                (row[key] if key == "login" else row[key]["state"])
                if row["enabled"] else "disabled"
            )
    return out, {"games": rows}


def service():
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        raise ValueError("Supervisor service token unavailable")
    req = Request("http://supervisor/services/mqtt",
                  headers={"Authorization": "Bearer " + token})
    with urlopen(req, timeout=5) as response:
        data = json.load(response)
    broker = data.get("data")
    if data.get("result") != "ok" or not isinstance(broker, dict):
        raise ValueError("No MQTT service")
    if not isinstance(broker.get("host"), str) or not broker["host"]:
        raise ValueError("No MQTT broker host")
    if not isinstance(broker.get("port"), int) or not 1 <= broker["port"] <= 65535:
        raise ValueError("No MQTT broker port")
    return broker


def node_id():
    path = Path("/data/mqtt-node-id")
    try:
        saved = path.read_text().strip()
        if len(saved) == 16 and all(c in "0123456789abcdef" for c in saved):
            return "free_games_beta_" + saved
    except OSError:
        pass
    value = os.urandom(8).hex()
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(value)
    return "free_games_beta_" + value


def publish(client, topic, payload, retain=False):
    if not isinstance(payload, str):
        payload = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    msg = client.publish(topic, payload, qos=1, retain=retain)
    if msg.rc != mqtt.MQTT_ERR_SUCCESS:
        raise ConnectionError("MQTT publish failed")
    msg.wait_for_publish(timeout=5)
    if not msg.is_published():
        raise ConnectionError("MQTT publish timed out")


class ClaimBatch:
    """Join new counts to confirmed-path metadata only in a continuous fresh feed.
    No backfill after recovery/restart and no guessing from library history.
    """
    def __init__(self):
        self.previous = None

    def update(self, report):
        empty = {"from_count": None, "to_count": None, "reported_at": None, "claims": []}
        if report is None or report["confirmedCount"] is None:
            self.previous = None
            return empty
        count = report["confirmedCount"]
        stamp = datetime.fromisoformat(report["reportedAt"].replace("Z", "+00:00"))
        old = self.previous
        self.previous = (count, stamp)
        if old is None or count <= old[0] or stamp <= old[1]:
            return empty
        # A confirmation may race the snapshot after the count write. In that
        # case no title is emitted; the existing count alert remains authoritative.
        matches = {}
        for row in report.get("confirmedClaims", []):
            at = datetime.fromisoformat(row["recordedAt"].replace("Z", "+00:00"))
            seq = row["sequence"]
            if old[0] < seq <= count and old[1] < at <= stamp:
                matches.setdefault(seq, []).append(row)
        # Never label an ambiguous sequence after a reset or duplicate entry.
        claims = [{"store": rows[0]["store"], "title": rows[0]["title"]}
                  for _, rows in sorted(matches.items()) if len(rows) == 1]
        return {"from_count": old[0], "to_count": count,
                "reported_at": report["reportedAt"], "claims": claims[:10]}


def worker_status(report, upstream=None):
    revision = report.get("workerRevision")
    if "workerRevision" not in report:
        status = "legacy_report"
    elif revision is None:
        status = "unknown"
    elif revision != OVERLAY_REVISION:
        status = "outdated"
    else:
        status = "current"
    upgrade = report.get("upgradeCheck") or {}
    # Do not present a previous bundled revision's outcome as the current upgrade.
    if upstream is None:
        upstream = installed_extension_version()
    if upgrade.get("version") != f"{upstream}.{OVERLAY_REVISION}":
        upgrade = {}
    return status, {"expected_revision": OVERLAY_REVISION, "background_revision": revision,
                    "report_source": report.get("reportSource"),
                    "upgrade_result": upgrade.get("result"), "upgrade_checked_at": upgrade.get("checkedAt"),
                    "upgrade_bundle": upgrade.get("version")}


def schedule_status(report, worker, now=None):
    """Conservative diagnostic for the reported next alarm, not a proof of missed runs."""
    now = now or datetime.now(timezone.utc)
    attrs = {"next_check_at": report.get("nextCheckAt"), "last_check_at": report.get("lastCheckAt"),
             "reported_at": report["reportedAt"], "grace_seconds": SCHEDULE_GRACE_SECONDS,
             "overdue_minutes": None, "run_started_at": None, "long_run_seconds": LONG_RUN_SECONDS}
    if worker != "current" or report.get("reportSource") != "background":
        return "unknown", attrs
    if not any(row["enabled"] for row in report["stores"].values()):
        return "no_enabled_stores", attrs
    activity = (report.get("runActivity") or {}).get("state")
    if activity == "running":
        events = report.get("runEvents") or {}
        start = events.get("lastStart")
        finish = (events.get("lastFinish") or {}).get("startedAt")
        if start and (not finish or parse_stamp(start) > parse_stamp(finish)) and parse_stamp(start) <= now:
            attrs["run_started_at"] = start
            if (now - parse_stamp(start)).total_seconds() >= LONG_RUN_SECONDS:
                return "running_long", attrs
        return "running", attrs
    if activity != "idle":
        return "unknown", attrs
    due = report.get("nextCheckAt")
    if not due:
        return "no_alarm_reported", attrs
    late = (now - parse_stamp(due)).total_seconds()
    attrs["overdue_minutes"] = max(0, int(late // 60))
    last = report.get("lastCheckAt")
    if late >= 0 and last and parse_stamp(due) <= parse_stamp(last) <= now:
        return "awaiting_schedule", attrs
    if late >= SCHEDULE_GRACE_SECONDS:
        return "overdue", attrs
    return ("due" if late >= 0 else "waiting"), attrs


def parse_stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def reliability_state(report, runs, store):
    if not report["stores"][store]["enabled"]:
        return "disabled", {}
    if not runs or runs["status"] != "ready":
        return "unknown", {}
    stats = runs["reliability"][store]
    attrs = dict(stats, window_days=RELIABILITY_DAYS, attention_threshold=ATTENTION_STREAK,
                 tracking_started_at=runs["attributes"]["tracking_started_at"])
    if not stats["observations"]:
        return "no_data", attrs
    return ("attention" if stats["attention_streak"] >= ATTENTION_STREAK else "ready"), attrs


def health_summary(report, feed, worker=None, schedule=None, claims=None, runs=None):
    """Bounded overview, no stale report content, titles, URLs or account data."""
    attrs = {"feed": feed, "worker": worker, "schedule": schedule,
             "claim_history": claims, "run_history": runs, "stores": None, "reasons": []}
    reasons = attrs["reasons"]
    if report is None:
        reasons.append("feed_" + feed)
        return "feed_unavailable", attrs
    groups = {"enabled": [], "disabled": [], "signed_in": [], "login_required": [],
              "login_unknown": [], "check_ok": [], "check_error": [], "check_unknown": [],
              "claim_error": [], "claim_unknown": []}
    for store in STORES:
        row = report["stores"][store]
        if not row["enabled"]:
            groups["disabled"].append(store)
            continue
        groups["enabled"].append(store)
        login = row["login"]
        groups["signed_in" if login == "signed_in" else "login_required" if login == "signed_out" else "login_unknown"].append(store)
        check = row["check"]["state"]
        groups["check_ok" if check == "ok" else "check_error" if check == "error" else "check_unknown"].append(store)
        claim = row["claim"]["state"]
        # No observed claim is normal, not a failure.
        if claim != "ok":
            groups["claim_error" if claim == "error" else "claim_unknown"].append(store)
    attrs["stores"] = groups
    for key in ("login_required", "check_error", "claim_error"):
        if groups[key]:
            reasons.append(key)
    if worker != "current":
        reasons.append("worker_" + (worker or "unknown"))
    if schedule in ("overdue", "running_long", "no_alarm_reported"):
        reasons.append("schedule_" + schedule)
    for key, value in (("claim_history", claims), ("run_history", runs)):
        if value == "storage_error":
            reasons.append(key + "_storage_error")
    if reasons:
        return "attention", attrs
    if not groups["enabled"]:
        return "no_enabled_stores", attrs
    for key in ("login_unknown","check_unknown"):
        if groups[key]:
            reasons.append(key)
    if schedule in (None,"unknown","awaiting_schedule"):
        reasons.append("schedule_" + (schedule or "unknown"))
    if claims != "ready":
        reasons.append("claim_history_" + (claims or "unknown"))
    if runs != "ready":
        reasons.append("run_history_" + (runs or "unknown"))
    if reasons:
        return "incomplete", attrs
    return "healthy", attrs


def publish_cycle(client, root, release_monitor, path=REPORT, now=None, claim_batch=None, claim_history=None, run_history=None):
    report, status, stamp = inspect_report(path, now)
    # Metadata remains available when the report is missing, invalid or stale.
    # Never recover or publish store data from a rejected snapshot.
    lock = load_lock()
    release_values = release_monitor.values()
    publish(client, f"{root}/extension_version_attributes", {
        "pinned_source_version": lock["version"], "pinned_source_commit": lock["commit"],
        "overlay_revision": lock["overlay_revision"],
        "expected_bundle_version": f'{lock["version"]}.{lock["overlay_revision"]}',
        "published_upstream_version": release_values.get("upstream_version")})
    for key, value in release_values.items():
        if key == "upstream_source_status_attributes":
            publish(client, f"{root}/{key}", value)
            continue
        if key == "upstream_source_status":
            continue  # attributes must precede state for notifications
        publish(client, f"{root}/{key}", "None" if value is None else str(value))
    if "upstream_source_status" in release_values:
        publish(client, f"{root}/upstream_source_status", release_values["upstream_source_status"])
    storage_state, storage_attrs = local_storage()
    publish(client, f"{root}/local_storage_status_attributes", storage_attrs)
    publish(client, f"{root}/local_storage_status", storage_state)
    publish(client, f"{root}/reporting_status", status)
    publish(client, f"{root}/reporting_status_attributes", {
        "last_reported_at": stamp, "freshness_limit_seconds": FRESH_SECONDS})
    worker = schedule = claim_status = run_status = None
    batch = claim_batch.update(report) if claim_batch is not None else ClaimBatch().update(report)
    if report is not None:
        values, attrs = states(report)
        worker, worker_attrs = worker_status(report)
        publish(client, f"{root}/worker_status_attributes", worker_attrs)
        publish(client, f"{root}/worker_status", worker)
        activity = report.get("runActivity") if report.get("reportSource") == "background" and worker == "current" else None
        activity = activity or {}
        batch_progress = activity.get("batch") or {}
        publish(client, f"{root}/run_activity_attributes", {
            "active_stores": activity.get("activeStores", []), "observed_stores": activity.get("observedStores", []),
            "batch_store": batch_progress.get("store"), "batch_current": batch_progress.get("current"),
            "batch_total": batch_progress.get("total"), "reported_at": report["reportedAt"]})
        publish(client, f"{root}/run_activity", activity.get("state", "unknown"))
        schedule, schedule_attrs = schedule_status(report, worker, now)
        publish(client, f"{root}/schedule_status_attributes", schedule_attrs)
        publish(client, f"{root}/schedule_status", schedule)
        # Publish durable timestamps rather than a sampled transient running state.
        # Older/unsupported reports must not synthesize a new start or finish.
        events = report.get("runEvents") if worker == "current" else None
        finished = (events or {}).get("lastFinish") or {}
        publish(client, f"{root}/scheduled_run_started", (events.get("lastStart") or "not_recorded") if events is not None else "unknown")
        publish(client, f"{root}/scheduled_run_finished_attributes", {
            "started_at": finished.get("startedAt"), "ended_at": finished.get("endedAt"),
            "status": finished.get("status"), "observed_claims": finished.get("observedClaims"),
            "stores": finished.get("stores", []), "claims": finished.get("claims", [])})
        publish(client, f"{root}/scheduled_run_finished", (finished.get("endedAt") or "not_recorded") if events is not None else "unknown")
        # Publish matching attributes before their state; notification checks
        # both ends of the count transition and falls back if attributes lag.
        publish(client, f"{root}/confirmed_count_attributes", batch)
        for store in STORES:
            for stage in ("check", "claim"):
                row = report["stores"][store][stage]
                enabled = report["stores"][store]["enabled"]
                publish(client, f"{root}/{store}_{stage}_attributes", {
                    "last_success_at": row["lastOkAt"] if enabled else None,
                    "last_error_at": row["lastErrorAt"] if enabled else None})
        for key, value in values.items():
            publish(client, f"{root}/{key}", "None" if value is None else str(value))
        publish(client, f"{root}/recent_games_attributes", attrs)
        # Persistence is optional and deliberately isolated from the legacy feed.
        # Never store data from stale or invalid reports; no replayed alert triggers.
        if claim_history is not None:
            try:
                history = claim_history.observe(report, now)
            except Exception:
                # Do not log paths, SQL errors, titles or report contents.
                history = None
            claim_status = history["status"] if history else "storage_error"
            if history is None:
                publish(client, f"{root}/history_status", "storage_error")
                for key in ("history_total", "history_month", "history_day", "history_week"):
                    publish(client, f"{root}/{key}_attributes", {})
                    publish(client, f"{root}/{key}", "None")
            else:
                publish(client, f"{root}/history_status", history["status"])
                for key, field in (("history_total", "total"), ("history_month", "month"), ("history_day", "day"), ("history_week", "week")):
                    publish(client, f"{root}/{key}_attributes", history[f"{field}_attributes"])
                    publish(client, f"{root}/{key}", str(history[field]))
        # Independent run history: failure cannot affect claim totals or the live feed.
        if run_history is not None:
            try:
                runs = run_history.observe(report, now)
            except Exception:
                runs = None
            run_status = runs["status"] if runs else "storage_error"
            publish(client, f"{root}/run_history_status", run_status)
            publish(client, f"{root}/run_history_total_attributes", runs["attributes"] if runs else {})
            publish(client, f"{root}/run_history_total", str(runs["total"]) if runs else "None")
            for store in STORES:
                state, stats = reliability_state(report, runs if worker == "current" else None, store)
                publish(client, f"{root}/{store}_reliability_attributes", stats)
                publish(client, f"{root}/{store}_reliability", state)
    summary, summary_attrs = health_summary(report, status, worker, schedule, claim_status, run_status)
    publish(client, f"{root}/health_summary_attributes", summary_attrs)
    publish(client, f"{root}/health_summary", summary)
    # Keep existing availability topic and semantics for all feed-dependent
    # sensors and notifications. The broker's last will is unchanged.
    publish(client, f"{root}/availability", "online" if report is not None else "offline", retain=True)
    return status


def run_session(node, release_monitor=None):
    release_monitor = release_monitor or ReleaseMonitor()
    broker = service()
    root = f"{TOPIC}/{node}"
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id="fgb-" + hashlib.sha256(node.encode()).hexdigest()[:16])
    if broker.get("username"):
        client.username_pw_set(broker["username"], broker.get("password"))
    if broker.get("ssl") is True:
        client.tls_set()
    client.will_set(f"{root}/availability", "offline", qos=1, retain=True)
    client.connect(broker["host"], broker["port"], keepalive=30)
    client.loop_start()
    try:
        deadline = time.monotonic() + 10
        while not client.is_connected() and not STOP and time.monotonic() < deadline:
            time.sleep(.1)
        if not client.is_connected():
            raise ConnectionError("MQTT connection unavailable")
        print("MQTT reporting connected", flush=True)
        next_discovery = 0
        last_feed_state = None
        claim_batch = ClaimBatch()
        claim_history = ClaimHistory()
        run_history = RunHistory()
        while not STOP and client.is_connected():
            if time.monotonic() >= next_discovery:
                for topic, payload in discovery(node):
                    publish(client, topic, payload, retain=True)
                next_discovery = time.monotonic() + 120
            status = publish_cycle(client, root, release_monitor, claim_batch=claim_batch, claim_history=claim_history, run_history=run_history)
            if status != last_feed_state:
                print("MQTT monitoring feed: " + ("online (fresh snapshot published)" if status == "healthy" else "offline (" + status + ")"), flush=True)
                last_feed_state = status
            for _ in range(15):
                if STOP or not client.is_connected():
                    break
                time.sleep(1)
    finally:
        if client.is_connected():
            try:
                publish(client, f"{root}/availability", "offline", retain=True)
            except (RuntimeError, OSError):
                pass
        client.disconnect()
        client.loop_stop()


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    release_monitor = ReleaseMonitor()
    while not STOP:
        try:
            run_session(node_id(), release_monitor)
        except Exception:
            # Don't log broker credentials or report contents.
            print("MQTT unavailable; retrying independently of desktop", flush=True)
        for _ in range(20):
            if STOP:
                return
            time.sleep(1)


if __name__ == "__main__":
    main()






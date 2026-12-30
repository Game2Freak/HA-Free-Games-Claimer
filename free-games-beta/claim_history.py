# SPDX-License-Identifier: GPL-3.0-only
"""Persist observed confirmation details locally, independent of upstream library history."""
import os
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path

STORES = ("epic", "steam", "gog", "indiegala", "prime", "fab")
RUN_HISTORY_PATH = Path("/data/scheduled-run-history.sqlite3")
HISTORY_PATH = Path("/data/confirmed-claim-history.sqlite3")
SCHEMA_VERSION = 1
RECENT_LIMIT = 20


def utc_stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat(timespec="microseconds")


def period_bounds(now):
    day = now.date()
    week = day - timedelta(days=day.weekday())
    month = day.replace(day=1)
    next_month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    return {"day": (day.isoformat(), (day + timedelta(days=1)).isoformat()),
            "week": (week.isoformat(), (week + timedelta(days=7)).isoformat()),
            "month": (month.isoformat(), next_month.isoformat())}


class ClaimHistory:
    """A failure here must not stop the browser or legacy MQTT telemetry."""

    def __init__(self, path=HISTORY_PATH):
        self.path = Path(path)

    def connect(self):
        # A new database is private from its creation; do not truncate existing data.
        if self.path.is_symlink():
            raise OSError("Unexpected history path")
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        db = sqlite3.connect(self.path, timeout=1)
        try:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError("Unsupported history schema")
            if version == 0:
                with db:
                    db.execute("""CREATE TABLE IF NOT EXISTS confirmations (
                        sequence INTEGER NOT NULL, store TEXT NOT NULL,
                        title TEXT, recorded_at TEXT NOT NULL,
                        PRIMARY KEY (sequence, store, recorded_at)
                    )""")
                    db.execute("CREATE INDEX IF NOT EXISTS confirmations_date ON confirmations(recorded_at)")
                    db.execute("CREATE TABLE IF NOT EXISTS history_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
                    db.execute("INSERT OR IGNORE INTO history_meta VALUES ('started_at', ?)",
                               (datetime.now(timezone.utc).isoformat(timespec="microseconds"),))
                    db.execute("PRAGMA user_version = 1")
            return db
        except Exception:
            db.close()
            raise

    def observe(self, report, now=None):
        """Only call with a fresh, native-validated report. Never use libraryHistory."""
        if report is None:
            return None
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        month = now.strftime("%Y-%m")
        stamp = utc_stamp(report["reportedAt"])
        with closing(self.connect()) as db:
            with db:
                # Native validation bounds entries and types; timestamps after
                # the snapshot cannot yet be witnessed and are ignored.
                rows = []
                for row in report.get("confirmedClaims", []):
                    at = utc_stamp(row["recordedAt"])
                    if at <= stamp:
                        rows.append((row["sequence"], row["store"], row["title"], at))
                db.executemany("INSERT OR IGNORE INTO confirmations VALUES (?, ?, ?, ?)", rows)
                totals = dict.fromkeys(STORES, 0)
                totals.update(db.execute("SELECT store, count(*) FROM confirmations GROUP BY store"))
                bounds = period_bounds(now)
                periods = {}
                for period, (start, end) in bounds.items():
                    counts = dict.fromkeys(STORES, 0)
                    counts.update(db.execute(
                        "SELECT store, count(*) FROM confirmations WHERE recorded_at >= ? AND recorded_at < ? GROUP BY store",
                        (start, end)))
                    periods[period] = counts
                monthly = periods["month"]
                recent = [{"store": store, "title": title, "recorded_at": at}
                          for store, title, at in db.execute(
                              "SELECT store,title,recorded_at FROM confirmations ORDER BY recorded_at DESC, sequence DESC LIMIT ?",
                              (RECENT_LIMIT,))]
                latest_by_store = {}
                for store in STORES:
                    latest = db.execute("SELECT title,recorded_at FROM confirmations WHERE store=? ORDER BY recorded_at DESC, sequence DESC LIMIT 1", (store,)).fetchone()
                    latest_by_store[store] = {"title": latest[0], "recorded_at": latest[1]} if latest else None
                started = db.execute("SELECT value FROM history_meta WHERE key='started_at'").fetchone()[0]
                first = db.execute("SELECT min(recorded_at) FROM confirmations").fetchone()[0]
            return {
                "status": "ready" if "confirmedClaims" in report else "legacy_report",
                "total": sum(totals.values()), "month": sum(monthly.values()),
                "total_attributes": {"stores": totals, "recent": recent,
                                     "tracking_started_at": started, "first_recorded_at": first,
                                     "latest_by_store": latest_by_store},
                "month_attributes": {"stores": monthly, "month": month, "timezone": "UTC"},
                "day": sum(periods["day"].values()), "week": sum(periods["week"].values()),
                "day_attributes": {"stores": periods["day"], "date": bounds["day"][0], "timezone": "UTC"},
                "week_attributes": {"stores": periods["week"], "week_start": bounds["week"][0],
                                    "week_end_exclusive": bounds["week"][1], "timezone": "UTC"},
            }


ATTENTION_RESULTS = frozenset(("signed_out", "network", "changed", "captcha", "action", "unfinished"))
RELIABILITY_DAYS = 30
ATTENTION_STREAK = 2


def store_reliability(db, now):
    """Only explicit results in observed completed runs; never infer a failure from absence."""
    cutoff = utc_stamp((now - timedelta(days=RELIABILITY_DAYS)).isoformat())
    end = utc_stamp(now.isoformat())
    result = {store: {"observations": 0, "ok": 0, "not_free": 0, "attention": 0,
                      "attention_streak": 0, "last_result": None, "last_ended_at": None,
                      "ok_percent": None} for store in STORES}
    for ended, raw in db.execute(
            "SELECT ended_at,stores_json FROM runs WHERE ended_at >= ? AND ended_at <= ? ORDER BY ended_at,started_at",
            (cutoff,end)):
        for row in json.loads(raw):
            store, outcome = row["store"], row["result"]
            if store not in result or outcome not in ATTENTION_RESULTS | {"ok","not_free"}:
                continue
            stats = result[store]
            stats["observations"] += 1
            bucket = "attention" if outcome in ATTENTION_RESULTS else outcome
            stats[bucket] += 1
            stats["attention_streak"] = stats["attention_streak"] + 1 if bucket == "attention" else 0
            stats["last_result"], stats["last_ended_at"] = outcome, ended
    for stats in result.values():
        # A non-free result is neither a successful check nor a failure.
        denominator = stats["ok"] + stats["attention"]
        if denominator:
            stats["ok_percent"] = round(100 * stats["ok"] / denominator, 1)
    return result


class RunHistory:
    """A separate private DB; failed writes must not affect claim history or alerts."""
    def __init__(self, path=RUN_HISTORY_PATH):
        self.path = Path(path)

    def connect(self):
        if self.path.is_symlink():
            raise OSError("Unexpected run history path")
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(fd)
        db = sqlite3.connect(self.path, timeout=1)
        try:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("Unsupported run history schema")
            if version == 0:
                with db:
                    db.execute("""CREATE TABLE IF NOT EXISTS runs (
                        started_at TEXT PRIMARY KEY, ended_at TEXT,
                        status TEXT NOT NULL, observed_claims INTEGER,
                        stores_json TEXT NOT NULL DEFAULT '[]'
                    )""")
                    db.execute("CREATE TABLE IF NOT EXISTS run_meta (key TEXT PRIMARY KEY,value TEXT NOT NULL)")
                    db.execute("INSERT OR IGNORE INTO run_meta VALUES ('started_at',?)",
                               (datetime.now(timezone.utc).isoformat(timespec="microseconds"),))
                    db.execute("PRAGMA user_version=1")
            return db
        except Exception:
            db.close()
            raise

    def observe(self, report, now=None):
        """Fresh, native-validated reports only; never invent missing runs."""
        if report is None:
            return None
        now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        stamp = utc_stamp(report["reportedAt"])
        events = report.get("runEvents")
        with closing(self.connect()) as db:
            with db:
                if events is not None:
                    start = events.get("lastStart")
                    if start and utc_stamp(start) <= stamp:
                        db.execute("INSERT OR IGNORE INTO runs (started_at,status) VALUES (?, 'start_only')",
                                   (utc_stamp(start),))
                    finish = events.get("lastFinish")
                    if finish:
                        started = utc_stamp(finish["startedAt"])
                        ended = utc_stamp(finish["endedAt"])
                        if started <= ended <= stamp:
                            # A finish can be the first snapshot of a short run.
                            # A completed row is immutable on repeated or older reports.
                            db.execute("""INSERT INTO runs (started_at,ended_at,status,observed_claims,stores_json)
                                VALUES (?,?,?,?,?) ON CONFLICT(started_at) DO UPDATE SET
                                ended_at=excluded.ended_at,status=excluded.status,
                                observed_claims=excluded.observed_claims,stores_json=excluded.stores_json
                                WHERE runs.ended_at IS NULL""",
                                (started, ended, finish["status"], finish["observedClaims"],
                                 json.dumps(finish["stores"], separators=(",",":"))))
                def counts(bounds=None):
                    sql = "SELECT status,count(*) FROM runs"
                    args = ()
                    if bounds:
                        sql += " WHERE started_at >= ? AND started_at < ?"
                        args = bounds
                    values = dict.fromkeys(("start_only","finished","ended_with_error"),0)
                    values.update(db.execute(sql + " GROUP BY status", args))
                    return {"total": sum(values.values()), **values}
                all_counts = counts()
                bounds = period_bounds(now)
                periods = {key: {"start": limits[0], "end_exclusive": limits[1], **counts(limits)}
                           for key, limits in bounds.items()}
                recent = [{"started_at": started, "ended_at": ended, "status": status,
                           "observed_claims": observed, "stores": json.loads(stores)}
                          for started, ended, status, observed, stores in db.execute(
                              "SELECT started_at,ended_at,status,observed_claims,stores_json FROM runs ORDER BY started_at DESC LIMIT ?",
                              (RECENT_LIMIT,))]
                tracking = db.execute("SELECT value FROM run_meta WHERE key='started_at'").fetchone()[0]
                reliability = store_reliability(db, now)
            return {"status": "ready" if events is not None else "legacy_report",
                    "total": all_counts["total"], "reliability": reliability,
                    "attributes": {"counts": all_counts, "periods": periods, "timezone":"UTC",
                                   "recent":recent, "tracking_started_at":tracking}}

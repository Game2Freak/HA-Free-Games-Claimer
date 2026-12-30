# SPDX-License-Identifier: GPL-3.0-only
"""Persist observed confirmation details locally, independent of upstream library history."""
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path

STORES = ("epic", "steam", "gog", "indiegala", "prime", "fab")
HISTORY_PATH = Path("/data/confirmed-claim-history.sqlite3")
SCHEMA_VERSION = 1
RECENT_LIMIT = 20


def utc_stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).isoformat(timespec="microseconds")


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
                monthly = dict.fromkeys(STORES, 0)
                # UTC calendar month, using an indexed lexical range.
                start = month + "-01"
                next_month = (now.replace(day=28) + timedelta(days=4)).strftime("%Y-%m") + "-01"
                monthly.update(db.execute(
                    "SELECT store, count(*) FROM confirmations WHERE recorded_at >= ? AND recorded_at < ? GROUP BY store",
                    (start, next_month)))
                recent = [{"store": store, "title": title, "recorded_at": at}
                          for store, title, at in db.execute(
                              "SELECT store,title,recorded_at FROM confirmations ORDER BY recorded_at DESC, sequence DESC LIMIT ?",
                              (RECENT_LIMIT,))]
                started = db.execute("SELECT value FROM history_meta WHERE key='started_at'").fetchone()[0]
                first = db.execute("SELECT min(recorded_at) FROM confirmations").fetchone()[0]
            return {
                "status": "ready" if "confirmedClaims" in report else "legacy_report",
                "total": sum(totals.values()), "month": sum(monthly.values()),
                "total_attributes": {"stores": totals, "recent": recent,
                                     "tracking_started_at": started, "first_recorded_at": first},
                "month_attributes": {"stores": monthly, "month": month, "timezone": "UTC"},
            }

# Backup, recovery and release promotion

## Before every beta upgrade (iPhone-friendly)

1. In Home Assistant, open Settings → Apps (Add-ons) → Free Games Browser (Beta). Confirm the current version and record it. Keep automatic updates off while testing.
2. Create an app-inclusive Home Assistant backup before upgrading (or use the backup option offered by the update screen). Wait for backup completion and check it appears in Settings → System → Backups. Keep a copy off the Pi using Home Assistant's supported backup storage; protect it as it may contain authenticated browser sessions. A free-space diagnostic is not evidence of a backup.
3. Stop the stable browser if it is also configured to claim. Do not remove either app or clear its data. Upgrade beta, then check Ingress, current worker revision, reporting, all enabled store logins, claim count and history. Allow the next genuine scheduled run to complete.
4. If an update is faulty, stop beta, use the pre-update app-inclusive backup in Home Assistant's backup restore interface to restore the affected app/version and data, and verify the restored version and logins before resuming. Older immutable image tags are retained, but availability of a specific restore option depends on Supervisor and backup contents. If the UI cannot restore the old version, stop and request help rather than editing version metadata or deleting data. Restore can discard activity since the backup.

## Safe profile boundaries

Stable and beta have separate persistent Chromium user data directories. Do not point two live processes at one profile, copy cookies alone, or expose profile backups to third parties. Chromium session encryption, extension IDs, browser versions and store verification can make copied logins unusable. A separate offline profile migration is not yet a supported feature. For now, sign in manually to the target browser and disable claiming in the other. This preserves the known working profile and avoids duplicate claims. Never run both claiming browsers together.

## Local diagnostics

Beta.24's local storage status measures free space on the add-on data volume (low below 512 MiB), presence of the profile directory and statistics database files, and the previous startup bundle marker if valid. It does not inspect cookies, check database integrity, prove credentials, or certify backup/restore success. Unknown means diagnostics could not be read; profile_missing may occur in an uninitialised profile. Back up before repairs. Free disk space using supported Home Assistant storage tools, not by deleting a profile or SQLite files. MQTT diagnostics remain independent of the extension feed but unavailable when the publisher stops.

## Stable promotion gates

- Keep stable 0.1.4 unchanged until an independently reviewed stable candidate is built; stable currently uses the official extension and has a separate profile.
- Confirm beta's real scheduled runs and claim details, notification delivery on iPhone, retention after restart/update, error recovery, Ingress/VNC and low-space/source diagnostics.
- Review dependencies, extension distribution, options and translations; preserve the stable slug, existing profile and settings. Do not blindly merge the beta branch into main or replace the official extension with a different identity.
- Test ARM64 and AMD64, retain rollback artifacts, document any migration, and obtain explicit approval before publishing stable.

## Beta.25 candidate: optional reporter process recovery

With MQTT enabled the desktop supervisor attempts up to three process restarts after 30, 60, and 120 seconds on unexpected exits or spawn failure, then leaves the desktop running. A restart can temporarily interrupt reporting; claim history is still deduplicated by its existing database. The Ingress health page shows attempts during this startup. This does not restart Chromium or run stores, and does not restore a backup, repair storage, or migrate a profile. If recovery is exhausted, inspect logs and arrange a safe add-on restart after any claim run. Normal MQTT reconnect behaviour is unchanged.

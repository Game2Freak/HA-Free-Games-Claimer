# Free Games Browser (Beta)

**Experimental, separate installation.** The stable browser and its profile are not modified. The pre-built image includes a pinned upstream revision with the opt-in reporting overlay. Do not install the official store extension in this beta profile. Do not enable claiming in both profiles at the same time.

1. Start the beta and open its Web UI. Wait until all desktop processes are running.
2. Open the browser desktop. Open Chromium's extensions menu and look for **Free Game Claimer (HA Monitor)**. If it is absent, visit chrome://extensions, enable Developer mode and use Load unpacked, choosing /opt/free-games-monitor/extension.
3. Open the extension popup; click **Enable HA reporting** and approve the native messaging permission. No store login is needed for the first heartbeat test.
4. Return to the beta Web UI using the Home Assistant sidebar. A report should arrive within about a minute; allow up to three minutes. If no report arrives, check that reporting is enabled and send the add-on logs (redact personal information). In the beta.9, use the reporting diagnostics described below.
5. Manually sign in to stores if desired. Complete any verification yourself. Use the upstream UI to configure store activity. The beta doesn't migrate settings or credentials. Stop the stable browser before enabling claiming in beta.
6. Restart beta and check that its profile and monitoring preference persist. Disable HA reporting and confirm the dashboard becomes stale after three minutes.

Store status is last observed, not a live proof of authentication; unknown means no observation. History includes previously owned titles. Confirmed count is the upstream counter. MQTT discovery is optional; notifications can be configured separately in Home Assistant. Supervisor's own running-state entity may be used for an existing stop alert.

The report is local and readable through administrator-only Ingress. Do not share screenshots containing private game history. The reporting adapter never reads credentials, cookies, redemption codes, or raw error messages. Disabling reporting stops future snapshots; the dashboard hides stale reports, though the last private snapshot remains in the beta profile. Uninstalling beta with data removal deletes that profile. Do not uninstall stable.

## Pre-built images

Starting with v0.2.0-beta.4, Home Assistant downloads the tested image from GitHub Container Registry rather than compiling Chromium and the extension locally. The version tag is shared by native AMD64 and ARM64 builds; Docker chooses the right architecture automatically. The browser profile remains in the existing persistent /data volume. No additional account or registry credentials should be required. The main add-on remains independently maintained.

## Configuration (beta.7)

The Configuration tab uses readable English setting names and descriptions. Underlying option keys, existing saved values and defaults have not changed. Save and restart the add-on after changing its options or Network mapping.

| Setting | Default | What it does |
|---|---|---|
| Home Assistant monitoring (MQTT) (`mqtt_reporting`) | Off | Enable the optional MQTT discovery reporter. Requires a broker, MQTT integration and HA reporting in the extension. |
| Enable direct VNC access (`direct_vnc`) | Off | Optional native VNC access; Ingress works without it. |
| Direct VNC password (`vnc_password`) | Blank | Only needed for direct VNC: a unique random eight-character ASCII alphanumeric password. |
| Desktop width (pixels) (`desktop_width`) | 1280 | Allowed range 640–2560; applies to both interfaces. |
| Desktop height (pixels) (`desktop_height`) | 800 | Allowed range 480–1600; applies to both interfaces. |
| Network: optional direct VNC host port (`5901/tcp`) | Disabled | Map to an unused host port such as 5906 for beta, only on a trusted LAN or VPN. |

If a label is missing, reload the app store and reopen Configuration; a current Supervisor/frontend is required. Labels are supplied through `translations/en.yaml`.

## Optional direct VNC (Remoter Pro and other VNC clients)

Ingress continues to work regardless of the direct VNC setting. Direct VNC is off
by default and requires both explicit enablement and a host port mapping.

1. In the add-on's Configuration tab, turn on `direct_vnc`.
2. Set `vnc_password` to a unique randomly generated password of exactly eight
   ASCII letters and digits. Do not reuse a store or Home Assistant password.
   Classic VNC authentication only considers eight characters.
3. In the Network section (show disabled ports if necessary), set the host port
   for `5901/tcp` to an unused port, for example 5906 (use 5905 for stable if both are enabled). Save the configuration
   and restart the add-on. Change this host port if another add-on uses it.
4. In Remoter Pro, create a VNC connection to your Home Assistant host's local
   IPv4 address, using the chosen host port and your VNC password. Leave the
   username blank.

Both beta interfaces control the same beta desktop and browser profile (separate from stable). No port mapping
is needed for Ingress; its loopback-only VNC server stays on 5900. Only the
separate password-protected VNC listener on 5901 can be published.

The direct VNC protocol does not encrypt screen, keyboard or clipboard traffic.
Use only a trusted private network or a secure VPN; never forward the VNC port
on a router or expose it on the internet. Anyone who knows the VNC password can
control the signed-in desktop. Disable direct VNC and clear the host port after
use if you do not need it continuously. Restart to apply changes.

### Desktop resolution

`desktop_width` (640–2560) and `desktop_height` (480–1600) apply to both
interfaces after restarting. Defaults are 1280 × 800. Try 1024 × 768 if text is
too small on a phone, and use landscape orientation and client zoom.

The beta reporting overlay retains its extension identity and persistent profile.

## Optional Home Assistant MQTT reporting

1. Have an MQTT broker (such as Mosquitto) running and the Home Assistant MQTT integration configured with discovery enabled.
2. Enable `mqtt_reporting` in the beta add-on Configuration, save and restart.
3. Keep extension HA reporting enabled. Look under Settings → Devices & services → MQTT for **Free Games Beta**. Discovery can take a couple of minutes.
4. The sensors include heartbeat, confirmed count, report/check timestamps, recent history and per-store login/check/claim states. Disabled stores are marked disabled. Sign-in is last observed; game history can include previously owned titles.

The optional reporter uses Supervisor's MQTT service information; no additional network port or manual broker credentials are needed. If the broker is unavailable it retries without interrupting Chromium or Ingress. Fresh reports expire after three minutes; MQTT sensor states expire after 90 seconds without updates. MQTT availability goes offline when the local report is stale or the reporter stops. Live state and recent game titles are not retained by the broker, but Home Assistant may record them. Discovery configurations and availability are retained. Turn the option off and restart to stop publishing; previously discovered entities may remain in Home Assistant as unavailable and can be removed manually.

## Credits and source

[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) by [spin311](https://github.com/spin311) and contributors. [Support upstream](https://github.com/sponsors/spin311). This unofficial fork preserves upstream GPL-3.0 licensing and adds an independently maintained GPL-3.0-only reporting overlay. Beta.8 exact revision: b6a7c323a918671686e8f52711b9c8a892a24746 (4.4.1). Build recipe and overlay are in this repository; the exact modified source archive, upstream license and revision are also included in the image at /usr/share/doc/free-games-monitor. The build uses no additional account authentication changes.

Beta.6 was verified running on a Raspberry Pi 4 with healthy native messaging/MQTT, all five monitored stores last observed signed in, and the confirmed counter increasing after a scheduled check. This is not a guarantee of successful claims on every store or host.


## Extension versions and alerts (beta.6)

MQTT exposes `sensor.free_games_beta_extension_version`, `sensor.free_games_beta_upstream_version`, and `sensor.free_games_beta_extension_update` (available/current/unknown). The installed version comes from the packaged manifest. The public upstream latest-release endpoint is queried at most once every six hours on success, or every 15 minutes on failure; no credentials or private game history are sent. A newer upstream release requires a tested add-on image, not an in-place extension update. See [notification setup](../home-assistant/README.md). The beta.6 images passed native builds and anonymous public download checks, and the installed version and upstream release sensors were live-verified.

## Understanding store results

The Ingress status page shows the last observed result. **Last result OK** means the stage has reported a success, not that a game was necessarily available or newly claimed. **Needs attention** means the monitor has an unresolved failure report. **No current result** means no usable current result was observed (including a dismissed warning); it is not a failure or proof that no games were available. A disabled store is labelled separately. The MQTT state values remain `ok`, `error`, `unknown` and `disabled`; existing Lovelace and notification automations are not affected. Check the extension popup for actual account prompts or claim details. In beta.8 Fab is included as a sixth monitored store. Existing MQTT IDs are unchanged; the upstream confirmed counter includes both games and Fab assets.

## Notifications and troubleshooting

See [notification setup](../home-assistant/README.md) for nine independent automation categories and the import URL. If monitoring stops, check that both the extension HA reporting switch and add-on MQTT option are enabled, the broker is available, and the native report is fresh. If an individual claim status is unknown, do not force a new claim; wait for a genuine offer or inspect the extension popup. For an upstream version update, wait for a tested beta image rather than installing another copy of the extension. For rollback, keep a Home Assistant app backup including data and use the supported restore procedure; versioned registry images are not overwritten. Never uninstall with data removal to troubleshoot.

## Fab assets (beta.8)

Fab is optional, off by default in upstream. Open Fab directly in the beta browser and sign in to your own Epic account. Read and accept any required terms yourself, then enable Fab and grant its requested site permission in the extension only if desired. Upstream 4.4.1 addresses the sign-in detection issue described in [#541](https://github.com/spin311/epic-free-games-claim/issues/541); it does not guarantee that the website will accept a login. If Fab rejects sign-in or requests verification, complete the ordinary site flow or contact the store. Do not change browser security settings.

With HA reporting enabled, the existing MQTT device adds:
- `sensor.free_games_beta_fab_login`
- `sensor.free_games_beta_fab_check`
- `sensor.free_games_beta_fab_claim`

Fab disabled reports disabled; an unknown login is not a sign-out. The existing confirmed count includes games and assets; recently recorded titles are not a substitute for that count. Existing notification categories and IDs remain unchanged. Re-import the updated notification blueprint using its existing source URL and reload automations to include Fab in the three store alert categories. Old five-store report snapshots may briefly be unavailable until the updated extension publishes a fresh six-store report. No browser data migration or reinstallation is needed.

## Desktop startup and shutdown troubleshooting (beta.8)

The startup maintenance update corrects a known Debian Chromium shared-memory
probe that can receive more than one value on some container mount layouts. It
keeps the normal Debian launcher and sandbox, using the actual filesystem's
available space to retain the distribution's shared-memory fallback policy.
The original warning was observed on the Raspberry Pi, but the installed
package's exact mount output was not independently captured.

The local Ingress VNC listener remains IPv4 loopback only (5900); optional
direct VNC remains password-protected on 5901 with the configured private
network host-port mapping. Both use IPv4 explicitly. No option or default
changes, and no new network ports.

The private browser session D-Bus process starts before Chromium and stops
after it. The launcher requests a graceful browser shutdown first and logs
if it must force termination. This is intended to reduce shutdown-time
D-Bus/zygote errors and protect profile writes. A missing container system
D-Bus service or UPower message can still occur; the add-on does not provide
host power-management services or connect to the host system bus. Do not
disable the browser sandbox or change Home Assistant protections to silence
such messages. Persistent startup errors, browser exit, stale reports or
unreachable Ingress need investigation rather than suppression.

After an update, check Ingress, optional VNC, heartbeat, the extension version,
all store sign-in states and the previously observed confirmed count. Restart
only after ordinary browser use has finished and inspect both shutdown and
startup timestamps in Logs. Existing profiles and Configuration remain intact;
keep an add-on backup and use the supported restore process if needed.


## Reporting diagnostics (beta.9)

In the beta desktop, open the bundled **Free Game Claimer (HA Monitor)** popup and scroll to **Home Assistant reporting**. There is no need to find Chromium's Errors button.

- **Test reporting now** sends the same allowlisted local monitoring snapshot as the regular one-minute heartbeat. It does not check a store, claim an offer, or change authentication. If reporting is off or native permission is missing, no snapshot is sent.
- **Reporting diagnostics** shows the extension version, preference, permission, last attempt and result code, next monitoring alarm and last native acceptance. A native acceptance means the local host saved the snapshot, not that MQTT has delivered it. A missing upstream schedule does not stop the report.
- If the test fails, send the result code and time. `native_unreachable` means Chromium could not obtain a reply; `invalid_report` means the host rejected the snapshot schema; `write_failed` means it could not save the snapshot. Other failures show a fixed stage code; no raw errors are stored.
- If the test succeeds but Home Assistant remains unavailable, allow up to three minutes and check the add-on Log tab for `HA monitoring report:` and `MQTT monitoring feed:`. These log state changes rather than every polling cycle.
- Diagnostics contain only fixed result labels and timestamps, not report payloads, account details, URLs, credentials, cookies or raw exception messages. Existing monitoring still reports its normal allowlisted fields locally.

No new configuration options are required. The release keeps the existing profile and upstream extension revision. Both architecture images were built and public pulls verified before activation.


## Extension update reliability (beta.10)

Chromium uses the bundled four-part version (4.4.1.10) to distinguish this build from beta.9 even when the upstream code remains at 4.4.1. The displayed upstream version and MQTT version comparison are unchanged. The public key, extension ID, native host name, permission switch and profile path are unchanged. Future beta releases must increment the overlay revision in monitoring/prepare.py, update the build checks, and verify the image before advertising it.

The popup now records the latest automatic attempt separately from manual tests, and shows the compiled background reporting revision. If the revision differs from the popup revision or the native host reports `legacy_store_set`, reload the extension from Chromium's extensions page without removing it. Other rejection codes distinguish incompatible field/store sets, unsupported schema, invalid timestamp, count, store status or library history. No unknown data is accepted or logged.

Beta.9 live test on 30 December 2026: manual report succeeded, automatic reports were rejected approximately once a minute. Reloading the existing extension restored three consecutive reports (09:56:14, 09:57:14 and 09:58:14 GMT). A stale background worker is a plausible cause, not proven. The new versioning is intended to avoid that problem; verify a real upgrade without manually reloading.

Before installing beta.10, take a Home Assistant backup of beta including its data. After upgrade, leave the extension alone for three minutes and confirm the last report updates each minute, the background revision is 10, and game-store sessions and confirmed count remain intact. If necessary restore the beta.9 backup including data; do not uninstall and delete the profile. Rollback to a lower Chromium extension version has not been tested without a backup.


## Independent monitoring diagnostics (beta.11)

When the optional add-on MQTT reporting option is enabled, the new `sensor.free_games_beta_reporting_status` is independent of the validated extension feed:

| Status | Meaning |
|---|---|
| healthy | Fresh, validated extension snapshot available |
| missing | No validated snapshot is present; the extension may be disabled, starting, or its report may have been rejected; consult add-on logs and extension diagnostics |
| stale | Last valid snapshot is older than 180 seconds |
| invalid | Local snapshot failed validation or size limits |
| clock_skew | Snapshot timestamp is more than 15 seconds in the future |
| read_error | Snapshot could not be read |
| unavailable | MQTT state has expired or Home Assistant lost the MQTT connection |

The attributes are the validated `last_reported_at` timestamp (null when unavailable) and `freshness_limit_seconds`. The status and version metadata publish without retained state every publisher cycle and expire after 90 seconds if publishing stops. No game titles or raw errors appear in the diagnostic attributes. A live status does not prove authentication or a claim. The existing heartbeat still becomes unavailable when the feed is not fresh; all existing login/claim/notification logic is unchanged.

Installed extension version and latest published upstream release metadata remain visible while the optional MQTT publisher is running even if the extension feed is missing. The latest published upstream release can legitimately be older than the pinned upstream commit; a bundled 4.4.1 version and published release 4.4.0 do not indicate an update is required. To disable all MQTT telemetry, turn off the add-on MQTT option and restart; disabling the extension reporting switch alone still allows non-personal publisher/version diagnostics.

No additional configuration option or blueprint re-import is required. After installing, find the diagnostic sensor on the existing Free Games Beta MQTT device and verify healthy automatic reports. Do not force a failure on your live system solely to test it; synthetic tests cover stale, missing, invalid and recovery scenarios. Roll back using a pre-upgrade backup, as documented above.

## Detailed claim notifications and per-store diagnostics (beta.12)

No new configuration options. Enable **Home Assistant monitoring (MQTT)** in the add-on and **HA reporting** in the extension as before. The optional reporter now records up to 50 confirmed-path entries (title if known, source storefront, counter sequence and timestamp) locally in extension storage. It does not infer claims from the upstream Claimed/library list. Entries are not backfilled; some upstream fallback claims only increment the counter. Only bounded matching details from the continuously observed fresh-report interval are published with the confirmed count. The phone notification keeps the original count and shows up to ten labels/titles; missing, late, ambiguous or unmatched details remain count-only. The existing counter is not changed. No additional store requests are made.

The existing `sensor.free_games_beta_<store>_check` and `_claim` entities retain their normal state and gain `last_success_at` and `last_error_at` timestamp attributes. Disabled stores or unobserved times are null. These are upstream stage timestamps, not the time of each purchase. Login failure history, consecutive failures and check duration are not measured in this candidate.

In the extension popup, open **Reporting diagnostics → Prepare diagnostic report → Copy report**. If clipboard transfer through the browser desktop is unavailable on iPhone, select the report text instead. This manual report contains version, opt-in/permission state, fixed result codes, store status and timestamps only, not titles, account details, URLs or raw errors. It does not perform game claims or a new store check.

After installation, re-import the [existing notification blueprint](../home-assistant/README.md) and reload automations. Preserve the existing device selection and category toggles. Test with the next genuine claim; do not change live counters to simulate an alert.

## Persistent claim history (beta.13)

No additional configuration switch is required. With MQTT and opt-in extension reporting enabled, the beta records fresh report confirmation metadata in a private SQLite database at `/data/confirmed-claim-history.sqlite3` (included in app data backups). No network service is added. Importing history does not trigger claims or notifications. Existing upstream `confirmed_count` and the phone blueprint remain unchanged.

The new totals count **observed confirmation details only**. They are not a replacement for the original confirmed count, which includes older/unattributed claims. A new history may initially be zero, even with a larger existing counter; only recent beta.12 confirmation metadata still in the bounded extension ledger can be imported. Never import the upstream library list or infer historic titles. Unknown title entries with a known confirmed source are still counted. The database deduplicates by source, counter sequence and normalized confirmation timestamp. The current month is UTC and changes at UTC midnight; newly observed older confirmation records may increase earlier totals. The history remains local in app data even if reporting is turned off; no history is published from stale snapshots. No automatic pruning is applied; only the latest 20 entries are published to Home Assistant.

| Entity suffix | Meaning |
|---|---|
| `history_status` | ready, legacy_report (no detail field), or storage_error. Feed-dependent. |
| `history_total` | Number of recorded confirmation entries, with stores, recent, tracking_started_at and first_recorded_at attributes. |
| `history_month` | UTC calendar-month recorded count, with stores, month and timezone attributes. |

Entity prefix is `sensor.free_games_beta_`. Store totals include Fab separately; non-Fab entries can include offers and assets as well as games. If history storage fails, new history values are unknown, but existing heartbeat and claim reporting continue. Keep backups; do not delete the database to troubleshoot. No remote or raw exception reporting.

## Extension upgrade recovery (beta.14)

**Refresh extension after updates** (`refresh_extension_on_update`, default on) checks the existing extension when the bundled version changes. Chromium's bundled service worker script URL now includes the overlay revision (same directory, key, extension ID and browser profile). The add-on records the observed bundled version in its own app data and opens a local extension-owned upgrade-check tab on a version change, including the first run of this feature. It waits up to about eight seconds for a fresh marker from the current background worker. If the marker is missing or outdated, it requests Chromium's standard extension reload at most once for the version during the normal startup path. The storage guard is written before reload. A successful current marker skips the reload. A stored in-progress claim marker also prevents automatic reload; it may be stale, so check manually rather than interrupt a possible claim. An unavailable marker/storage or inaccessible startup page can require manual intervention. This is a startup-only recovery, not a continuous brownout or network watchdog; it does not restart the browser, open store pages, modify store authentication or remove profile data. The tab can be closed. Disable the option and restart to skip future automatic checks. A normal same-version restart does not open a new upgrade-check tab.

In the popup, **Reporting diagnostics → Refresh extension (keep profile)** requests the same normal extension reload on demand. Wait for the next automatic report; a manual test alone is not proof of current background code.

The new `sensor.free_games_beta_worker_status` reports `current`, `outdated`, `legacy_report` (missing revision fields), or `unknown` (manual report without fresh background evidence). It uses the existing feed availability; attributes are `expected_revision`, `background_revision`, and `report_source`. Older workers may still publish valid basic reports, but the worker status reveals missing revision fields. A manual snapshot derives the background revision only from a recent independent background diagnostic, never the popup's own revision. No new endpoint or remote debugging port is opened.

For a new optional phone warning, re-import the existing notification blueprint and create one automation for **Extension background needs attention** if desired. Keep all existing categories and selections. The warning waits two minutes for an outdated/legacy/unknown report. Do not remove or reinstall the extension to troubleshoot. Profile preservation and automatic upgrade recovery require live acceptance after release.

## Recorded upgrade decision (beta.15)

In Reporting diagnostics, the **Upgrade check** entry includes the last observed decision for this bundled version. If it says **Refresh requested**, that means the guard was stored before requesting a reload; it does not prove Chromium performed the reload. Confirm successful recovery with the independently reported Background revision and a fresh accepted report. A previously requested refresh or error is preserved if the page reopens. **Not recorded for this version** can mean the automatic check was disabled or the upgrade page/storage was unavailable; monitoring can still be healthy.

The existing Home Assistant worker-status entity gains attributes `upgrade_result` (already_current, refresh_requested, already_attempted, claim_in_progress, error, or null), `upgrade_checked_at` and `upgrade_bundle`. They require fresh opt-in reporting and a matching bundle. Existing notifications, options, entities and the one-time reload guard are unchanged. No blueprint re-import is necessary. Diagnostics contain only the fixed upgrade outcome, bundle version and UTC timestamp, not credentials, account data or raw errors.

## Claim-run activity (beta.16)

The new MQTT entity `sensor.free_games_beta_run_activity` shows **running**, **idle**, **uncertain** (e.g. a stored claim flag with no active worker run), or **unknown** when a fresh current background report is missing or incompatible. It is unavailable when the existing monitoring feed is offline.

Attributes: `active_stores` (the currently observed store processing paths; Epic and another store can overlap), `observed_stores` (stores with an upstream check result observed in the active run, not proof of success), `batch_store`, `batch_current`, `batch_total` (the existing upstream multi-tab claim batch when known), and `reported_at`. Progress counts claim tabs/positions, not confirmed titles, and some single-tab operations have no batch counter. Individual store processing may be too short for the approximately 15-second MQTT sampling interval; data may be briefly unknown after a manual reporting test until the next background report. Idle does not prove all previously opened claim tabs have finished. Keep using the existing confirmed count, per-store login/check/claim states and confirmation history for actual results.

Reporting changes are local, coalesced and optional. They do not change claim logic, store requests, scheduling or profile settings. No new configuration or notification blueprint import is required. Lovelace may optionally use this sensor after live validation.

## Scheduled check notifications (beta.17)

Optional opt-in reporting observes existing upstream **scheduled** run entry/exit (not manual Claim now). The last recorded start and finish are stored privately in extension storage, even when a run starts and finishes between MQTT samples. If the worker stops mid-run, there is no synthetic completion; the latest finished record can be from an earlier run. A finish indicates the background function returned or ended with an error, not that every claim tab has closed. Reports include only a bounded allowlist: timestamps, last observed check result per store, and up to ten titles/stores from confirmation metadata observed within the run's time window (up to 50 recorded details). This is not exact attribution to a particular scheduled run; subsequent claims remain covered by the original confirmed-claims notification. Store check OK is not proof of owning a game.

Two new MQTT entities: `sensor.free_games_beta_scheduled_run_started` and `sensor.free_games_beta_scheduled_run_finished`. Their states are the latest UTC event timestamp, `not_recorded` if none yet, or `unknown` for older reporting. Finish attributes include `started_at`, `ended_at`, `status`, `observed_claims`, `stores`, and `claims`. Both respect feed availability. Opt-in reporting remains required; the old notification categories and settings are preserved.

Re-import the existing notification blueprint if you want the **Scheduled check started** or **Scheduled check finished (summary)** categories, then create one automation per desired category and select your iPhone. You may turn off the old plain **Check completed** automation to avoid receiving both completion alerts. No existing automation needs deletion or recreation. The new alert guards skip duplicate timestamps, stale events and restoration from an unavailable/unknown sensor. Offline events can be missed intentionally rather than replayed. Only the latest start and finish are retained, rather than a delivery queue. See Home Assistant README for instructions.

## Daily/weekly statistics and scheduled-run history (beta.18)

New MQTT sensors: `sensor.free_games_beta_history_day` and `sensor.free_games_beta_history_week` count confirmation metadata actually recorded in the existing private claim database. Each exposes a six-store `stores` breakdown and period dates. Today uses UTC midnight; week uses Monday 00:00 UTC through the following Monday, not a rolling seven-day window. The existing month/total sensors and upstream confirmed count keep their meanings. Historical claims without observed confirmation details cannot be reconstructed from library ownership. The original SQLite schema is unchanged.

A separate private `/data/scheduled-run-history.sqlite3` database stores observed scheduled-run starts/finishes from Beta.17 telemetry, deduplicated by start timestamp. A previously observed start-only record is updated when its real finish arrives; a short run may first be recorded from its finish. A start-only record means no matching finish was observed, not proof a run failed or is still active. The latest retained start/finish may be imported from recent Beta.17 telemetry, but earlier missing runs cannot be reconstructed. No titles are duplicated in the run database.

`sensor.free_games_beta_run_history_total` exposes total recorded runs with `counts` (total, start_only, finished, ended_with_error), UTC `periods` (day/week/month by run start date), `recent` (up to 20 summaries including observed claim-detail count and store outcomes), and `tracking_started_at`. `sensor.free_games_beta_run_history_status` is ready, legacy_report, or storage_error. Finished means the scheduled worker function returned, not that every asynchronous claim completed. History failure is isolated from the separate claim database and monitoring feed. Both databases reside in persistent add-on data and are included in add-on data backups. Existing configuration and notification blueprint are unchanged; no re-import required.


## Schedule and store reliability (beta.19)

With MQTT and extension reporting enabled, `sensor.free_games_beta_schedule_status` shows waiting, due, overdue (at least 30 minutes past the reported next alarm), awaiting_schedule (a check timestamp has already covered the alarm), running, running_long (an observed scheduled start without a matching finish and current running state for at least one hour), no_alarm_reported, no_enabled_stores, or unknown. The next alarm may be an upstream retry rather than the regular schedule; missing alarm does not prove claiming is disabled, and a rescheduled alarm, offline feed or unobserved run may hide a missed check. This is read-only diagnostic information, never an automatic retry or a change to the upstream schedule. Attributes include the reported next/last check, report timestamp, elapsed overdue minutes and thresholds. Stale or missing feed makes the sensor unavailable.

Six `sensor.free_games_beta_<store>_reliability` entities show no_data, ready, attention, disabled or unknown. Each includes recorded observations, OK, not-free and attention counts over the last 30 days (by UTC run end), last result and timestamp, consecutive attention results, and OK percentage among OK + attention outcomes. Two consecutive explicit attention outcomes trigger attention; an OK or not-free outcome resets that streak. Missing outcomes or start-only runs do not count as errors or successes. The statistics are observational, not the actual service uptime or claim success rate. They share the existing run database without a schema migration; unsupported/storage-error reports show unknown. Existing claim total history now includes latest_by_store (title and recorded_at, or null) for each store. No historical details are fabricated.

Optional **Reported check alarm overdue**, **Scheduled run taking too long**, and **Repeated store problems** iPhone alerts use the same blueprint, each independently enabled. Re-import the blueprint from the documented source only to add new categories, then create new automations; existing automations need not be removed. Alerts use stable state transitions for two minutes and suppress initial unknown/unavailable/disabled transitions. Check the desktop manually when alerted; no forced claims or login workarounds.


## Consolidated health (beta.20)

`sensor.free_games_beta_health_summary` shows healthy, attention, incomplete, no_enabled_stores or feed_unavailable. Attributes: feed, worker, schedule, claim_history, run_history, stores (enabled/disabled and grouped login/check/claim outcomes), reasons (fixed diagnostic codes). Enabled stores with no recorded claim are not treated as failing; unknown login/check or incomplete history/schedule evidence is not healthy. A missing/stale/rejected feed clears store and related diagnostic details, leaving only the feed reason. The sensor is independent of extension availability, but still expires after 90 seconds if the MQTT publisher stops. It cannot prove that every store claim succeeds. No credentials, raw errors or titles in this summary.

Optional **Local statistics storage error** notification waits two minutes and can alert on a storage failure even after startup; **No next-check alarm reported** waits ten minutes after moving from a known state to no_alarm_reported. Absence of an alarm is not proof that automatic checks are disabled. Re-import the existing blueprint only to add these categories, create separate automations for each, and toggle them individually. No automatic restart or transaction is initiated. Existing automations and add-on configuration remain unchanged.


## Upstream 4.4.2 compatibility (beta.21)

The exact bundled upstream source is [a20f58e01d645cdda9babecbbba8e9b0a0c28664](https://github.com/spin311/epic-free-games-claim/commit/a20f58e01d645cdda9babecbbba8e9b0a0c28664) (package version 4.4.2). This is a pinned source revision, not a claim that 4.4.2 is available in the extension store. The upstream manifest now conditionally declares optional notifications for non-Safari browsers; the reporting overlay preserves that condition and adds nativeMessaging as optional. The add-on still builds Chromium only, not an iOS Safari extension. Native compilation and manifest checks validate version 4.4.2.21 and preserve the extension identity; existing profile, options and databases are not migrated or deleted. Back up before updating and verify sign-in, worker and real scheduled check. Roll back using the beta.20 backup if the new upstream changes cause trouble; do not remove the extension or clear its profile. Upstream store behavior and logins cannot be verified by offline CI. The release workflow validates the expected upstream version and optional reporting permission.


## Upstream maintenance (beta.22)

The reviewed source version, full commit and overlay revision are maintained in `monitoring/upstream-lock.json`; see [upstream update guide](../UPSTREAM_UPDATES.md). Source/package mismatch, unsupported overlay contracts, altered extension identity, non-optional native messaging, missing assets or mismatched release revision fail validation. No arbitrary upstream source is downloaded at runtime. The existing extension version sensor has expected source provenance attributes, independent of the reporting feed; these do not certify an account login or actual store transaction. Beta.22 continues to bundle upstream 4.4.2. No settings or translations change because there are no new user-facing options.

## Upstream compatibility review (beta.23)

GitHub Actions runs independent pinned-source and current upstream source checks on beta monitoring changes. The checks are read-only and require no Home Assistant credentials. A different source commit always needs maintainer review, even if version and anchors match. No new configuration option or dashboard entity; the installed browser never downloads this candidate automatically. See [review guide](../UPSTREAM_UPDATES.md).

## Source and recovery diagnostics (beta.24)

With MQTT enabled, `sensor.free_games_beta_upstream_source_status` is current when the public default-branch SHA matches the lock, review_required for a different SHA, and unknown after a failed lookup. Successful checks run every six hours and failed ones retry after 15 minutes; latest_source_commit is null on failure, last_successful_source_commit is cached for this reporter process, and last_attempt_at records the attempt. The published extension version sensor still tracks releases separately. No code installation or claiming changes. `sensor.free_games_beta_local_storage_status` is ready, low_space (below 512 MiB free), profile_missing or unknown; its attributes are presence-only and free-space metadata, not a guarantee of backup or recovery. See [backup/recovery](../RECOVERY.md) and [upstream maintenance](../UPSTREAM_UPDATES.md). Both sensors are diagnostic and independent of the extension feed. No new settings or profile changes.

## Startup reliability and recovery (beta.25)

`verbose_vnc_logs` (default false): use x11vnc quiet mode to reduce routine messages. Enable detailed VNC logs and restart the add-on if troubleshooting a connection. Process exit remains visible; normal Chromium errors are not filtered. The add-on supplies explicit fontconfig configuration paths and a missing Openbox menu fallback, without exposing the host system bus, providing host power services or weakening the Chromium sandbox. Container system D-Bus/UPower and Xvfb DPMS messages may remain. The original worker startup warning has not been conclusively diagnosed; the one-time extension upgrade check now waits up to 30 seconds (rather than eight) before considering its guarded refresh. It still skips a marked claim in progress and never clears credentials. Startup logs distinguish current background revision from manual, stale or outdated snapshots. The optional MQTT reporter is restarted only when its process exits or cannot spawn, with up to three attempts per add-on start after 30, 60 and 120 seconds. If exhausted, inspect logs and restart the add-on manually at a safe time. Network reconnect inside the reporter remains unchanged. No Chromium or claiming restart is attempted; no database repair, backup or profile migration is automatic. The Ingress desktop health view includes optional process state and recovery attempts. See [recovery guide](../RECOVERY.md).

## Current-start snapshot guard (beta.26 candidate; not released)

A native snapshot from before the current Chromium process launch is not republished to Ingress or MQTT during restart, even when its timestamp is within three minutes. The private persisted snapshot stays untouched. The add-on waits for an observed current-start report; reporting may temporarily show missing/unavailable until then. No forced worker reload, new claim, history reset or login change; normal freshness/clock checks still apply. If the host clock moves backward, wait for a valid current-start timestamp and check host time before troubleshooting.

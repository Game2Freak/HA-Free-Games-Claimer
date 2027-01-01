# Validation record

Local checks: Python source parsing, all YAML documents parsed, consistent
architecture metadata, Ingress access policy, profile configuration, and
identical GPL license copies. Four unit tests passed.

Not tested locally: image build, native Chromium startup, container sandbox
compatibility, Ingress WebSocket connection on a real Supervisor, profile
persistence across real container restarts, Chrome Web Store installation, and
store-specific authentication or claims. No Docker runtime is available in the
authoring environment. GitHub Actions includes native builds and component
checks but does not run a live Home Assistant Supervisor or authenticate to stores.

## First-device acceptance test

1. Build and start with default Home Assistant protection settings.
2. Confirm all services remain running; open Ingress from a trusted admin account.
3. Check Chromium navigation and desktop input; install the extension manually if
   desired and read its permissions.
4. Create a harmless browser bookmark, stop the add-on, start it and check the
   bookmark persists.
5. Verify no direct VNC/WebSocket port is exposed.
6. Review extension permissions, list-only mode and store terms before using it.
7. If Chromium cannot initialize its sandbox, stop and report the log; do not
   disable the sandbox or loosen host security.
Ingress URL generation also passed in a stubbed browser DOM.

## Beta.6 release and device verification (29–30 December 2026)

- [Native AMD64 and ARM64 beta validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52616548500) passed.
- [Image publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52617755333) and [anonymous native pulls](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52618177097) passed.
- Live Raspberry Pi 4: beta.6 installed, extension 4.4.0/current, heartbeat healthy, five stores reported signed in. After a scheduled check the confirmed count increased from 2 to 3; the claim and check-completed notifications triggered. Push receipt is not independently verified.

## Beta.7 release acceptance (30 December 2026)

- Kept the original beta.6 config version during candidate validation and release staging.
- Local translation coverage, documentation tests, status-wording tests and JavaScript syntax checks passed. No upstream or MQTT schema changes.
- [Native beta builds](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52644821939), [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52644821885), [image publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52645035657) and [both anonymous image pulls](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52645431344) passed. Home Assistant Configuration display and profile persistence must still be verified on the installed beta.7. Follow RELEASE_CHECKLIST.md.

## Beta.8 desktop maintenance candidate (30 December 2026)

- Local Python compilation and three targeted regression tests passed: shared-memory shell probe, direct-VNC flags and graceful shutdown ordering.
- The local sandbox denied D-Bus socket creation; actual D-Bus readiness and IPv4/IPv6 VNC socket checks are queued for native CI. Docker is not available locally.
- Both native image builds, runtime verification, immutable image publication, anonymous architecture pulls, and Raspberry Pi acceptance remain required before activating 0.2.0-beta.8 in config.yaml.
- Beta.7 baseline: device heartbeat healthy, extension 4.4.0/current, five stores reported signed in, confirmed count 3. User confirmed the Configuration page looked good.
- Initial native builds and desktop regression steps passed, but the VNC runtime step timed out on both architectures ([run](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52647265838)); this is not a passing VNC validation. The revised test uses explicit Xvfb, unbuffered output and bounded process/time limits.
- Beta.8 Fab follow-up: pin upstream 4.4.1; locally verified overlay anchors against fetched source files from the exact commit, synthetic snapshot/native validation, presentation/blueprint tests, four pure reporter tests (local MQTT import stub, no broker), and Python syntax. Live Fab sign-in and notifications are not yet verified. The schema still uses version 1 with six explicit store rows; old five-row reports expire until the new extension publishes. Retain existing IDs and confirmed counter, add three Fab sensors. Native build, VNC smoke, public image and device checks required.

- Fab candidate first native run: builds, static checks and image contents passed; both VNC smoke checks found an unexpected IPv6 listener. Explicitly disable the library-level IPv6 port and repeat the same smoke test before release.

## Beta.8 release gates passed (30 December 2026)

- [Repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52703665070) and [native ARM64/AMD64 image validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52703665001) passed, including private VNC listeners, authentication types, extension manifest 4.4.1, and MQTT unit tests. The explicit library IPv6 port disable resolved the prior socket assertion on both architectures.
- [Image publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52703922115) and [anonymous native pulls](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52704305387) passed. Config version activated only afterwards.
- Pi acceptance pending: actual Fab sign-in, all existing store sessions, fresh six-store report, retained confirmed count, Ingress/VNC and phone notification delivery. Re-import existing notification blueprint to add Fab triggers. Stable unchanged.


## Beta.9 diagnostic release (30 December 2026)

- Beta.8 was installed but the monitoring feed became unavailable even after the opt-in switch was toggled. MQTT connected; the precise failure stage was not established.
- Local: synthetic report and schema validation, reporting result scenarios (including disabled consent, missing permission, rejected acknowledgement and thrown errors), native frame/acknowledgement tests, overlay compatibility anchors and Python syntax checks passed.
- Existing desktop regression tests: three passed; actual D-Bus socket creation was blocked by the authoring environment. Native AMD64/ARM64 build, real Chromium popup, real native messaging, MQTT recovery, and persistent profile on the Raspberry Pi still require verification.
- Initial CI TypeScript native-message parameter mismatch was corrected. Both corrected native builds, static checks, desktop regression tests and VNC verification passed (PR #5; beta validation run 52722720678, repository validation run 52722720600). Versioned image publication run 52722968735 and anonymous AMD64/ARM64 image pull run 52723384938 passed before configuration activation. Live Raspberry Pi diagnostics and MQTT feed recovery remain awaiting testing. Stable remains untouched.


## Beta.10 upgrade reliability candidate (30 December 2026)

Beta.9 live acceptance: Home Assistant received the manual test at 09:51:09 GMT, but automatic snapshots were rejected once a minute. A manual extension reload (no removal/data clearing) restored automatic reports at 09:56:14, 09:57:14 and 09:58:14; confirmed count remained 3. No further rejection was observed in the test window. A stale background worker is a hypothesis, not a proven root cause.

Local packaging tests verify that versioning changes only the Chromium version/name fields and preserves the public key, background manifest and permissions. Native diagnostic tests distinguish legacy five-store reports and invalid schema, fields, timestamps and counts. Synthetic snapshot, diagnostic tests and overlay compatibility anchors passed. Python syntax checks passed. MQTT tests require paho-mqtt and will run in the images. Live upgrade, authentication persistence and rollback remain unverified; verify on the Raspberry Pi using a backup and no manual reload.

CI: beta image validation run 52726980009 and repository validation run 52726979935 passed on native AMD64/ARM64. Versioned release workflow 52727289279 passed, including the version-to-overlay revision check; anonymous pulls run 52727692913 passed on both architectures. Beta.10 images are published and add-on config activated on user approval; user plans to back up before updating (auto-update was enabled at last check). Live upgrade and rollback remain untested.

### Beta.10 live upgrade observation — 30 December 2026

User reported the update was working. Home Assistant confirmed installed beta.10, stable 0.1.4 unchanged, upstream version sensor 4.4.1, and confirmed count 3. Chromium started at 10:23:24 GMT; the add-on reported a fresh snapshot at 10:23:25 and MQTT reported online at 10:23:27. At 10:37:03, the heartbeat was healthy and last_report was 10:36:14. No monitoring rejection was recorded in the queried startup-to-observation log window. Epic, Steam, GOG, IndieGala and Prime reported signed_in; Fab remained unknown. This supports successful recovery on the actual Raspberry Pi; absence of manual reload was not independently verified. Longer soak testing, actual new claims, Fab authentication, and backup rollback remain outstanding. No promotion to stable yet.


## Beta.11 independent diagnostics candidate (30 December 2026)

Beta.10 remained healthy at 10:40 GMT, confirmed count 3 and reported upstream 4.4.1. Upstream repository package version is 4.4.1; Home Assistant's latest published upstream release sensor reports 4.4.0. Do not treat the difference as an update or change the pinned upstream revision.

New synthetic MQTT publishing tests cover missing, stale, oversized, malformed, future-timestamp and readable fresh snapshots, including independent version metadata and no publishing of rejected store data. Existing availability/discovery IDs and notification triggers remain unchanged. Local tests used a stub Paho import and mocked publication (Paho not installed locally); native image CI must also run the tests with real Paho installed. Native images and public pulls must pass before activation. Leave beta.10 installed for the planned soak test; do not advertise beta.11 until user requests activation. Live upgrade/rollback and next automatic claim remain outstanding.

CI: native beta image workflow 52733357210 and repository validation workflow 52733357213 passed both architectures. Full image tests ran with Paho installed. Versioned publication run 52733581639 and anonymous download run 52734027753 both passed. Beta.11 was activated after the user requested testing on 30 December 2026; the pre-activation beta.10 check at 10:54:40 GMT showed healthy reporting, count 3, and automatic updates disabled. The shorter beta.10 soak was accepted by the user. Live beta.11 validation remains pending. No dashboard or notification configuration changed.

### Beta.11 live upgrade observation — 30 December 2026

Home Assistant confirmed installed 0.2.0-beta.11 and stable 0.1.4 unchanged. Chromium started at 10:57:45 GMT, fresh snapshot was reported at 10:57:46 and MQTT online at 10:57:47. The new sensor.free_games_beta_reporting_status was discovered and healthy; its last_reported_at attribute advanced from 10:57:50.989Z to 10:58:51.082Z, freshness_limit_seconds 180. Existing heartbeat stayed healthy and confirmed count remained 3; version sensors reported 4.4.1 installed, 4.4.0 latest published, current update status. Epic, Steam, GOG, IndieGala and Prime reported signed_in, Fab unknown. No monitoring rejections observed; known Chromium system D-Bus/UPower startup warnings remain. No deliberately induced live outage; independent metadata behavior during failure covered by synthetic tests only. Long soak, genuine upcoming claim, Fab auth, backup rollback and stable promotion remain outstanding.

## Beta.12 confirmation detail candidate (30 December 2026)

Beta.11 live follow-up: fresh reporting and heartbeat remained healthy, all six store logins reported signed in, confirmed counter advanced from 3 to 7, and the user confirmed receipt of Companion app notifications. No stable promotion yet.

Beta.12 implements confirmation-only metadata, bounded matching against fresh count transitions, detailed blueprint messages with a count-only fallback, stage success/error timestamps and manual copyable diagnostics. Source overlay compatibility anchors verified against the pinned upstream checkout. Local Node snapshot and diagnostic tests, Python native validation, version packaging, seven MQTT reporter unit tests (mocked publishing and local Paho import stub), and presentation checks passed. The Home Assistant template renderer tested synthetic grouped claims across stores, unnamed title, partial details and mismatched/missing metadata; no push was sent and no HA settings changed. No Docker runtime or full TypeScript upstream compilation is available locally. Native CI, public publication/download, actual Raspberry Pi upgrade, copy UI, and a genuine detailed phone notification remain pending. No deliberate outage or rollback tested. Candidate does not measure login history, consecutive failures or check durations.

Desktop regression: three local tests passed; the real D-Bus session test was blocked by the sandbox's refusal to open its socket. Native image CI remains mandatory.

### Beta.12 release gates passed (30 December 2026)

PR #9 merged after native AMD64/ARM64 [beta image validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52802561737) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52802561610) passed, including real D-Bus startup, VNC smoke, TypeScript bundle build and reporter tests with Paho present. [Immutable publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52802855194) and [anonymous native downloads](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52803304929) passed. Pre-activation live beta.11 healthy, confirmed count 7, auto updates off, stable 0.1.4. Activate beta.12 in config.yaml only after both downloads. User should back up data, update manually, re-import the existing blueprint (preserve phone and switches), and verify profile, fresh reports, store timestamps and next genuine detailed notification. No live beta.12 upgrade or detailed push yet. No stable promotion.

### Beta.12 live upgrade observation — 30 December 2026

User confirmed installation. Home Assistant reports beta.12 installed, stable 0.1.4 unchanged, automatic updates off. Chromium started at 17:35:47 GMT after orderly shutdown; fresh snapshot 17:35:47, MQTT online 17:35:49. At 17:40:15 reporting status and heartbeat healthy (heartbeat observed at 17:39), last report advanced from 17:38:52 to 17:39:52, confirmed count preserved at 7. All six store logins signed in, all six check states ok, and per-store success/error attributes discovered; no stage error timestamps reported. Confirmed count attributes discovered with empty detail batch, as expected with no new count increase. Existing Chromium system D-Bus/UPower startup warnings remain; no monitoring rejection observed in queried window. Existing HA claim automation enabled; installed blueprint still lacks new detail template, so re-import/reload remains pending. Genuine detailed push delivery, copyable popup report, longer soak and rollback remain unverified. No stable promotion.

### Beta.12 blueprint follow-up

User re-imported the blueprint. Home Assistant readback confirmed the detailed Beta.12 template and all nine existing notification automations enabled. Next genuine title/store notification still awaiting testing.

## Beta.13 history candidate (30 December 2026)

User requested preparation of the next update, with installation deferred until after the planned 18:05 check. Beta.12 config version remains advertised. Beta.13 adds private persistent observed confirmation history, monthly/store totals and bounded recent entries, without changing the original count, upstream collection, or phone blueprint. Local 11 reporter/history tests passed (actual SQLite database, simulated MQTT and stub Paho import), including reopened DB, deduplication, count reset, month rollover, legacy/missing feed, unsupported schema, bounded MQTT list and storage failure isolation. Local Node snapshot, native validation, manifest and compatibility-anchor tests passed. Native builds required; no public release/activation yet. Actual history from earlier versions is incomplete by design and the next genuine phone notification remains pending. No stable changes.

### Beta.13 release gates passed (30 December 2026)

User explicitly approved publication while manual updates are enabled (automatic updates off), intending to leave Beta.12 until after the scheduled check. PR #10 merged after [native beta validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52806328301) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52806328278) passed. [Immutable release publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52807575259) and [anonymous native downloads](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52807943339) passed both architectures. Pre-release live Beta.12 healthy, count 7 and auto updates off, stable unchanged. Activate config only now; no installation initiated. Live device history discovery, persistence, notification behaviour and profile preservation still require testing. No new blueprint import required. The history covers observed confirmations only, not all earlier claims.

### Beta.13 initial live upgrade — 30 December 2026

User confirmed installation. Home Assistant reports stable 0.1.4 and beta.13 installed. At 18:22:53 heartbeat/reporting healthy, last report 18:22:17, confirmed count preserved at 7, all six store logins signed in and checks ok. Native fresh snapshot at 18:21:12 and MQTT online at 18:21:14. New history sensors discovered; SQLite tracking started 18:21:14, month and total 0 (no backfill of older claims). Unexpected history status `legacy_report` indicates the fresh snapshot lacks the optional confirmedClaims field although the current overlay source emits it even when empty. Existing reporting deliberately accepts older snapshots. A stale worker/bundle is a possibility, not established; inspect extension popup bundled version/revision and the automatic diagnostic result, then reload existing extension without removal if needed. No new claim metadata, history persistence across restart, or detailed push delivery yet verified. User notified; no stable changes.

### Beta.13 background revision mismatch

User supplied a screenshot showing bundled version 4.4.1.13, popup reporting revision 13, but last automatic attempt at 18:24:17 GMT was accepted with background revision 10. This confirms a background reporting revision mismatch, explaining the missing confirmation field; the underlying Chromium persistence/update cause is still not proven. Manual reload of the existing extension (without removal or clearing its profile) requested; subsequent automatic report and history status must be verified. Future beta work should investigate safe stale-worker detection/recovery without touching authentication/profile data.

### Beta.13 worker recovery observation

User confirmed manual reload without removal. Home Assistant then reported history `ready`, heartbeat and reporting healthy, all six logins signed in, original counter 7, history total 0 as expected without observed new claims. The last report advanced from 18:26:42 to 18:27:43 GMT, with status remaining ready. This validates resumed confirmation-field reporting after reload; the exact background revision after reload was not independently read, and automatic upgrade recovery, genuine claim detail/notification and history persistence on device remain pending. Next check reported 31 December 06:26:42 GMT. Prior background mismatch supports prioritising safe upgrade recovery in Beta.14.

## Beta.14 worker recovery candidate

User requested automatic refresh following upgrades. Implemented revision-specific worker URL with unchanged public key/extension ID, a local one-time startup upgrade-check tab and opt-out configuration, local readiness marker and persistent reload guard, manual refresh button, optional validated worker revision/source metadata, diagnostic MQTT state and optional alert category. Beta.13 display version is held during candidate validation. Local manifest/package, native report, JS guarded refresh, MQTT/history tests and upstream anchors passed. The automatic check is conditional rather than a forced reload when the current worker is already ready. It does not clear browser profile data or add any ports. Actual Chromium startup tab, upgrade from the Pi's persistent profile, worker registration refresh, notification delivery and automatic recovery remain unverified until live testing. Existing legacy reports still accepted. Native validation and immutable publication/public downloads required before activation.

A stored upstream in-progress claim flag also blocks the automatic reload (including potentially stale flags); user intervention may be needed. Local desktop tests passed except the known workspace D-Bus socket restriction; native CI must run the real bus test.

### Beta.14 release — 30 December 2026

PR #11 merged into beta-integration after successful [native image CI](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52817116591) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52817116589), including ARM64 and AMD64. [Release workflow](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52817895524) passed synthetic upgrade guard tests, built both native release images and published the immutable multi-architecture version tag. [Anonymous public pulls](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52818305712) succeeded for both Linux architectures, verifying image labels, Chromium and nginx. Add-on metadata now advertises 0.2.0-beta.14. Previous beta.13 image remains available; stable 0.1.4 unchanged. Prior live read showed installed beta.13, healthy heartbeat, confirmed count 7, history ready. Live upgrade from the existing Pi profile, automatic refresh and preserved authentication remain awaiting user installation and verification; no automatic installation performed.

### Beta.14 initial live upgrade — 30 December 2026

User confirmed installation. Home Assistant shows 0.2.0-beta.14 installed and latest; stable 0.1.4 unchanged. At 19:00:47 GMT the add-on logged opening the one-time local extension upgrade check; MQTT reconnected at 19:00:49. The 19:00:53 report showed worker status current, expected and background revision both 14, source background. Heartbeat and reporting healthy; all six store logins signed in and store checks ok, count preserved at 7, history ready with no newly recorded claims. The successful upgrade is observed; whether the guard actually invoked runtime.reload or the new worker started cleanly is not independently confirmed. Chromium emitted system-D-Bus and transient GPU warnings, without observed reporting failure. Await sustained reporting, the next scheduled check (31 December 06:26:42 GMT), and genuine new claim/notification evidence. No later release or stable change made.

## Beta.15 upgrade outcome candidate — 30 December 2026

Follow-up live Beta.14 report at 19:02:42 GMT remained healthy, history ready, worker current and count 7. User requested next beta. Candidate records the decision of the existing local upgrade check, preserves a reload request or error across page reopening, filters stale bundle records, and carries allowlisted optional metadata through popup, diagnostic export, native report and existing worker MQTT attributes. No new configuration or notification category, profile changes or upstream claim logic changes. Local upgrade/diagnostic JS, synthetic snapshot/native validation, manifest, presentation, upstream compatibility, and 12 simulated reporter/history tests passed (Paho stub; no real broker); desktop tests passed except known local D-Bus socket restriction. Native image CI and real Pi upgrade confirmation pending. Beta.14 remains advertised and installed; stable unchanged. Genuine scheduled claim and phone notification evidence remains pending.

### Beta.15 release — 30 December 2026

PR #12 merged after [native beta validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52819907430) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52819907535) succeeded on ARM64 and AMD64, including real session bus, VNC and synthetic upgrade tests. [Release publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52820697821) succeeded with an immutable multi-architecture manifest, and [anonymous downloads](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52821139234) verified both architectures. App metadata activated at 0.2.0-beta.15 only after public pulls passed. Before activation installed beta.14 reported healthy heartbeat, current worker and 7 confirmed claims; auto-updates disabled. Previous images and stable 0.1.4 unchanged. Live upgrade outcome and genuine scheduled claim/notification tests remain pending. No installation initiated.

### Beta.15 initial live upgrade — 30 December 2026

Installed 0.2.0-beta.15; Home Assistant report at 19:23:24 GMT shows healthy heartbeat/reporting, worker current (expected/background both 15, background source), all six store logins signed in, confirmed count 7, history ready, auto-updates off. Startup log at 19:22:19 GMT confirms opening one-time local upgrade check, but upgrade_result, upgrade_checked_at and upgrade_bundle are null, so the page decision and actual reload are not proven. Do not interpret missing outcome as a failed worker or successful reload. Next reported check 31 December 07:22:24 GMT. Real claim notification/history evidence remains pending. User requested next beta, prioritise observational run visibility without store/claim changes.

## Beta.16 claim-run activity candidate — 30 December 2026

After Beta.15 installation, user requested continued progress. Added observational run activity with live worker state (rather than treating persistent isClaiming as proof), active store processing via bounded try/finally observation around existing runStoreCheck, GOG and Prime paths, observed result-store IDs and existing batch position. Coalesced local reporting on activity changes; optional native report field and new MQTT sensor, existing IDs/claim counters/blueprint/options unchanged. No extra store requests or authentication changes. Synthetic JS snapshot/activity/diagnostic/upgrade, Python native validation, manifest, 13 simulated reporter/history tests (Paho stub, no live broker), and upstream compatibility anchors passed. Native CI and live Pi activity remain pending; short operations may be missed and idle does not prove all previously opened tabs completed. Beta.15 stays advertised until validated/publicly released; stable unchanged. Beta.15 upgrade decision remains unverified despite current revision.

### Beta.16 release — 30 December 2026

PR #13 merged following [native beta validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52823605253) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52823605222) on ARM64 and AMD64. [Immutable release publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52823923939) and [anonymous public downloads](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52824390271) passed both architectures. Activate app config 0.2.0-beta.16 only after successful pull checks. Installed Beta.15 had current worker revision and preserved count 7, but blank upgrade outcome. Actual run activity, genuine confirmation and notification tests still pending on Pi; short checks may not appear in MQTT snapshots. No installation initiated; stable 0.1.4 unchanged. Existing notifications and options unchanged.

### Beta.16 initial live upgrade — 30 December 2026

User confirmed installation. Live Home Assistant report at 19:37:21 GMT: beta.16 installed, stable 0.1.4 unchanged, heartbeat/reporting healthy, worker current with expected/background revision 16 and background source, original count 7, history ready, six store logins signed in. New run activity entity discovered with idle state, empty active/observed lists, null batch fields and current report timestamp. Confirms discovery and idle observation, not a live running-store or batch test. Upgrade outcome attributes still null (automatic page decision remains unverified). Next check reported 31 December 07:37:21 GMT. Genuine claim confirmation/detail and notification evidence, run activity during actual check, and persistent history across a new observed confirmation remain pending. No live changes made.

## Beta.17 scheduled-run notifications candidate — 30 December 2026

Beta.16 still healthy at 19:38:22 GMT, worker current, idle, original count 7. User requested continued development. Beta.17 observes existing scheduled getFreeGamesList entry/exit with a queued, opt-in, bounded private start/finish record. Does not await diagnostic writes from upstream, initiate transactions, or represent stopped runs as finished. Latest per-store result and confirmation metadata during the time window (not exact attribution) feed separate durable timestamp sensors and two optional blueprint categories. Legacy/manual outcome compatibility, same IDs/options and old categories; no live notification automations changed. Local JS run lifecycle, fast completion, duplicate end, storage failure, disabled/manual runs, interrupted start, synthetic native validation, manifest, presentation and 14 simulated reporter/history tests (Paho stub) passed. Home Assistant template render at 19:42 verified fresh/duplicate/stale/unavailable guards and a synthetic store/title summary; no notification sent. Native CI, real scheduled run and genuine phone delivery pending. Beta.16 remains advertised pending release gates; stable unchanged.

### Beta.17 release — 30 December 2026

PR #14 merged following [native validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52826250738) and [repository validation](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52826250786) on ARM64 and AMD64. [Immutable publication](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52826496637) and [anonymous public downloads](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52826876004) passed both architectures. Activate metadata 0.2.0-beta.17 only after public pulls. Home Assistant synthetic template test passed for fresh/duplicate/stale/unavailable events and observed store/title summary. Existing blueprint imported from the documented GitHub source; no live automation was changed and no notification sent. User must re-import only to create optional new scheduled alerts. Real scheduled check lifecycle/notification delivery and observed confirmation timing remain unverified. Stable 0.1.4 untouched; no installation initiated.

### Beta.17 initial live upgrade — 30 December 2026

User confirmed installed. Home Assistant shows beta.17, healthy heartbeat, current background worker, original count 7, history ready, both new scheduled sensors discovered with not_recorded state. Both new automations verified enabled and using run_started/run_finished blueprint categories with the same phone. Older plain check-complete automation remains enabled; user may disable it to avoid both completion alerts. Next reported check 31 December 08:16:38 GMT. No genuine scheduled event, completion push, or new claim has yet been observed. User requested next beta. Stable unchanged.

## Beta.18 historical statistics candidate — 30 December 2026

Beta.17 live sensors and both opt-in automation categories verified; genuine scheduled events still pending. Beta.18 adds UTC daily and Monday-start weekly confirmed metadata totals without modifying the original claim schema, and separate private run-history SQLite storage keyed by observed start timestamp. Start-only, completed and error-ending records are distinct; missing observations not reconstructed, no titles copied to the run DB. Period totals by run start, recent 20. Both storage error paths isolated from one another and live feed. Local 19 reporter/history tests passed (Paho stub; actual SQLite databases, reopen/dedupe, short/failed run, historical boundary, future snapshot, bounded recent list and unsupported schema). No new settings/blueprint or live HA changes. Native CI and actual Pi database persistence awaiting validation. Beta.17 remains advertised until release gates; stable unchanged.

### 0.2.0-beta.18 — release verification

- Beta.17 confirmed installed and healthy on the user's Home Assistant: current worker, 7 existing confirmed claims, historical details ready (0 records), scheduled-run sensors discovered; scheduled start and finish notification automations enabled. No actual scheduled event/new confirmation observed yet. Recorded baseline commit `47c0fb4e5b22c19a185c5d903048dbb80ac669b5`.
- PR #15: repository validation [52833825551](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52833825551) and native validation [52833825595](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52833825595) passed on ARM64 and AMD64. Local reporter/history tests passed, including persistence, deduplication, UTC boundaries and independent storage failure handling.
- Versioned multi-architecture publish [52834083422](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52834083422) succeeded; anonymous native pulls [52834552464](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52834552464) succeeded on both architectures before activation.
- Installed Beta.17 remains unchanged until user manually installs Beta.18. Real Pi database persistence and actual scheduled-run notifications/confirmed claim details still await live verification. Stable branch unchanged. Upstream remains pinned to 4.4.1. No blueprint reimport required.

### Beta.18 initial live upgrade — 30 December 2026

User confirmed installation. Home Assistant reports installed beta.18, healthy heartbeat and reporting, current worker, preserved confirmed claim count 7, all six stores signed in with checks OK, claim history and run history ready. New daily/weekly and run-history sensors discovered, each reporting zero observed records; no historical details fabricated. Last report 20:54:52 GMT; next reported check 31 December 16:01:28 GMT. Genuine scheduled events, notifications, new confirmation details and persistence across restart still await live validation. Stable 0.1.4 unchanged. No live configuration changes made.


## Beta.19 candidate — 30 December 2026

Live Beta.18 healthy, revision 18, all six stores signed in/check OK as previously recorded; at 22:00:53 GMT next reported alarm 31 December 08:54:52 GMT, zero observed scheduled runs and confirmation details. No live changes. Candidate adds read-only overdue and long-run diagnostic, 30-day explicit per-store observed outcome counts/streaks, latest recorded confirmation per store, and three optional independent alerts. Missing/stale/uncertain reports, absent stores/results and start-only rows are not proof of failure; no new store requests or schedule changes. No DB schema changes; config metadata stays beta.18 pending native validation and release decision.

Local tests: 23 reporter/history tests (real SQLite, Paho stub), 4 presentation tests, 5 native diagnostic/manifest tests, JS synthetic snapshot/native validation, diagnostic, upgrade and status-label tests passed. Four startup unit tests passed; real D-Bus startup test blocked locally by socket permission (native CI still required). Upstream main at 7d2104a10c171a310e997bc61b31a83d1c53622e identifies as 4.4.2; dry-run overlay rejected changed optional permission anchor in wxt.config.ts. Latest published release reported by installed monitoring is 4.4.0, not evidence of v5.0. Retain tested 4.4.1 pin, no live store/authentication testing of new source and no stable promotion. Future separate upstream review and real Beta.18/19 scheduled event/notification/claim evidence needed before stable promotion.

Remaining work: validate current native image builds, test actual scheduled-run recordings and mobile notifications, inspect compatible upstream release before proposing any migration, and provide Lovelace handover of verified IDs after installation. Stable 0.1.4 remains unchanged. Simultaneous shared live browser profile is not safe; no profile sharing or authentication change made.

### Beta.19 native candidate validation — 30 December 2026

PR #16 code commit `272604ba64a1973526f36bfa696e7b1a980556d7`: [Validate and build 52849613833](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52849613833) passed static validation and native ARM64/AMD64 builds. [Beta image validation 52849613847](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52849613847) passed both native runners (including image reporter/history tests, desktop startup and VNC listener tests). Candidate remains on beta-19-candidate; no versioned image published or configuration metadata activated. Live beta.18 remains installed. Real scheduled run/claim/notification evidence pending. No code changes after these checks in this record-only commit.

### Beta.19 publication — 30 December 2026

PR #16 merged into beta-integration (`040718dc1ac44186b7a6ae927157a48472c44355`) after native validation. [Versioned publish 52850280932](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52850280932) passed candidate, ARM64/AMD64 image validation and manifest publication. [Anonymous native downloads 52850698834](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52850698834) both passed before activating config.yaml version 0.2.0-beta.19. Stable 0.1.4 unchanged; upstream 4.4.1 retained; new alerts require blueprint re-import only if wanted. No live installation or automation edits initiated. Actual scheduled run, claims, notifications and new sensor persistence still await live acceptance.


### Beta.19 initial live upgrade — 30 December 2026

User confirmed installation; HA verified installed beta.19, heartbeat healthy, current worker, six stores signed in/check OK, retained confirmed count 7, both history stores ready and zero recorded details/runs. New schedule status waiting and all six reliability sensors no_data, as expected before a recorded scheduled run. Next reported alarm 31 December 11:35:03 GMT. No genuine scheduled or notification delivery observed yet. Leave running to the next reported check; update may move that alarm. Stable unchanged.

## Beta.20 candidate

Consolidated privacy-bounded health summary (no stale data, no titles or raw errors), optional local database failure and sustained missing-alarm notification categories. Existing MQTT IDs, claim/extension scheduling logic, profile, settings, schemas, upstream pin and stable unchanged. Local 26 reporter/history unit tests (Paho stub, real SQLite), presentation, native diagnostic/snapshot/version and JS tests passed; native CI pending. No image publication or activation yet. Real scheduled check and optional mobile notifications still await live validation. Upstream 4.4.2 compatibility review remains separate; no migration of authentication data.

### Beta.20 candidate native validation

PR #17 code commit `e1a3ab1810c5ea04d850d57deb4eeca98348b53b`: [repository validation 52863662795](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52863662795) and [native validation 52863662707](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52863662707) passed both architectures. Candidate remains unpublished; live beta.19 should continue until its next actual scheduled check. Stable unchanged. No code changes in this record-only commit.

### Beta.20 publication — 31 December 2026

Live beta.19 healthy/current on morning check, retained confirmed count 7, no recorded runs or claim metadata yet, next reported alarm 11:35 GMT. PR #17 merged after native validation (`4cab2f5e490a4bb45765e932f10186297d1753bf`). [Versioned publish 52932120550](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52932120550) passed both platform image validations and manifest publication; [anonymous pulls 52932474758](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52932474758) passed on ARM64 and AMD64 before activating config.yaml version 0.2.0-beta.20. Stable 0.1.4 untouched, upstream 4.4.1 retained. No installation or automation changes initiated. Recommend allowing next scheduled check to complete before installation, to avoid further postponement. Real scheduled run, claim details, notifications and live new health sensor still await validation.

### Beta.20 initial live upgrade — 31 December 2026

User confirmed installed beta.20. Home Assistant at 09:03 GMT verified heartbeat healthy, current worker, confirmed count 7 preserved, both databases ready, new health_summary healthy with all six stores signed in and checks OK and no diagnostic reasons; no claim errors. Last report 09:02:35 GMT; next reported check 16:05:06 GMT (moved from 11:35 after upgrade). No scheduled events or new confirmation details yet. Leave running through the next reported check to validate actual run history/alerts. No live configuration changes. Stable 0.1.4 unchanged.


## Beta.21 candidate — 31 December 2026

Live beta.20 healthy, next alarm 16:04:32 GMT at 09:05, confirmed count 7, no recorded scheduled runs; leave installed until actual run. Candidate tests upstream main at exact revision a20f58e01d645cdda9babecbbba8e9b0a0c28664 (source package 4.4.2); no verified published v5.0. Adapted only the upstream manifest permission anchor to support its conditional non-Safari shape; all other overlay anchors checked successfully. Candidate maintains extension public key and profile paths, optional permission, reporting schema, configuration and databases. No claims, login or other live account actions performed. Keep beta.20 and stable untouched. Native compile/build/tests pending; publish workflow expected upstream assertion remains 4.4.1 until explicit release along with version bump to prevent triggering a publish on candidate merge.

Local validation: both the old and new upstream overlay dry-run passed; six native diagnostics/manifest unit tests including version monotonicity and both permission shapes, 26 reporter/history tests (Paho stub, real SQLite), four presentation tests, JS snapshot/native schema, diagnostics, upgrade and status-label tests passed. No upstream full test suite or live account flow run locally.

### Beta.21 native candidate validation

PR #18 code commit `a8a4254f82a5389a0547d830ff5ea85088c602f9`: [repository validation 52936980420](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52936980420) and [native image validation 52936980565](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52936980565) both passed AMD64 and ARM64, including upstream compile/build, generated Chromium manifest 4.4.2.21, optional permission, packaged worker, reporting/history tests, startup and VNC validation. No versioned image published; beta.20 remains advertised and installed. Still requires explicit release and live login/schedule/claim/notification validation. No code changes in this record-only commit.

### Beta.21 publication — 31 December 2026

PR #18 merged after native validation (`64f8b38f03c7e42f6c739ffef43e462463ffa2fc`). [Versioned publish 52950872422](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52950872422) passed ARM64/AMD64 image validation including upstream 4.4.2 manifest and permission checks; [anonymous downloads 52951254303](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52951254303) passed both platforms before activating beta.21. Exact upstream source pin a20f58e01d645cdda9babecbbba8e9b0a0c28664 (4.4.2); not a verified published store release. Previous beta.20 image retained, user should back up before upgrade and restore backup if necessary; stable unchanged. No live install/automation changes initiated; live auth, scheduled run, claim details and notifications remain unverified for this revision.

### Beta.21 initial live upgrade — 31 December 2026

User confirmed installation. At 13:05 GMT HA verified beta.21, extension 4.4.2, worker revision 21 matching expected 21, heartbeat and consolidated health healthy, six stores reporting signed in/check OK, no reported claim errors, confirmed count 7 preserved, both history databases ready, zero recorded runs and confirmation metadata. Next reported alarm 16:01:21 GMT; no genuine scheduled run or new claim observed since upgrade. Published upstream release sensor still reports 4.4.0, distinct from the pinned 4.4.2 source. Initial monitoring acceptance passed; actual store transactions, new confirmation details and notification delivery still pending. No live changes initiated. Stable 0.1.4 unchanged.


## Beta.22 future-proofing candidate — 31 December 2026

Live beta.21 healthy at 15:11 GMT; next reported check 16:01, confirmed count 7, no observed scheduled completion or history rows yet. Candidate leaves upstream 4.4.2 at a20f58e01d645cdda9babecbbba8e9b0a0c28664; centralises reviewed source/version/overlay in upstream-lock.json, validates source package and commit, generated manifest identity/optional permissions, artifacts and release revision. Existing extension version sensor gains provenance attrs; existing logic, config, profiles, schemas and stable remain unchanged. New review guide documents exact pin, dry-run and native CI. Local 9 native diagnostics/manifest/lock tests, 26 reporter/history tests (real SQLite, Paho stub), JS synthetic/native and presentation tests passed; native image builds pending. No auto-install or scheduled publishing. Publish workflow intentionally retains release version .21 in this candidate: advance to .22 on the candidate branch **only when explicitly approved**, before merge, so the early release-revision guard passes and triggers publication on beta-integration. Actual scheduled run, claims, notifications still await live testing.

### Beta.22 native candidate validation

PR #19 code commit `6ecc592e77401ba144e1ae8ce45cade287c29bd6`: [repository validation 52988766965](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52988766965) and [native image validation 52988767055](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52988767055) passed both native ARM64 and AMD64, including the shared lock and bundle verifier, startup/VNC and reporting/history tests. No versioned image published. When explicitly approved, advance RELEASE_VERSION to .22 on candidate branch before merge, then verify public downloads and activate. No code changes in this record-only commit. Beta.21 remains installed and stable unchanged; actual scheduled run/notifications still pending.

### Beta.22 publication — 31 December 2026

PR #19 merged at `42e9a306a373df0ca34af2cf00c7a06585280664`. [Repository validation 52993469050](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52993469050) and [native image validation 52993468876](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52993468876) passed. [Publication 52993468887](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52993468887) passed candidate checks, both native builds and manifest validation. [Anonymous public pulls 52993821969](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/52993821969) passed ARM64 and AMD64 with correct version/architecture labels, Chromium and nginx checks. Activate beta.22 only after these checks. Prior version retained; stable 0.1.4 unchanged. No live installation initiated; live acceptance and genuine scheduled claim/notification testing pending.

### Beta.22 live acceptance — 31 December 2026

At 16:58 GMT beta.22 installed; heartbeat/reporting healthy, background worker current, upstream source 4.4.2 and expected bundle 4.4.2.22, commit a20f58e01d645cdda9babecbbba8e9b0a0c28664. All six stores enabled, signed in and check OK, no observed claim/check errors; both history databases ready. Genuine scheduled run 16:01:01–16:03:01 GMT finished with six OK store outcomes and one observed confirmed Epic title PAYDAY 3. Persistent claim and run histories each contain one row; confirmed upstream counter increased from 7 to 8. Next scheduled check reported 1 January 04:25 GMT. Mobile notification delivery not independently confirmed. Stable 0.1.4 unchanged.

## Beta.23 upstream compatibility review candidate — 31 December 2026

Add read-only review tool, tests and independent baseline/default-branch GitHub Actions jobs. No upstream pin, runtime logic, option, MQTT ID, profile or schema change; lock overlay revision 23. Advisory success is not approval of a different source. No publication or installation yet; retain beta.22 until release checks complete. Candidate native tests pending.

### Beta.23 candidate validation

PR #20 code commit `ce1ac0d2556263c400d8d8af962d515419e19850`. [Upstream review 53004281966](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53004281966) passed both jobs and nine regression tests. Both pinned and default-branch checkouts were 4.4.2 at a20f58e01d645cdda9babecbbba8e9b0a0c28664, with eight planned files and unchanged clean checkout. [Repository validation 53004281711](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53004281711), [PR checks 53004350862](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53004350862), and [native image validation 53004350827](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53004350827) passed ARM64 and AMD64. Record-only follow-up; no published image or activation. On explicit publication approval bump release workflow to .23 before merge, verify anonymous downloads, then advertise .23. No configuration or live changes.

### Beta.23 publication — 1 January 2027

PR #20 merged at `5babf44b6d8c0ed8c039d756b7357515507136a3`. [Upstream review 53169964418](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53169964418), [repository validation 53169964430](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53169964430) and [native validation 53169964469](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53169964469) passed. Initial publication 53169964422 failed only on AMD64 registry upload (transport EOF; both images passed validation, manifest skipped). Added bounded staging upload retry in `43dae3c96a1a45b3312b72a9d8264230390e8bae` and started a fresh full workflow to avoid mixed attempt tags. [Publication 53170506724](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53170506724) succeeded for both native images and manifest; [anonymous pulls 53170827942](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53170827942) passed both platforms. Activate version only after these checks. Stable 0.1.4 unchanged, prior beta.22 retained; live beta.23 acceptance pending. No live installation initiated.

### Beta.23 live acceptance — 1 January 2027

At 17:13 GMT beta.23 installed and current, reporting and worker healthy/current. Upstream pin 4.4.2 at a20f58e01d645cdda9babecbbba8e9b0a0c28664, expected bundle 4.4.2.23. All six stores enabled, signed in and check OK; no observed check/claim errors. Confirmed counter 8, recorded claim rows 1, scheduled-run rows 3, next reported check 2 January 05:12 GMT. Mobile notification delivery and restore not independently tested. Stable 0.1.4 unchanged.

## Beta.24 consolidated candidate — 1 January 2027

Live public upstream source SHA check independent of release lookup; local storage/profile/DB presence diagnostics; optional source and low-space alerts, backup/rollback and stable-promotion guide. No profile sharing, new options, source pin change, existing ID change or automatic update; lock revision 24. CI and live validation pending. Advertised version remains .23 until publication approval and native anonymous pulls.

### Beta.24 candidate validation

PR #21 runtime code commit `95a9343d0d952bcee47a0b2992c0572593b6f316` and presentation test follow-up `302ff2e42d6c1bacca42a435116847c53e170a23`. [Upstream compatibility 53171770870](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53171770870) passed; initial static test expected only old blueprint choices, extended to cover both new IDs and all prior categories. [Repository validation 53171857136](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53171857136), [PR validation 53171863430](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53171863430) and [native image validation 53171863280](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53171863280) passed ARM64 and AMD64. Source API validation/backoff, source/release independence, local storage metadata and feed-isolation tests included. Actual runtime source lookup, notification delivery and backup/restore still require live verification. No published image or installation. On approval advance publish RELEASE_VERSION to .24 on candidate before merge, then native public pulls and activation. Stable untouched.

### Beta.24 publication — 1 January 2027

PR #21 merged at `fc9a8cdf3119c890dbabf954870c81fda2f3d76b`. [Upstream review 53172295861](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53172295861), [repository checks 53172295836](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53172295836), and [native image validation 53172295903](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53172295903) all passed. [Publication 53172295844](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53172295844) passed candidate tests, both native image builds, staging uploads and combined manifest on first attempt. [Anonymous public pulls 53172610912](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53172610912) passed ARM64 and AMD64. Activate .24 only after these checks; retain beta.23 and stable 0.1.4 unchanged. Live source lookup, storage diagnostics, notifications and scheduled run acceptance pending; no live installation initiated.

### Beta.24 live acceptance and startup log review — 1 January 2027

At 17:27 GMT beta.24 installed; feed and heartbeat healthy, background revision 24 current, all six stores enabled/signed in/check OK and no observed store check/claim errors. Confirmed counter 8, observed claim history 1 and scheduled run history 3 retained. Source status current, public lookup successful 17:26 GMT and confirmed exact locked SHA a20f58e01d645cdda9babecbbba8e9b0a0c28664; local storage ready (148088 MiB free, profile and both database files present, marker 4.4.2.24). Next scheduled check 2 January 05:26 GMT. Add-on logs show orderly shutdown and startup, fresh feed online at 17:26:04. Known container system D-Bus/UPower, Xvfb DPMS and Openbox menu messages; Fontconfig config warning, transient WidgetHost messages and one DidStartWorkerFail at startup. Similar worker failure appeared at beta.23 startup; no further add-on entries after 17:26:06 through inspection, live worker current and reports fresh. Root cause of worker/font warnings not established; do not suppress or weaken sandbox, do not expose host system bus. Investigate startup/font handling in next candidate, verify genuine scheduled run and notification delivery. No runtime modifications; stable 0.1.4 unchanged.

## Beta.25 reliability candidate — 1 January 2027

Follow up beta.24 startup log review: supply explicit fontconfig and missing Openbox menu fallback, quiet VNC option (verbose_vnc_logs false default), verified background snapshot readiness messages, extend pre-refresh polling window to 30 seconds, bound optional MQTT reporter restarts to 30/60/120-second delays and expose count in existing Ingress process health. No forced Chromium restart, host bus, sandbox weakening, changes to upstream store logic, credentials, MQTT IDs, databases or stable. Existing settings preserved; one new optional defaulted setting. Native and synthetic regression validation pending. Runtime worker warning root cause not proven; actual startup/recovery and phone notification tests required before stable promotion. Keep beta.24 advertised until publication approval and anonymous pulls.

### Beta.25 candidate validation

PR #22 code commit `dcd8a630dc75bc186e5912da85d65abd4fa51258`. [Upstream compatibility 53173965458](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53173965458), [repository validation 53173965522](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53173965522), [PR validation 53173977921](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53173977921) and [native image validation 53173977916](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53173977916) passed. Both ARM64 and AMD64 native builds include font matching, Openbox fallback presence, six mocked startup/recovery tests, existing reporter/history tests, and delayed-ready JS regression via release/static validation. No live Chromium startup or real reporter crash induced on the user's Pi; actual font/worker warning recurrence, scheduled claim and notification delivery pending. Original known container D-Bus/UPower/DPMS warnings may remain. On explicit publication approval advance RELEASE_VERSION to .25 on candidate before merge, then verify public pulls and activate. Stable and running beta.24 unchanged.

### Beta.25 publication — 1 January 2027

PR #22 merged at `f35d1def56bf7faa0f8188b10b28ef2dab34b100`. [Upstream review 53174316557](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53174316557), [repository validation 53174316562](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53174316562), and [native image validation 53174316537](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53174316537) all passed. [Publication 53174316536](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53174316536) passed candidate tests, both native image builds and combined manifest on first attempt. [Anonymous pulls 53174594590](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53174594590) passed ARM64 and AMD64. Activate .25 only after these checks; retain beta.24 and stable 0.1.4 unchanged. Actual startup log comparison, worker readiness, scheduled run and notifications, and reporter failure recovery still need live validation. No live install initiated.

### Beta.25 live startup acceptance — 1 January 2027

At 17:42 GMT beta.25 installed and current; heartbeat/reporting and consolidated health healthy, upstream source current, storage ready (148105 MiB free, profile and both history files present, marker 4.4.2.25). All six enabled stores signed in/check OK, no observed store check/claim errors. Confirmed count 8, claim history 1, scheduled-run history 3 retained. Last check 16:25:58 GMT, next reported check 2 January 05:42:04 GMT. Startup X at 17:41:59.327; Chromium at 17:41:59.619; MQTT fresh snapshot 17:42:02.512; expected revision 25 confirmed from actual background at 17:42:05.506 (~6 seconds after Chromium start), worker status current and last report 17:42:04. Upgrade decision fields null, so no evidence of actual automatic reload. Compared with beta.24 logs, repetitive VNC informational banner and Openbox menu error not observed; Fontconfig config warning still occurred despite explicit config, plus container D-Bus/UPower, Xvfb DPMS, transient GPU/WidgetHost and one DidStartWorkerFail before current background report. Root causes unproven, no repeated failure or monitoring outage observed during this short check. Do not weaken sandbox/host bus or blindly suppress Chromium messages. Optional reporter recovery not exercised live; allow genuine scheduled run and notifications to verify before stable promotion. Stable 0.1.4 unchanged. No live modifications.

## Beta.26 final monitored candidate — 1 January 2027

Beta.25 startup showed the prior-revision snapshot briefly accepted before actual current worker report. Gate Ingress/MQTT snapshot publication on timestamp at or after current Chromium launch. Retain private snapshot, profile, history, settings, IDs and upstream 4.4.2 pin; increment overlay revision 26. No additional automatic claiming or reload; no feature additions. Candidate CI and genuine live scheduled runs/notification and recovery acceptance pending. Separate stable desktop candidate intentionally retains official extension and separate profile, not wholesale beta promotion.

### Beta.26 candidate validation

PR #23 code commit `ef04af899c4582a1be1044c672fe6b3cd4a53aa6`; [upstream review 53176155288](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176155288), [repository 53176155278](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176155278), [PR 53176172827](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176172827), and [native image validation 53176172770](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176172770) passed. Both native architectures and startup boundary regression tests passed. No live install; advance release workflow to .26 on explicit approval before merge, verify publication/public pulls, then activate. Stable desktop candidate separately tested; no authenticated profile migration or stable monitoring overlay. Further real-world acceptance pending.

### Beta.26 publication — 1 January 2027

PR #23 merged at `23e3c251aa3e78d390d34c27e2f4d89271557d05`. [Upstream review 53184835870](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53184835870), [repository validation 53184835778](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53184835778), and [native image checks 53184835779](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53184835779) all passed. [Publication 53184835795](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53184835795) passed both native builds, staging upload and manifest on first attempt; [public pulls 53185192001](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53185192001) passed both platforms. Stable 0.2.0 PR #24 merged independently and post-merge build 53184830639 passed. Activate after these gates; beta.25 and stable 0.1.4 remain last user-confirmed installed versions. No live installation initiated. User authorises future publication after validation without additional confirmation; keep live installation under user control. Live acceptance and maintenance close-out outstanding.

### Final monitored Beta.26 live installation acceptance — 1 January 2027

At 19:34 GMT stable 0.2.0 and beta.26 installed/current, automatic updates off. Beta Chromium started 19:17:33.577, previous-start snapshot withheld 19:17:34.350, MQTT missing 19:17:36.443 as intended, current worker revision 26 confirmed 19:17:44.700 and fresh MQTT online 19:17:51.710. Reporting/heartbeat/health healthy, source current, local storage ready (147612 MiB free), profile and both history DBs present, marker 4.4.2.26. All six enabled stores signed in/check OK, no observed check/claim errors; counter 8, observed claim history 1, scheduled-run history 3 retained. Last scheduled run 16:25:54–16:25:58 (before .26 install), six OK and zero new claims; next reported check 2 January 07:17 GMT. Fontconfig, container D-Bus/UPower/DPMS, transient GPU/WidgetHost and worker-start messages still observed at startup, no subsequent failure in inspected logs. Stable Supervisor local ARM64 build completed 19:19:39 and app successfully updated; no stable runtime logs in inspected window, no evidence of its auth or browser operation. Stable legacy build.yaml emitted schema/deprecation warning; build succeeded using defaults, Dockerfile uses explicit Debian base. Track as future maintenance; not a reason to force another release. Supervisor removed old stable local image, so rely on supported backup/restore rather than assuming local older image retained. New monitored scheduled run, mobile notification delivery, optional process crash recovery, actual backup restore and stable runtime acceptance remain unverified. No live modifications. Feature development closed; future updates only as justified by bugs, upstream/security/compatibility, publish after validation per user preference.

# Changelog

## 0.2.0-beta.26 (candidate, not released)

- Reject persisted native snapshots timestamped before the current Chromium startup, even if within the normal freshness window. No deletion of private browser snapshots or credentials, no synthetic claim or schedule events.
- Add startup-boundary regression tests; retain all options, entities, histories, claiming logic, and reviewed upstream pin. Planned final monitored candidate; runtime acceptance remains required.

## 0.2.0-beta.25

- Install and check fontconfig explicitly; pass known configuration paths; provide a minimal missing Openbox menu include only if no distro file exists.
- Reduce VNC information logging by default with `verbose_vnc_logs` to restore detail; retain process exit reporting and authentication, loopback and network policy.
- Allow the existing one-time extension upgrade check up to 30 seconds of readiness waiting rather than eight; verify fresh background revision in startup logs, not merely manual or stale reports. No extra reload, store request or claim logic changes.
- Recover an unexpectedly exited optional MQTT process up to three times per add-on startup with 30/60/120-second backoff; never restart Chromium, copy or clear profiles, retry store transactions or modify history. Ingress health shows optional processes and attempts.
- Add native container process-recovery and startup configuration tests. Keep the reviewed upstream 4.4.2 pin, existing MQTT IDs, databases and notification categories; stable unchanged. Runtime startup errors and actual recovery require live acceptance.

## 0.2.0-beta.24

- Independently monitor public upstream default-branch SHA even between published releases, with current/review_required/unknown diagnostics and backoff; no automatic installation or pin change.
- Add data-volume free-space and presence-only profile/history/startup-marker diagnostics, independent of extension feed, without reading private browser data or modifying files.
- Add separately enabled source-change and low-space mobile alert categories; preserve all existing category IDs, MQTT IDs, options, authentication and database schemas.
- Document iPhone backup, rollback, safe profile boundaries and stable-promotion gates. No cross-profile migration or stable release in this candidate.

## 0.2.0-beta.23

- Retry transient staging-image uploads up to three times; preserve immutable published tags.

- Add a read-only upstream review tool and GitHub workflow that independently verify the exact pinned source and current upstream default branch against overlay anchors, with explicit same-commit/different-commit outcomes.
- Detect dirty checkouts, mismatched baseline commit/version, unsupported version and anchor drift; a successful advisory check never authorises updating the lock or publishing.
- Add regression tests and maintainer guidance. Retain upstream 4.4.2, all runtime options, existing MQTT IDs and profiles; only bundled overlay revision advances.

## 0.2.0-beta.22

- Consolidate the exact upstream commit, package version and overlay revision in one reviewed lock; reject mismatched source, release or Chromium bundle.
- Share a source/manifest/identity/optional permission verifier across the build and publish workflow, remove duplicated upstream-version assertions, and reject a mismatched release revision before building.
- Expose expected source provenance in existing extension version sensor attributes; preserve upstream 4.4.2, all existing sensors, configuration, databases and profiles.
- Add upstream review guide and regression tests. No automatic unreviewed upstream updates.

## 0.2.0-beta.21

- Test upstream source 4.4.2 at a20f58e01d645cdda9babecbbba8e9b0a0c28664 with the existing HA overlay.
- Adapt the overlay to the reviewed browser-conditional optional permission shape; fail closed for unknown/ambiguous forms. No change to upstream store/authentication/schedule logic by the overlay.
- Keep Chromium extension identity, profile, settings, MQTT IDs, and history schemas unchanged; bundled manifest 4.4.2.21.
- Keep stable and the advertised beta.20 unchanged during validation.

## 0.2.0-beta.20

- Add a compact independent health summary with explicit feed, background, schedule, database and enabled-store diagnostics; never expose stale store information.
- Add optional local statistics database error and missing next-check alarm notifications, with debounce; no automatic retries.
- Preserve all existing sensors, settings, profiles, data schemas and upstream pin.

## 0.2.0-beta.19

- Report check alarm overdue after 30 minutes and observed scheduled runs active an hour; distinguish missing alarm, uncertain worker, disabled stores and a check already recorded after its alarm. No new check is started.
- Add 30-day recorded store outcome counts, OK percentage (excluding not-free outcomes) and consecutive attention results; alert after two. Only explicit completed run outcomes count.
- Include the latest recorded confirmation per storefront in existing total history attributes.
- Add three opt-in iPhone notification categories. Preserve all existing options, profile, counters and MQTT IDs.
- Maintain upstream 4.4.1 while reviewing 4.4.2 compatibility; upstream 5.0 not verified. No stable changes.

## 0.2.0-beta.18

- Add daily and weekly observed confirmed-claim totals with per-store breakdowns alongside existing monthly/lifetime figures. UTC calendar day and Monday-start week; existing database schema/counters remain unchanged.
- Persist observed scheduled run starts and finishes in a separate private SQLite database, deduplicated by start timestamp. Track start-only, finished and ended-with-error separately; no synthetic completion or missing-run backfill. Expose period counts and latest 20 run records, without duplicating title history.
- Isolate storage failures in either database from each other, heartbeat and notifications. Add no new settings or blueprint categories. Bundled revision 4.4.1.18; upstream and stable unchanged.

## 0.2.0-beta.17

- Observe existing scheduled background run entry and exit; store bounded opt-in start and finish records, including last observed result per store and confirmation-only details recorded in the run time window. A stopped worker has no invented finish. No scheduling, claim, authentication or store requests changed.
- Expose two durable MQTT sensors for scheduled-run start and finish. Add independently enabled blueprint categories for start and finish summary. Reject unchanged, old, or unavailable-to-known alert transitions to reduce duplicate/replayed alerts; missed offline events are not replayed. Summary is not a guarantee all claim tabs ended. Confirmed claims after the check are still covered by the existing claim alert.
- Keep all existing entities, categories, configuration and upstream 4.4.1; bundled version 4.4.1.17. Re-import updated blueprint only to use new categories; no existing automation deletion.

## 0.2.0-beta.16

- Add a read-only MQTT claim-run activity sensor with running, idle, uncertain and unknown states. Observe the live upstream worker flag, concurrent store processing and the existing multi-tab batch counter; do not infer confirmed claims from progress. A stale stored claim flag does not prove a run is active.
- Observe existing store-check entry points with bounded, coalesced local reporting. Preserve upstream return values, exceptions, schedules and authentication; do not initiate extra store requests. Old or manual reports leave run activity unknown, and short operations may pass between MQTT samples.
- Keep upstream 4.4.1, bundled version 4.4.1.16, all existing sensor IDs and notification automations. Add no configuration options or permissions. No blueprint reinstall needed.

## 0.2.0-beta.15

- Retain a privacy-safe local upgrade decision for the bundled extension: already current, refresh requested, already attempted, claim in progress or error. Preserve evidence of a reload request or error across the upgrade tab reopening. A request is not proof of a reload; compare with the independently reported worker revision.
- Show the outcome and timestamp in the popup and copyable diagnostics, and expose them as optional attributes of the existing MQTT background worker sensor. Old reports and disabled monitoring remain compatible; earlier bundle outcomes are ignored. No new settings, entities, notifications, permissions, store requests or profile changes.
- Keep upstream 4.4.1, increment bundled version to 4.4.1.15, and retain the existing one-time refresh guard. Native and live upgrade tests are required.

## 0.2.0-beta.14

- Give the bundled worker a revision-specific script URL while preserving Chromium extension identity and profile. On a changed bundled version, optionally open a local upgrade-check page. It waits briefly for the current worker readiness marker, then asks Chromium to reload the existing extension once if necessary. A persistent guard prevents retry loops; no profile, cookies, credentials or claim history are removed. New configuration option defaults on.
- Expose background revision, expected revision and report source in a new worker-status MQTT sensor. Legacy reports still feed existing sensors; report the mismatch independently. Add a manual Refresh extension button and optional background-attention notification category.
- Keep upstream 4.4.1, bundled version 4.4.1.14, existing counters and persistent history. No new network ports, store requests or automatic sign-in. Re-import the blueprint only if using the new alert category. Live upgrade recovery must be tested.

## 0.2.0-beta.13

- Add a private, persistent SQLite history of observed confirmation-only metadata under app data. Deduplicate repeated snapshots and restarts, keep confirmed count separate, and do not infer or backfill titles from the already-owned library. The history only covers observed confirmation events; older and fallback count-only claims may be absent.
- Expose recorded totals, UTC monthly totals, per-store breakdowns, latest 20 confirmation details, and database status. Fab is separate; no additional claims or duplicate push alerts arise from history imports.
- Isolate history storage errors from existing heartbeat, MQTT reporting, store states and claim notifications. Leave all existing IDs, settings and phone blueprint unchanged. New sensors are optional for Lovelace. Keep upstream 4.4.1 and increment bundled version to 4.4.1.13.

## 0.2.0-beta.12

- Capture bounded opt-in title/store metadata only after an upstream confirmed counter increment. Never use previously-owned library history as new claims. Keep a count-only fallback for unknown/missing/ambiguous details, old workers, recovery, or a reporting race.
- Add confirmed count batch attributes and per-store check/claim last successful/error timestamps to existing MQTT sensors; preserve IDs, heartbeat and availability. Group up to ten known claim details in the existing notification with total and any omitted count. Re-import the existing blueprint after upgrading; do not duplicate automations.
- Add a privacy-safe selectable/copyable reporting diagnostic view in the extension popup. No account details, titles or URLs appear in this diagnostic export.
- Keep upstream 4.4.1 and extension identity/profile/settings; bundled version 4.4.1.12. No store logic or network changes.

## 0.2.0-beta.11

- Add a diagnostic reporting-status sensor that stays useful when the extension snapshot is missing, stale, invalid or has a clock discrepancy. It exposes only a validated report timestamp and the freshness limit. No raw reports or account details.
- Publish extension version and upstream update metadata independently of the extension feed, with the existing 90-second expiry if the MQTT publisher stops. Keep the existing heartbeat, store states, confirmed count, discovery IDs, last will and notification triggers unchanged.
- Keep upstream 4.4.1, increment bundled version to 4.4.1.11, and retain profile, permission and configuration settings. Add regression tests for feed failures, recovery and isolation of invalid/stale data.

## 0.2.0-beta.10

- Give the bundled Chromium extension a unique four-part version (4.4.1.10), while retaining the upstream version 4.4.1 for display and update comparisons, the same public key/extension ID, permissions and profile. This is intended to avoid stale background workers after upgrades; real Raspberry Pi upgrade testing is still required.
- Reconfigure opt-in reporting on extension installation/update and show a separate last automatic attempt and compiled background revision in diagnostics.
- Distinguish legacy five-store reports, incompatible field/store sets, schema versions and invalid timestamps/counts/store/history values with fixed rejection codes. Continue strict validation and do not log payloads or account data.
- Add package-version/identity and legacy-schema regression tests; keep the same report schema and MQTT discovery IDs. No new configuration options. Beta.9 remains available for rollback with a pre-upgrade backup.

## 0.2.0-beta.9

- Add reporting diagnostics directly in the extension popup: preference, native permission, last attempt/result, last accepted snapshot and monitoring alarm. A manual test sends only the existing allowlisted snapshot; no game/store request is triggered.
- Distinguish native framing, schema rejection, write and acknowledgement failures; report only fixed diagnostic codes and timestamps. Retry when permission changes and allow a snapshot even if upstream schedule lookup fails.
- Add transition-only add-on and MQTT feed logs for missing, invalid, stale, and fresh reports. Add synthetic diagnostic regression tests.
- Keep upstream 4.4.1, extension ID, authentication, profile, MQTT IDs, existing configuration options and stable unchanged. The beta.8 feed interruption is not yet definitively diagnosed.

## 0.2.0-beta.8

- Correct the known Debian Chromium shared-memory probe when present; keep the distribution launcher and sandbox.
- Keep the private browser session bus alive during graceful Chromium shutdown, with a bounded timeout and explicit forced-shutdown logging.
- Explicitly restrict both VNC listeners to IPv4 while retaining the private Ingress loopback and optional password-protected direct VNC ports.
- Add desktop startup and VNC listener regression checks on both native build runners. Document remaining container-only D-Bus/UPower messages.
- Pin upstream 4.4.1, including the upstream fix for Fab sign-in detection before the first check ([issue #541](https://github.com/spin311/epic-free-games-claim/issues/541)). No custom authentication code.
- Add Fab as a sixth monitored store across native reports, MQTT, Ingress and notification blueprint; include Fab titles in recent history. Upstream confirmed count covers games and assets. Fab remains off by default. Existing IDs and profile preserved. Re-import the existing blueprint after release to include Fab alerts.
- Preserve Configuration option keys/defaults and update descriptions/documentation. Stable unchanged.

## 0.2.0-beta.7

- Add English Configuration labels, explanations, defaults, restart guidance and VNC network description.
- Clarify store check/claim wording on the Ingress status page; distinguish no current result from a reported issue and disabled stores. No change to MQTT state values or claim logic.
- Refresh repository and beta README, setup documentation, validation record and notification guidance; add release checklist and automated translation/wording tests.
- Keep upstream 4.4.0, all existing option keys/defaults, profile, MQTT discovery IDs and automations unchanged. Stable remains unchanged.

## 0.2.0-beta.6

- Update pinned upstream to 4.4.0, adapt synchronous background entry and include Epic unlock alarm.
- Publish installed extension version, latest upstream release and update status over existing optional MQTT reporting. Public release checks every six hours; retry failures without claiming an update. No automatic extension replacement.
- Add optional Home Assistant notification blueprint with separate automation toggles for confirmed count increases, sign-in, store issues, monitoring interruption, recovery and extension updates.
- Preserve existing profile, extension ID, existing MQTT entities, and stable branch. Fab-specific monitoring remains out of scope.

## 0.2.0-beta.5

- Correct confirmed-claim monitoring: an unset counter reports 0, valid legacy numeric lists are summed, and malformed data stays unknown.
- Keep recent game history separate from confirmed claims. No changes to store activity, browser profile, extension ID, options, MQTT discovery entity IDs or stable.

## 0.2.0-beta.4

- Distribute validated native AMD64 and ARM64 images through a versioned GHCR manifest.
- Preserve existing profiles, options, MQTT reporting and pinned extension revision.
- Stable remains unchanged.

## 0.2.0-beta.3

- Add optional MQTT discovery and read-only sensors using existing validated extension reports.
- Keep broker failures isolated from the browser and leave reporting off by default.
- No new ports, profile or upstream revision changes.

## 0.2.0-beta.2

- Add optional password-protected direct VNC and configurable desktop resolution.
- Host port is disabled by default and adjustable (suggested 5906 to avoid stable's 5905).
- Retain separate beta profile, Ingress and opt-in reporting; no upstream revision change.

## 0.2.0-beta.1

- Separate beta profile and administrative Ingress dashboard.
- Pinned upstream extension with optional local reporting.
- Live native messaging and Home Assistant installation require testing.





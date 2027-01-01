# Optional Home Assistant notifications and dashboard
These automations use existing beta MQTT telemetry and don't submit claims or read credentials. Existing categories work with beta.5; version alerts require beta.6. Fab store alerts require beta.8 and the updated blueprint. Import the blueprint in Settings → Automations & scenes → Blueprints → Import Blueprint, using the [blueprint file](https://github.com/Game2Freak/HA-Free-Games-Claimer/blob/beta-integration/home-assistant/free_games_notifications.yaml) on the beta-integration branch. Create one automation per category and select your Companion app device. Use the automation's enable switch to turn each category on/off independently. No custom integration or restart required.

Recommended: enable confirmed claims, login required, store claim/check errors, monitoring offline, extension update available, and optionally add-on update available. Recovery and check-completed alerts are optional. Unknown claim state does not mean failure. Previously owned game history never counts as a new confirmed claim. Numeric count resets and unknown-to-numeric transitions do not notify. Offline alerts require a transition from healthy; restarting or disabling a monitored add-on may intentionally cause one. The update alert fires on transition to available, not every time MQTT publishes; if an update remains available across another upstream release it won't alert again until the state leaves available. The notifier does not send login credentials or previously-owned game history. With beta.12, matched confirmed titles and stores can appear in claim notifications. Test with the Companion app and create deliberate synthetic tests only in a test instance, not by forcing live sensor values.

## Lovelace
Add these rows to the existing Free Games Browser entities card when the matching sensors are discovered:
```yaml
- entity: sensor.free_games_beta_extension_version
  name: Claimer version
- entity: sensor.free_games_beta_upstream_version
  name: Latest upstream version
- entity: sensor.free_games_beta_extension_update
  name: Extension update
```
When beta.8 is installed and Fab sensors have appeared, add the three Fab rows:
```yaml
- entity: sensor.free_games_beta_fab_login
  name: Fab login
- entity: sensor.free_games_beta_fab_check
  name: Fab check
- entity: sensor.free_games_beta_fab_claim
  name: Fab claim
```

Existing claim count now includes confirmed Fab assets as well as games. Keep the same entity; relabel the display if desired.

Add the notification automation entities created above to the same dashboard as toggle switches if desired. Use their actual IDs shown in Home Assistant. Don't replace an existing Lovelace dashboard wholesale.

## Notification categories

| Category | When it alerts |
|---|---|
| Confirmed claims | Confirmed numeric counter increases |
| Login required | Store reports signed out for one minute |
| Store check errors | Store check reports error for two minutes |
| Store claim errors | Claim stage reports error for two minutes |
| Monitoring offline | Healthy heartbeat transitions to unavailable/unknown for five minutes |
| Monitoring recovered | Heartbeat returns from unavailable/unknown to healthy for one minute |
| Extension update available | Upstream version status transitions to available for one minute |
| Add-on update available | Beta add-on update entity switches on |
| Check completed | Last-check timestamp advances |

A successful automation trace does not independently verify phone delivery. Choose your actual Companion app device in each automation. For beta.8 existing blueprint categories, MQTT IDs and automation switches do not change. Re-import the existing blueprint from its original URL (or use the existing blueprint update/re-import option), then reload automations. Do not create duplicate automations. Verify the existing login, check and claim error automation triggers include their matching Fab sensor. Existing phone selections and enabled states should be preserved; check them after the re-import.


## Beta.11 diagnostic entity

After beta.11 is installed and MQTT discovery has run, the new diagnostic entity can be added to the existing card:

```yaml
- entity: sensor.free_games_beta_reporting_status
  name: Reporting status
```

The diagnostic status remains available when the publisher is running but the extension snapshot is missing or stale; its last_reported_at attribute is only a validated timestamp. Existing heartbeat, store entities, confirmed claims and notification automations retain their original state/availability semantics. Extension version and update metadata now publish independently of the feed. No blueprint re-import is required for this change. Lovelace design changes are handled in the separate dashboard project.

## Beta.12: confirmed claim details

After beta.12 is installed, re-import the same blueprint URL in Settings → Automations & scenes → Blueprints (use the update/re-import option for the existing blueprint), then reload automations. Do not create a second claim automation. The existing phone and notification category inputs remain unchanged, including the confirmed-claims enable switch.

The same numeric increase triggers the notification. When fresh, unambiguous confirmation details match that increase, the message lists source storefront and title, up to ten entries, and the confirmed total. Fab assets use the Fab label. If the title is unknown but source is known, the message says Title unavailable. In cases of missing or delayed metadata, reconnect, reset, or an older extension, the original count-only message remains valid. Previously-owned games in the library list never supply these names. No historical claim messages are intentionally replayed.

Existing store check and claim sensors also expose `last_success_at` and `last_error_at` attributes for a future Lovelace update. No new sensor IDs are needed. The extension's manual copyable diagnostic report has no game titles or account details.

## Beta.13: persistent recorded history

When beta.13 is installed, MQTT discovery will create `sensor.free_games_beta_history_total`, `sensor.free_games_beta_history_month`, and `sensor.free_games_beta_history_status`. Total and month expose a `stores` mapping keyed by the six store IDs; total also exposes up to 20 `recent` confirmed records (store, title or null, recorded_at). Monthly totals use UTC. These count recorded metadata since observation began, not complete historical library ownership or the original confirmed counter. No blueprint re-import is required. A separate Lovelace change may display the new entities after device validation; preserve existing claim counter and notification controls.

## Beta.14: background attention

After beta.14 is installed, the new `sensor.free_games_beta_worker_status` will show current/outdated/legacy_report/unknown, with expected and observed background revision and report source attributes. No existing entity is renamed. Re-import the existing blueprint only if you want the new **Extension background needs attention** category, and create one additional automation choosing the same phone. Existing automations need not be deleted. An optional warning requires two minutes in an attention state. Automatic startup checking is controlled from the add-on Configuration page.

## Beta.15: upgrade outcome

The existing `sensor.free_games_beta_worker_status` retains its state and entity ID and will expose optional attributes `upgrade_result`, `upgrade_checked_at` and `upgrade_bundle`. An outcome of `refresh_requested` is a recorded request, not proof that the reload ran; compare `background_revision` against `expected_revision`. A missing outcome is not a heartbeat failure. The current blueprint and automations need no changes.

## Beta.16: claim-run activity

New optional `sensor.free_games_beta_run_activity` with state and active/observed store IDs, batch position and report timestamp attributes as documented in the beta add-on. Use for read-only status, not for confirmed claim counts or triggering transactions. The existing blueprint and all other entities remain unchanged. Fast operations can be missed; live run status is not a detailed run history.

## Beta.17: scheduled run alerts

Re-import the same blueprint source after upgrading the add-on, then create up to two additional automations using categories **Scheduled check started** and **Scheduled check finished (summary)**. Select your existing mobile device. Toggle each automation individually from Settings → Automations & scenes; existing automations do not need deleting or recreating. Optionally disable the older plain **Check completed** automation because the detailed summary is a separate alert. Keep **Confirmed claims** enabled if you want titles arriving after the run finishes.

The two fresh increasing-timestamp triggers do not replay old notifications after missing/unavailable feeds. A finish reports the last observed result per store and bounded confirmation-only details observed during the run window, not exact run attribution or proof every claim tab closed. Manual Claim now runs do not produce these two scheduled alerts. A stopped worker has no fabricated completion. No new add-on configuration keys.

## Beta.18: historical statistics

Two new observed-confirmation count sensors: `sensor.free_games_beta_history_day` and `sensor.free_games_beta_history_week`, with per-store attributes and UTC day/Monday-start week. Existing historical month and total remain unchanged. The separate `sensor.free_games_beta_run_history_total` carries cumulative/period outcome counts and latest 20 observed scheduled-run summaries; `sensor.free_games_beta_run_history_status` reports storage readiness. Do not equate start-only with a failed or ongoing run or sum per-run observed detail counts as exact total claims. All are optional display entities; no blueprint re-import or live dashboard change is required.


## Beta.19: schedule and reliability

New optional sensors: `sensor.free_games_beta_schedule_status` and `sensor.free_games_beta_<store>_reliability` (epic, steam, gog, indiegala, prime, fab). Schedule status is read-only; overdue means the reported next alarm is at least 30 minutes past due, not proof a claim was missed. A recorded scheduled run active for one hour is running_long. Store reliability uses only explicit observed results over 30 days; attention means at least two consecutive recorded results needing attention. No data is not a 0% success rate. Existing total history gains latest_by_store. See add-on DOCS for attributes and limitations.

Re-import the same blueprint source only if you want the new **Reported check alarm overdue**, **Scheduled run taking too long**, and **Repeated store problems** categories; create a separate automation per category, selecting your existing phone. Existing automations are preserved. Each alert waits two minutes and suppresses initial unknown/unavailable/disabled transitions. No dashboard changes in this repository.


## Beta.20: consolidated health

New optional entity `sensor.free_games_beta_health_summary` with state and grouped diagnostic attributes. Use this for a compact status card; keep existing individual sensors and confirmed counters. No store data is shown by it during an invalid/stale feed. Optional blueprint categories **Local statistics storage error** and **No next-check alarm reported** may be added after re-import, without recreating existing automations. No Lovelace change made here.



## Beta.22: source provenance

Existing `sensor.free_games_beta_extension_version` retains its state and ID; new attributes are pinned_source_version, pinned_source_commit, overlay_revision, expected_bundle_version and published_upstream_version. These are reviewed build metadata, not an assurance the loaded worker matches; use the existing worker status for that. No notification or Lovelace changes required.

Beta.23 adds no sensors, notification categories or dashboard changes. Existing blueprint and entities remain compatible.

## Beta.24: source and storage diagnostics

New optional rows: `sensor.free_games_beta_upstream_source_status` and `sensor.free_games_beta_local_storage_status`. Use the existing extension update sensor for published releases. Source review_required means a different upstream commit, not necessarily a release; unknown is a failed lookup. Local storage low_space means below 512 MiB. Neither sensor reflects account credentials. Re-import the updated notification blueprint after installation and add one automation each for **New upstream source commit (review required)** and **Low local storage space**, if desired. Existing category IDs remain unchanged; do not delete existing automation instances. The source alert fires on a change between known successful SHAs to a different-than-pinned SHA, not on initial discovery; low-space alerts use a two-minute debounce. No automatic repair, update or claim is triggered.

Beta.25 adds bounded MQTT reporter process recovery and desktop health detail, with no new Home Assistant entity or notification category. Existing notification instances and optional Beta.24 source/low-space categories remain compatible. A temporary feed loss may still occur during reporter recovery; existing debounce applies.

Beta.26 candidate tightens the startup feed boundary without new entities or blueprint changes. Existing monitoring recovery alerts still debounce temporary startup loss.

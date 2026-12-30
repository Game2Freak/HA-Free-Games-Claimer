# Optional Home Assistant notifications and dashboard
These automations use existing beta MQTT telemetry and don't submit claims or read credentials. Existing categories work with beta.5; version alerts require beta.6. Fab store alerts require beta.8 and the updated blueprint. Import the blueprint in Settings → Automations & scenes → Blueprints → Import Blueprint, using the [blueprint file](https://github.com/Game2Freak/HA-Free-Games-Claimer/blob/beta-integration/home-assistant/free_games_notifications.yaml) on the beta-integration branch. Create one automation per category and select your Companion app device. Use the automation's enable switch to turn each category on/off independently. No custom integration or restart required.

Recommended: enable confirmed claims, login required, store claim/check errors, monitoring offline, extension update available, and optionally add-on update available. Recovery and check-completed alerts are optional. Unknown claim state does not mean failure. Previously owned game history never counts as a new confirmed claim. Numeric count resets and unknown-to-numeric transitions do not notify. Offline alerts require a transition from healthy; restarting or disabling a monitored add-on may intentionally cause one. The update alert fires on transition to available, not every time MQTT publishes; if an update remains available across another upstream release it won't alert again until the state leaves available. The notifier does not send login credentials or game history. Test with the Companion app and create deliberate synthetic tests only in a test instance, not by forcing live sensor values.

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


## Beta.11 candidate diagnostic entity

After beta.11 is installed and MQTT discovery has run, the new diagnostic entity can be added to the existing card:

```yaml
- entity: sensor.free_games_beta_reporting_status
  name: Reporting status
```

The diagnostic status remains available when the publisher is running but the extension snapshot is missing or stale; its last_reported_at attribute is only a validated timestamp. Existing heartbeat, store entities, confirmed claims and notification automations retain their original state/availability semantics. Extension version and update metadata now publish independently of the feed. No blueprint re-import is required for this change. Lovelace design changes are handled in the separate dashboard project.

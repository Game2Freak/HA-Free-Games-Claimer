# Optional Home Assistant notifications and dashboard
These automations use existing beta MQTT telemetry and don't submit claims or read credentials. They work with beta.5 for the existing sensors; version alerts require the beta.6 sensors. Import the blueprint in Settings → Automations & scenes → Blueprints → Import Blueprint, using the raw GitHub URL for this file on the beta-integration branch. Create one automation per category and select your Companion app device. Use the automation's enable switch to turn each category on/off independently. No custom integration or restart required.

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
Add the notification automation entities created above to the same dashboard as toggle switches if desired. Use their actual IDs shown in Home Assistant. Don't replace an existing Lovelace dashboard wholesale.

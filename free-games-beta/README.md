# Free Games Browser (Beta)

A separate experimental Home Assistant add-on that runs a persistent Chromium desktop with the Free Game Claimer 4.4.2 extension by spin311 and contributors, pinned to a tested upstream revision.

- Open the desktop from Home Assistant on iPhone or computer using Ingress/noVNC.
- Optional direct VNC on a trusted private network or VPN.
- Optional MQTT monitoring, extension version checks, confirmed claims, store status and Companion app notification blueprint.
- Prebuilt AMD64 and ARM64 images; no local extension compilation on your Raspberry Pi.
- Persistent settings and manual store authentication; no shared profile with stable.
- Beta.8 includes the upstream Fab sign-in detection fix, Fab login/check/claim reporting and desktop startup/shutdown maintenance. Existing settings and MQTT IDs remain unchanged; three Fab sensors are added. See troubleshooting for remaining container messages.

Beta.18 adds daily/weekly claim totals and separate scheduled-run history. Beta.17 adds scheduled-run start/finish summaries and optional phone notifications. Beta.16 adds local claim-run activity monitoring. Beta.15 adds persistent upgrade decision diagnostics. Beta.14 adds an optional one-time startup upgrade check and revision-aware refresh, plus worker status. Beta.13 adds persistent observed-claim history with recorded totals and monthly/store breakdowns. Beta.12 adds confirmation-only title/store metadata for notifications, store stage timestamps and a copyable diagnostic report. Beta.11 adds independent MQTT reporting-status and version diagnostics for feed outages. Beta.10 adds versioned bundled extensions and separate automatic reporting diagnostics. Beta.9 adds a manual reporting test, local diagnostic result codes and clearer monitoring logs.

Start the add-on, open the Web UI, enable HA reporting in the bundled extension and the MQTT option if you want Home Assistant entities. Do not install a second copy of the extension or enable claiming in stable and beta simultaneously.

Read [setup, configuration and troubleshooting](DOCS.md), [release history](CHANGELOG.md) and [notification setup](../home-assistant/README.md). Direct VNC is off by default; do not expose it to the internet.

The extension is developed by [spin311 and contributors](https://github.com/spin311/epic-free-games-claim) under GPL-3.0. This unofficial wrapper adds independent GPL-3.0-only reporting. [Support upstream](https://github.com/sponsors/spin311). See [LICENSE](LICENSE) and DOCS.md for exact source details.




Beta.19 adds reported check alarm health, long-running scheduled-check warnings, per-store recorded reliability over 30 days, and latest confirmed detail per store. Existing authentication, configuration, claim history and MQTT IDs are preserved. Optional new notification categories require re-importing the existing blueprint; see DOCS.md.

Beta.20 adds a read-only health summary with per-store status groups and scoped diagnostic reasons, plus optional local storage error and no-next-alarm alerts. Existing telemetry and authentication stay unchanged. See DOCS.md.


Beta.21 bundles upstream source version 4.4.2 at commit a20f58e01d645cdda9babecbbba8e9b0a0c28664, not a verified published store release. Chrome-only build; native messaging remains optional, the extension key and data paths stay unchanged. Beta.20 is retained as the previous 4.4.1 release for rollback using a backup.

Beta.22 centralises the reviewed upstream pin and reporting revision in monitoring/upstream-lock.json, verifies the source and bundled manifest in both native CI and release builds, and adds source provenance attributes to the existing extension version sensor. No store logic, profile or notification changes.

Beta.23 adds a developer-only upstream compatibility review. It compares the locked source with the current upstream default branch, without changing the installed extension, store logic, options or profiles. See [upstream review guide](../UPSTREAM_UPDATES.md).

Beta.24 adds optional MQTT upstream source and local storage diagnostics, new opt-in source-change and low-space alerts, and [backup/recovery instructions](../RECOVERY.md). Existing profiles, options, counters and store logic are unchanged.

Beta.25 adds startup/readiness diagnostics, explicit font configuration and Openbox fallback, optional verbose VNC logs, longer one-time upgrade readiness grace and bounded MQTT reporter process recovery. The desktop page shows optional process health and restart attempts. Chromium authentication, claiming logic and history remain unchanged.

Beta.26 candidate (not released) prevents previous-browser-start snapshots from briefly appearing healthy after restart or upgrade. Wait for a new report from the current browser; no persistent extension data is removed. This is the planned final monitored feature-development candidate, with live acceptance still required.

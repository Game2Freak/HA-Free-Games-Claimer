# Home Assistant Free Games Browser

An unofficial Home Assistant wrapper for the open-source [Free Game Claimer](https://github.com/spin311/epic-free-games-claim) extension by spin311 and contributors. It runs a persistent Chromium desktop on AMD64 or ARM64 (aarch64), with access through Home Assistant Ingress or optional private-network VNC.

## Choose your release channel

| Channel | Repository URL | How the extension is installed |
|---|---|---|
| Stable | `https://github.com/Game2Freak/HA-Free-Games-Claimer` | Install the official browser extension manually; it updates independently. Supervisor builds the desktop image locally. |
| Beta | `https://github.com/Game2Freak/HA-Free-Games-Claimer#beta-integration` | Prebuilt multi-architecture image with an upstream 4.4.2 source pin and opt-in reporting overlay. |

In Home Assistant OS or a Supervisor-enabled installation, open Settings → Apps (Add-ons) → App store → Repositories. Add the appropriate URL and install the named app. Home Assistant Container and Core alone do not support add-ons. Use the **Free Games Browser (Beta)** entry from the beta repository; the stable channel is maintained on main. Do not enable claiming in both browsers simultaneously; their profiles are separate.

- [Stable documentation (main)](https://github.com/Game2Freak/HA-Free-Games-Claimer/blob/main/free-games-desktop/DOCS.md)
- [Beta documentation](free-games-beta/DOCS.md)
- [Beta changelog](free-games-beta/CHANGELOG.md)
- [Optional Home Assistant notifications and Lovelace](home-assistant/README.md)

## Features

- Persistent Chromium, manual authentication and user-controlled extension settings.
- Administrator-only Ingress/noVNC access; optional password-protected direct VNC on a trusted LAN/VPN, with configurable host port and screen resolution.
- Beta: opt-in local heartbeat, last/next check, observed store login/check/claim status, confirmed count and recent library history.
- Beta.26 candidate (not released): reject snapshots from earlier Chromium starts even if recently written; final monitored candidate, no new features or migration.
- Beta.25: explicit font configuration, Openbox menu fallback, configurable VNC verbosity, longer worker readiness grace, bounded optional MQTT reporter recovery and desktop health details.
- Beta.24: live upstream source-drift diagnostics, local storage/recovery diagnostics, optional source-change and low-space alerts, and [backup and stable-promotion guidance](RECOVERY.md).
- Beta.23: read-only upstream source compatibility review with separate pinned baseline and advisory default-branch checks.
- Beta.22: single upstream lock, source/manifest compatibility verification, release gate and version provenance attributes. See [upstream review guide](UPSTREAM_UPDATES.md).
- Beta.21: upstream source 4.4.2 at an exact reviewed commit; Chrome-only HA overlay, unchanged extension identity and profile.
- Beta.20: consolidated health summary and optional storage/missing-alarm notifications.
- Beta.19: read-only alarm/long-run diagnostics, 30-day observed per-store reliability, richer claim history and optional iPhone alerts.
- Beta.18: UTC daily/weekly claim statistics and persistent observed scheduled-run history.
- Beta.17: opt-in scheduled check start and finish summaries with separate notification categories.
- Beta.16: observational claim-run activity, active store processing and batch position.
- Beta.15: privacy-safe recorded upgrade check outcome and time in the extension and existing MQTT worker sensor.
- Beta.14: revision-aware background refresh on bundled extension upgrades, explicit worker status and optional attention notification.
- Beta.13: persistent observed confirmation history, monthly and per-store recorded totals.
- Beta.12: confirmed title/store notifications, individual store timestamps and a copyable diagnostic report.
- Beta.11: independent MQTT feed diagnostics and version metadata, with existing monitoring notifications preserved.
- Beta.10: distinguish bundled Chromium versions from upstream release versions, with background revision and schema diagnostics.
- Beta.9: in-extension reporting test and privacy-safe diagnostic results; clearer add-on/MQTT monitoring logs.
- Beta: optional MQTT discovery, extension-versus-upstream version information and update alerts; prebuilt container images for ARM64 and AMD64.
- Beta: nine independently configurable Companion app notification categories through a Home Assistant blueprint.
- Beta.7: descriptive Configuration labels and clearer Ingress store status wording. Existing options and sensor IDs are preserved.
- Beta.8: upstream 4.4.1 (Fab sign-in detection fix), Fab status/reporting, desktop startup/shutdown maintenance, explicit IPv4-only VNC and native health checks.

A desktop heartbeat is not proof of authentication or a successful claim. Recent library history may include already-owned titles; do not count it as new claims. Fab assets are monitored in beta.8; the upstream confirmed count includes confirmed game and asset claims. Fab is off by default. The browser does not bypass authentication or store restrictions. VNC is off by default and must not be exposed publicly.

## Validation and maintenance

Run `python3 -m unittest discover -s tests -v` (PyYAML required). GitHub Actions validates both native architectures. See [VALIDATION.md](VALIDATION.md) for tested and outstanding items and [release checklist](RELEASE_CHECKLIST.md) for release policy. CI does not perform account logins or purchase/claim transactions.

## License and credits

The wrapper and independent reporting overlay use GPL-3.0-only. Upstream extension copyright and GPL-3.0 licensing remain with [spin311](https://github.com/spin311) and [contributors](https://github.com/spin311/epic-free-games-claim/graphs/contributors). The beta includes the exact modified source, revision and upstream license in the image; its build recipe and reporting overlay are maintained here. The original developer deserves credit for store integrations, scheduling and claiming. This project is unofficial and unaffiliated with the stores, upstream or Home Assistant.

[Support upstream](https://github.com/sponsors/spin311) or star the original repository. See [LICENSE](LICENSE).




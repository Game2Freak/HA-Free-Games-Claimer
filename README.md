# Home Assistant Free Games Browser

Unofficial Home Assistant add-on repository for running a regular persistent
Chromium desktop, intended for the upstream
[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) extension.

## Install

This repository is a source-build add-on (no registry setup required).

1. In Home Assistant OS or a Supervisor-enabled installation, go to
   Settings → Apps (formerly Add-ons) → App store → menu → Repositories.
2. Add `https://github.com/Game2Freak/HA-Free-Games-Claimer` and reload the store.
3. Install **Free Games Browser**. The Supervisor builds the image for your architecture.
4. Start the add-on and open its web UI. Follow the setup in
   [DOCS.md](free-games-desktop/DOCS.md).

Home Assistant Container and Core alone do not support add-ons. A browser container
needs more memory and disk than a typical small add-on; monitor resource use.

## Choose a channel

- **Stable 0.2.0:** official extension, existing stable profile, local source build. This release adopts selected tested desktop improvements but does not add the monitored extension.
- **Monitored beta:** [beta repository](https://github.com/Game2Freak/HA-Free-Games-Claimer/tree/beta-integration) (`https://github.com/Game2Freak/HA-Free-Games-Claimer#beta-integration`), prebuilt image and opt-in MQTT, independent profile and history. Keep your working beta installation to retain its sessions and claim statistics. Never enable claiming in both.

## Design

- Debian Chromium desktop, running as a regular non-root user.
- noVNC desktop via Supervisor-authenticated Ingress; no published ports by default.
- Optional password-protected direct VNC with an adjustable host port for trusted
  LAN/VPN clients (e.g. Remoter Pro); configurable desktop resolution.
- Persistent browser profile at /data/home/chromium.
- AMD64 and ARM64 (Home Assistant calls ARM64 aarch64).
- No extension binaries bundled or third-party assets copied; install the
  extension directly from its official store. Upstream updates independently.
- No interception, account credential storage outside the browser profile,
  store API wrapper, or changes intended to defeat security restrictions.

## Upstream inspection

The upstream README, wxt-dev-wxt/package.json and wxt-dev-wxt/wxt.config.ts were
reviewed. At review time package version was 4.3.3, WXT/React/TypeScript, with
Chrome MV3 and optional host permissions. The official store distribution
retains its full original feature set and licensing. The wrapper is not
affiliated with upstream, Home Assistant or the game stores.

## Verification

Run `python3 -m unittest discover -s tests -v` (requires PyYAML).
GitHub Actions builds both target images on native runners and checks component
availability and nginx configuration. There are no account logins or claims
in CI. Native image validation does not prove account authentication or actual store claims. The stable 0.2.0 candidate requires live installation acceptance; beta live evidence is recorded separately on beta-integration.

## License

This wrapper is released under GPL-3.0-only. See LICENSE. Upstream extension
copyright and license remain with its contributors. See upstream's source and
license at https://github.com/spin311/epic-free-games-claim.

## Optional local installation

If you already have supported access to Home Assistant's local add-on repository
directory, copy the entire free-games-desktop directory into that local add-on
directory (typically /addons). Reload the app store and look in Local apps.
The local directory route is optional; uploading a repository is usually easier
for a phone-only setup.

## Credits and support upstream

The original [Free Game Claimer](https://github.com/spin311/epic-free-games-claim) browser extension is developed by [spin311](https://github.com/spin311) and its [contributors](https://github.com/spin311/epic-free-games-claim/graphs/contributors). They deserve credit for the store integrations, scheduling and game-claiming functionality. This independent Home Assistant wrapper only hosts the browser; it is not an official upstream product.

Please consider [sponsoring the original developer](https://github.com/sponsors/spin311), starring the original repository or reviewing the extension in its official store. The upstream extension is licensed under [GPL-3.0](https://github.com/spin311/epic-free-games-claim/blob/main/LICENSE).

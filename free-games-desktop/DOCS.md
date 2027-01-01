# Getting started

1. Install the add-on and start it. Enable **Start on boot** if desired.
2. Open **Web UI** (or the sidebar panel), then **Open browser desktop**.
3. The first browser session opens the official extension listing. If it does not,
   open https://chromewebstore.google.com/detail/free-game-claimer-for-ste/mndghaafpgiinfecbbbcppppiblmjepk
   in the desktop.
4. Read the extension's permissions and decide whether to install it.
5. Sign in manually to any of the stores you use inside this Chromium desktop.
   Complete any authentication challenges through the normal store interface.
6. Open the extension using Chromium's extensions menu. Review its settings,
   including list-only mode and the store permissions. Store features depend on
   upstream and service availability.

The five stores supported by upstream 4.3.3 are Epic Games, Steam, GOG,
Prime Gaming and IndieGala. Some activities require subscriptions, linked accounts
or additional store permissions. This wrapper does not implement their APIs,
collect credentials, or change store security controls. Use the extension only
where permitted by the relevant store terms; if a service blocks the environment,
use its supported browser or website instead.

## Persistence and security

The profile is held at /data/home/chromium inside add-on persistent storage.
Do not share backups: browser cookies, sign-in sessions and extension data can
be sensitive. Use a trusted administrator account, HTTPS for remote Home Assistant
access and the built-in Ingress by default. No host VNC or WebSocket port is
published by default. Optional direct VNC is described below.
The desktop is shared between authorized admin sessions; closing the Ingress
page does not stop Chromium. Do not close the Chromium window; stop the add-on
using Home Assistant instead.

The Chromium process runs as a non-root user with its ordinary sandbox settings.
No privileged mode, host networking, remote debugging port or extra capabilities
are requested. Home Assistant's host/container restrictions may prevent Chromium
sandbox initialization. In that case this add-on reports failure rather than
turning off the sandbox; do not weaken host protections to work around it.

## Troubleshooting

- Installation fails: check Home Assistant Supervisor's build logs and confirm
  the CPU architecture is amd64 or aarch64.
- Black display or add-on stops: check the add-on log for the failing component.
- Login fails: use the store's official supported browser or contact its support.
- Extension unavailable from the Chrome Web Store: check upstream's official
  distribution and supported browsers. The wrapper has no alternative installer.
- Login expired: use the desktop to sign in again.
- Need a fresh browser profile: first make a secure backup, then remove/reinstall
  the add-on if you understand that this can delete its persistent data.

## Optional direct VNC (Remoter Pro and other VNC clients)

Ingress continues to work regardless of the direct VNC setting. Direct VNC is off
by default and requires both explicit enablement and a host port mapping.

1. In the add-on's Configuration tab, turn on `direct_vnc`.
2. Set `vnc_password` to a unique randomly generated password of exactly eight
   ASCII letters and digits. Do not reuse a store or Home Assistant password.
   Classic VNC authentication only considers eight characters.
3. In the Network section (show disabled ports if necessary), set the host port
   for `5901/tcp` to an unused port, for example 5905. Save the configuration
   and restart the add-on. Change this host port if another add-on uses it.
4. In Remoter Pro, create a VNC connection to your Home Assistant host's local
   IPv4 address, using the chosen host port and your VNC password. Leave the
   username blank.

Both interfaces control the same desktop and browser profile. No port mapping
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

No options are required for Ingress-only use. Upstream controls all extension schedules and notices.
This wrapper does not implement Home Assistant claim notifications or sensors.

## License

Wrapper source: GPL-3.0-only (see LICENSE). The extension is a separate upstream
GPL-3.0 project, linked here rather than redistributed. Chromium, noVNC and other
Debian components retain their own licenses; see /usr/share/doc in the container.

## Credits

[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) was created by [spin311](https://github.com/spin311) and is maintained with its contributors. All game-claiming functionality belongs to that upstream project. This is an independent, unofficial Home Assistant browser wrapper. Please consider [supporting the original developer](https://github.com/sponsors/spin311).

## Checking game-claiming activity

Open the extension popup in the browser desktop to view each store’s sign-in status, errors, and claim settings. Use Claim now to run a check when desired. The extension controls the schedule, and a running add-on alone does not confirm a successful store check. The add-on log shows desktop component startup and exit failures; it does not show the extension’s claim history.

## Home Assistant running-state sensor and alerts

Home Assistant Supervisor already exposes a running-state binary sensor per add-on. In Settings → Devices & services → Entities, filter by the Home Assistant Supervisor integration and look for the Free Games Browser running entity (it may be disabled). Enable it, then add it to a dashboard. If your version does not offer the entity, continue to use the add-on's health page and logs.

Create a Home Assistant automation with the running entity changing from On to Off for two minutes and a notification action of your choice. This reports a desktop shutdown, not a failed game claim. A deliberate stop also triggers this alert; disable the automation during planned maintenance if desired.

No additional Home Assistant API privileges, credentials or exposed network ports are necessary for this sensor.

## Proposed opt-in claim reporting (not implemented)

A companion extension must receive explicit, user-enabled events from Free Game Claimer. Chromium isolates extension storage; there is no supported cross-extension status interface identified in the reviewed upstream source. Until an upstream reporting interface is available, do not infer claim success from browser health, scrape private storage, intercept store traffic or request access to cookies.

A future versioned reporting contract should include only these fields: a schema version, store identifier (Epic Games, Steam, GOG, Prime Gaming, IndieGala), event identifier, event timestamp, event type (check completed, claim result, sign-in required), outcome (success, failure, unknown), and optional game title. A schedule update may include the next planned check time. The interface should be opt-in, local-only, exclude tokens, account IDs, emails, raw URLs, redemption codes and raw errors, and never accept commands to run claims or interact with stores. Home Assistant should preserve unknown or stale status, deduplicate event identifiers and notify only on verified reports. This is a proposal, not a feature of version 0.1.3.

## 0.2.0 desktop reliability

This source-build stable candidate keeps the official browser-store extension and its existing profile at `/data/home/chromium`; it does not install the separate monitored beta extension or copy beta's authenticated sessions. It uses a private browser session bus, graceful Chromium shutdown before helper shutdown, explicit fontconfig configuration and a missing Openbox menu fallback. Host system D-Bus, UPower and virtual display warnings may still occur; do not weaken sandboxing. `verbose_vnc_logs` defaults to false to reduce routine VNC information messages; enable temporarily and restart for troubleshooting. The Ingress page shows the browser session bus and optional direct VNC process health. No additional ports or credentials are required.

### Backup and coexistence

On iPhone, create an app-inclusive Home Assistant backup before updating and wait for it to finish. Keep a protected off-device copy. Never share it because it can contain browser sessions. Stop claiming in the other browser before enabling stable claiming. The beta remains a separate installation with its own monitored extension, MQTT sensors, notifications and history. An existing authenticated stable profile is intended to persist; beta sessions cannot be assumed transferable between extension identities. If the update fails, stop the affected add-on and restore its pre-update backup using Home Assistant's supported restore interface. Do not remove existing data or copy a live profile.

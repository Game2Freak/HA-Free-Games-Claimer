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
access and the built-in Ingress only. There are no published VNC or WebSocket ports.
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

No options are required. Upstream controls all extension schedules and notices.
This wrapper does not implement Home Assistant claim notifications or sensors.

## License

Wrapper source: GPL-3.0-only (see LICENSE). The extension is a separate upstream
GPL-3.0 project, linked here rather than redistributed. Chromium, noVNC and other
Debian components retain their own licenses; see /usr/share/doc in the container.

## Credits

[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) was created by [spin311](https://github.com/spin311) and is maintained with its contributors. All game-claiming functionality belongs to that upstream project. This is an independent, unofficial Home Assistant browser wrapper. Please consider [supporting the original developer](https://github.com/sponsors/spin311).

## Checking game-claiming activity

Open the extension popup in the browser desktop to view each store’s sign-in status, errors, and claim settings. Use Claim now to run a check when desired. The extension controls the schedule, and a running add-on alone does not confirm a successful store check. The add-on log shows desktop component startup and exit failures; it does not show the extension’s claim history.

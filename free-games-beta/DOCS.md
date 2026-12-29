# Free Games Browser (Beta)

**Experimental, separate installation.** The stable browser and its profile are not modified. The pre-built image includes a pinned upstream revision with the opt-in reporting overlay. Do not install the official store extension in this beta profile. Do not enable claiming in both profiles at the same time.

1. Start the beta and open its Web UI. Wait until all desktop processes are running.
2. Open the browser desktop. Open Chromium's extensions menu and look for **Free Game Claimer (HA Monitor)**. If it is absent, visit chrome://extensions, enable Developer mode and use Load unpacked, choosing /opt/free-games-monitor/extension.
3. Open the extension popup; click **Enable HA reporting** and approve the native messaging permission. No store login is needed for the first heartbeat test.
4. Return to the beta Web UI using the Home Assistant sidebar. A report should arrive within about a minute; allow up to three minutes. If no report arrives, check that reporting is enabled and send the add-on logs (redact personal information).
5. Manually sign in to stores if desired. Complete any verification yourself. Use the upstream UI to configure store activity. The beta doesn't migrate settings or credentials. Stop the stable browser before enabling claiming in beta.
6. Restart beta and check that its profile and monitoring preference persist. Disable HA reporting and confirm the dashboard becomes stale after three minutes.

Store status is last observed, not a live proof of authentication; unknown means no observation. History includes previously owned titles. Confirmed count is the upstream counter. MQTT discovery is optional; notifications can be configured separately in Home Assistant. Supervisor's own running-state entity may be used for an existing stop alert.

The report is local and readable through administrator-only Ingress. Do not share screenshots containing private game history. The reporting adapter never reads credentials, cookies, redemption codes, or raw error messages. Disabling reporting stops future snapshots; the dashboard hides stale reports, though the last private snapshot remains in the beta profile. Uninstalling beta with data removal deletes that profile. Do not uninstall stable.

## Pre-built images

Starting with v0.2.0-beta.4, Home Assistant downloads the tested image from GitHub Container Registry rather than compiling Chromium and the extension locally. The version tag is shared by native AMD64 and ARM64 builds; Docker chooses the right architecture automatically. The browser profile remains in the existing persistent /data volume. No additional account or registry credentials should be required. The main add-on remains independently maintained.

## Optional direct VNC (Remoter Pro and other VNC clients)

Ingress continues to work regardless of the direct VNC setting. Direct VNC is off
by default and requires both explicit enablement and a host port mapping.

1. In the add-on's Configuration tab, turn on `direct_vnc`.
2. Set `vnc_password` to a unique randomly generated password of exactly eight
   ASCII letters and digits. Do not reuse a store or Home Assistant password.
   Classic VNC authentication only considers eight characters.
3. In the Network section (show disabled ports if necessary), set the host port
   for `5901/tcp` to an unused port, for example 5906 (use 5905 for stable if both are enabled). Save the configuration
   and restart the add-on. Change this host port if another add-on uses it.
4. In Remoter Pro, create a VNC connection to your Home Assistant host's local
   IPv4 address, using the chosen host port and your VNC password. Leave the
   username blank.

Both beta interfaces control the same beta desktop and browser profile (separate from stable). No port mapping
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

The beta reporting overlay retains its extension identity and persistent profile.

## Optional Home Assistant MQTT reporting

1. Have an MQTT broker (such as Mosquitto) running and the Home Assistant MQTT integration configured with discovery enabled.
2. Enable `mqtt_reporting` in the beta add-on Configuration, save and restart.
3. Keep extension HA reporting enabled. Look under Settings → Devices & services → MQTT for **Free Games Beta**. Discovery can take a couple of minutes.
4. The sensors include heartbeat, confirmed count, report/check timestamps, recent history and per-store login/check/claim states. Disabled stores are marked disabled. Sign-in is last observed; game history can include previously owned titles.

The optional reporter uses Supervisor's MQTT service information; no additional network port or manual broker credentials are needed. If the broker is unavailable it retries without interrupting Chromium or Ingress. Fresh reports expire after three minutes; MQTT sensor states expire after 90 seconds without updates. MQTT availability goes offline when the local report is stale or the reporter stops. Live state and recent game titles are not retained by the broker, but Home Assistant may record them. Discovery configurations and availability are retained. Turn the option off and restart to stop publishing; previously discovered entities may remain in Home Assistant as unavailable and can be removed manually.

## Credits and source

[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) by [spin311](https://github.com/spin311) and contributors. [Support upstream](https://github.com/sponsors/spin311). This unofficial fork preserves upstream GPL-3.0 licensing and adds an independently maintained GPL-3.0-only reporting overlay. Exact revision: 1f26522748b5125a31f576a587a3cad69e623452. Build recipe and overlay are in this repository; the exact modified source archive, upstream license and revision are also included in the image at /usr/share/doc/free-games-monitor. The build uses no additional account authentication changes.

The candidate compatibility workflow previously validated an upstream build. This beta still needs a real Home Assistant/Chromium native messaging test. Do not assume a desktop health check confirms a store check or claim.


## Extension versions and alerts (beta.6)

MQTT exposes `sensor.free_games_beta_extension_version`, `sensor.free_games_beta_upstream_version`, and `sensor.free_games_beta_extension_update` (available/current/unknown). The installed version comes from the packaged manifest. The public upstream latest-release endpoint is queried at most once every six hours on success, or every 15 minutes on failure; no credentials or private game history are sent. A newer upstream release requires a tested add-on image, not an in-place extension update. See [notification setup](../home-assistant/README.md). The beta.6 images passed native builds and anonymous public download checks; live device acceptance is still required.

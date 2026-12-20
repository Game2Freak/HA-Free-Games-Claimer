# Free Games Browser (Beta)

**Experimental, separate installation.** The stable browser and its profile are not modified. This image compiles a pinned upstream revision with the opt-in reporting overlay. It uses more disk and build time than stable. Do not install the official store extension in this beta profile. Do not enable claiming in both profiles at the same time.

1. Start the beta and open its Web UI. Wait until all desktop processes are running.
2. Open the browser desktop. Open Chromium's extensions menu and look for **Free Game Claimer (HA Monitor)**. If it is absent, visit chrome://extensions, enable Developer mode and use Load unpacked, choosing /opt/free-games-monitor/extension.
3. Open the extension popup; click **Enable HA reporting** and approve the native messaging permission. No store login is needed for the first heartbeat test.
4. Return to the beta Web UI using the Home Assistant sidebar. A report should arrive within about a minute; allow up to three minutes. If no report arrives, check that reporting is enabled and send the add-on logs (redact personal information).
5. Manually sign in to stores if desired. Complete any verification yourself. Use the upstream UI to configure store activity. The beta doesn't migrate settings or credentials. Stop the stable browser before enabling claiming in beta.
6. Restart beta and check that its profile and monitoring preference persist. Disable HA reporting and confirm the dashboard becomes stale after three minutes.

Store status is last observed, not a live proof of authentication; unknown means no observation. History includes previously owned titles. Confirmed count is the upstream counter. This beta has no additional HA API permissions, custom HA entities or automatic phone notifications. Supervisor's own running-state entity may be used for an existing stop alert.

The report is local and readable through administrator-only Ingress. Do not share screenshots containing private game history. The reporting adapter never reads credentials, cookies, redemption codes, or raw error messages. Disabling reporting stops future snapshots; the dashboard hides stale reports, though the last private snapshot remains in the beta profile. Uninstalling beta with data removal deletes that profile. Do not uninstall stable.

## Credits and source

[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) by [spin311](https://github.com/spin311) and contributors. [Support upstream](https://github.com/sponsors/spin311). This unofficial fork preserves upstream GPL-3.0 licensing and adds an independently maintained GPL-3.0-only reporting overlay. Exact revision: 75e32ba03bbbc0fe599dc6e7c5ecbe9fc04d7b07. Build recipe and overlay are in this repository; the exact modified source archive, upstream license and revision are also included in the image at /usr/share/doc/free-games-monitor. The build uses no additional account authentication changes.

The candidate compatibility workflow previously validated an upstream build. This beta still needs a real Home Assistant/Chromium native messaging test. Do not assume a desktop health check confirms a store check or claim.

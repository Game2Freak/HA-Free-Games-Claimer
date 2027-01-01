# Free Games Browser

An unofficial Home Assistant add-on providing a persistent Chromium desktop for the
[Free Game Claimer](https://github.com/spin311/epic-free-games-claim) extension.
The extension is installed by you through its official Chrome Web Store listing.

Open the desktop through Home Assistant Ingress. Store login, CAPTCHA and MFA are
manual. The browser keeps its profile in add-on data across ordinary restarts.
No store passwords or tokens are required in the add-on configuration.

0.2.0 adopts selected desktop reliability improvements from beta, including a private session bus, orderly Chromium shutdown, explicit fonts, VNC logging controls and clear configuration descriptions. The existing official extension and profile remain independent of the monitored beta. See [documentation](DOCS.md).

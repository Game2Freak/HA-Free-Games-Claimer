# Validation record

Local checks: Python source parsing, all YAML documents parsed, consistent
architecture metadata, Ingress access policy, profile configuration, and
identical GPL license copies. Four unit tests passed.

Not tested locally: image build, native Chromium startup, container sandbox
compatibility, Ingress WebSocket connection on a real Supervisor, profile
persistence across real container restarts, Chrome Web Store installation, and
store-specific authentication or claims. No Docker runtime is available in the
authoring environment. GitHub Actions includes native builds and component
checks but does not run a live Home Assistant Supervisor or authenticate to stores.

## First-device acceptance test

1. Build and start with default Home Assistant protection settings.
2. Confirm all services remain running; open Ingress from a trusted admin account.
3. Check Chromium navigation and desktop input; install the extension manually if
   desired and read its permissions.
4. Create a harmless browser bookmark, stop the add-on, start it and check the
   bookmark persists.
5. Verify no direct VNC/WebSocket port is exposed.
6. Review extension permissions, list-only mode and store terms before using it.
7. If Chromium cannot initialize its sandbox, stop and report the log; do not
   disable the sandbox or loosen host security.
Ingress URL generation also passed in a stubbed browser DOM.

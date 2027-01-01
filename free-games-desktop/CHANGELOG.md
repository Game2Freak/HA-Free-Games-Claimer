# 0.2.0

- Adopt private browser session bus and orderly Chromium-first shutdown, preserve non-root sandbox and profile.
- Explicit font configuration, missing Openbox menu fallback, known Debian shared-memory probe handling.
- Keep local VNC IPv4 loopback and separate password-protected direct VNC, add optional detailed logs and process health.
- Add human-friendly English descriptions for all options and network port, backup and coexistence guidance, native startup configuration tests.
- Keep official extension installation, slug, profile path, port and option defaults; no monitored beta overlay, MQTT IDs or automatic profile migration in stable.

# 0.1.4

- Optional password-protected direct VNC for native phone and desktop clients.
- Configurable host port via Home Assistant Network settings (off by default).
- Adjustable desktop width and height; existing profile and Ingress retained.
- Direct VNC disabled if its password is missing or invalid.

# 0.1.0

- Initial Chromium desktop and Ingress configuration.
- Persistent profile; manual installation and authentication.
- AMD64 and ARM64 image-build checks.
- Initial release candidate; live Home Assistant testing outstanding.

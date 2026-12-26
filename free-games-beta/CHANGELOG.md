# Changelog

## 0.2.0-beta.5

- Correct confirmed-claim monitoring: an unset counter reports 0, valid legacy numeric lists are summed, and malformed data stays unknown.
- Keep recent game history separate from confirmed claims. No changes to store activity, browser profile, extension ID, options, MQTT discovery entity IDs or stable.

## 0.2.0-beta.4

- Distribute validated native AMD64 and ARM64 images through a versioned GHCR manifest.
- Preserve existing profiles, options, MQTT reporting and pinned extension revision.
- Stable remains unchanged.

## 0.2.0-beta.3

- Add optional MQTT discovery and read-only sensors using existing validated extension reports.
- Keep broker failures isolated from the browser and leave reporting off by default.
- No new ports, profile or upstream revision changes.

## 0.2.0-beta.2

- Add optional password-protected direct VNC and configurable desktop resolution.
- Host port is disabled by default and adjustable (suggested 5906 to avoid stable's 5905).
- Retain separate beta profile, Ingress and opt-in reporting; no upstream revision change.

## 0.2.0-beta.1

- Separate beta profile and administrative Ingress dashboard.
- Pinned upstream extension with optional local reporting.
- Live native messaging and Home Assistant installation require testing.


# HA reporting preview — development only

This independently maintained GPL-3.0-only overlay is for [Free Game Claimer](https://github.com/spin311/epic-free-games-claim), developed by [spin311](https://github.com/spin311) and contributors. Please [support the original developer](https://github.com/sponsors/spin311). Upstream's licence and source must accompany every distributed build.

The overlay adds a separate unpacked Chromium extension identity, an optional native-messaging permission, an opt-in popup toggle, and a one-minute read-only snapshot. The local receiver accepts only the fixed extension origin and a strict bounded report schema. It does not expose a TCP port, invoke game-store actions, change upstream authentication or read cookies, URLs, redemption codes, raw errors, account identifiers or unrelated browser data. It records last-observed sign-in state (not a real-time guarantee), check and claim health separately, last/next scheduled check, confirmed count and a bounded library history. That history includes previously owned games, not just new claims.

The fork needs fresh configuration and must not run alongside the official extension with both claiming enabled. No migration or automatic claim activation is provided. Keep 0.1.3 and the official extension untouched until a reviewed, tested installation path exists. The preview does not yet register the native host in the Home Assistant container, connect its status to Ingress or generate HA entities/notifications. Those are the next integration steps.

## Compatibility checks

The Python overlay checks exact insertion anchors and known storage keys; unexpected upstream changes fail instead of editing a near match. The workflow fetches the current upstream default branch daily, runs synthetic reporting checks, upstream type checks, unit tests and Chrome build, then saves a candidate plus its exact upstream revision and complete modified source. There are no live sign-ins or claims. It never automatically replaces a working extension or publishes an add-on release. Scheduled runs are active only once the workflow is on the repository default branch. Review changes and test native messaging in a local test profile before accepting a candidate.

Local development:
- node monitoring/test_snapshot.mjs
- python3 monitoring/prepare.py /path/to/clean/upstream (compatibility check only)
- python3 monitoring/prepare.py /path/to/clean/upstream --apply
- Build using upstream's standard npm ci, npm run compile, npm test, npm run build commands in wxt-dev-wxt.

The native host is a development component. Its install method refuses root, writes a Chromium native host manifest scoped to the independent extension ID and saves validated snapshots under the local browser user's home directory. It is not installed by v0.1.3. The native host and prepare.py must remain in the same directory because the public key is shared. Disable reporting whenever desired; earlier snapshots remain locally and should be treated as stale. No upstream automation policy changes are included in this overlay.

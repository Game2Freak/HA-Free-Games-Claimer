# Stable 0.2.0 candidate

The stable channel preserves its official browser-store extension, slug and persistent profile. It adopts selected desktop reliability improvements validated in beta rather than replacing stable with the monitored extension. The existing monitored beta has a separate extension identity and profile, MQTT sensors and history; do not enable claiming in both. See [monitored development record](https://github.com/Game2Freak/HA-Free-Games-Claimer/blob/beta-integration/PROJECT_STATUS.md) after the final monitored candidate is merged. No live stable 0.2.0 test yet; use a protected app-inclusive backup and verify the actual profile and logs before stable use. Native CI does not prove game-store transactions; no automatic migration or restore is promised.

## Candidate validation — 1 January 2027

[Repository 53176148680](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176148680) and [PR 53176174853](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53176174853) passed static and both native ARM64/AMD64 builds, including mocked startup configuration tests. No live stable installation initiated. Merge only on explicit approval; source-build add-on will be advertised at 0.2.0 after merge (no registry publication required). Stable version 0.1.4 remains installed and available until then. Do not run simultaneous claiming.

## Published — 1 January 2027

PR #24 merged at `1aace54be231d4524d23dcf63d862f87e76b1249`; [post-merge validation 53184830639](https://github.com/Game2Freak/HA-Free-Games-Claimer/actions/runs/53184830639) passed. Stable 0.2.0 is published via the source-build repository; no live installation initiated. Existing stable 0.1.4 and monitored profiles remain separate. User authorised publication after validation without additional confirmation; do not automatically install. Feature development concludes after live acceptance; maintenance releases only.

## Installation confirmation — 1 January 2027

Home Assistant confirmed installed stable 0.2.0, current, auto-updates off. Supervisor local ARM64 build finished and update succeeded at 19:19 GMT. Supervisor reported legacy build.yaml schema/deprecation warnings but built with defaults; this is a future maintenance task. Old stable local image cleaned up by Supervisor: use an app-inclusive backup and supported restore, not an assumed local image. No stable app runtime log in inspected window; authentication/desktop operation remain unverified. Monitored beta.26 separately installed and healthy. Feature development closed; maintenance releases only as justified.

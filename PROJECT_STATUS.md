# Free Games Browser — feature close-out

## Supported channels

- Stable desktop: main, existing slug `free_games_desktop`, official browser-store extension, independent browser profile. Stable 0.1.4 installed; 0.2.0 desktop reliability release is published. It does not expose the beta's custom MQTT integration.
- Monitored channel: beta-integration, existing slug `free_games_beta`, exact reviewed upstream 4.4.2 source a20f58e01d645cdda9babecbbba8e9b0a0c28664, opt-in HA reporting, independent profile. Beta.25 installed and working; Beta.26 published as the final monitored feature candidate. Keep this installation for existing history and authenticated sessions.

Do not run claiming in both profiles. A mutually compatible automatic profile transfer, full unattended rollback, Safari extension and a monitored stable migration have not been implemented. The official extension identity differs from the monitored bundle; never copy live profile files or silently replace the official extension. The monitored channel name/version can be reconsidered after live acceptance but must preserve its repository URL, slug, extension ID and data. No new feature betas are planned after Beta.26 unless a real defect or upstream change requires one.

## Validated evidence and final gates

- Beta.22 actual scheduled run finished with six successful store outcomes and Epic PAYDAY 3 confirmation; counter 8.
- Beta.24 live source-head lookup and disk/profile/history presence diagnostics worked.
- Beta.25 live current worker, all six enabled stores signed in/check OK, count 8 and three observed run rows retained. Native build tests passed; transient Chromium startup warnings remain (Fontconfig, D-Bus/UPower, DPMS, GPU/WidgetHost and worker startup), with a current worker seconds later.
- Verify Beta.26 startup/reporting and at least one genuine scheduled check without repeatedly restarting; verify user receipt of enabled notifications and optional VNC access.
- Optional reporter crash recovery tested in native mocked tests; real crash and backup restoration are unverified. Do not deliberately interrupt live claiming just to test recovery. Backups required before upgrades.
- Stable 0.2.0 candidate preserves official extension/user-data path, adds selected proven desktop hardening; native build and user acceptance required before considering stable reliable.
- Keep stable and monitored release artefacts, changelogs and review guidance. Later maintenance: upstream source-change alert → compatibility review → native tests → immutable image publication → public pulls → activation. Keep add-on auto-updates under user control.

## Published — 1 January 2027

Stable 0.2.0 and monitored beta.26 are published, both passed native ARM64/AMD64. Beta.26 also passed anonymous pulls. User preference: publish validated releases without additional confirmation; do not initiate automatic live installs. Live acceptance pending, then maintenance mode; do not intentionally restart during claiming or migrate profiles.

## Installation confirmation — 1 January 2027

Both stable 0.2.0 and monitored beta.26 installed and current at 19:34 GMT. Beta startup boundary worked; worker revision 26 and full feed healthy, all six stores signed in/check OK, count 8/history retained. Stable local ARM64 build succeeded; stable runtime not tested. Next monitored check 2 January 07:17 GMT. Maintain current installation; feature-development phase closed, remaining live acceptance can be observed without forced restarts. See VALIDATION.md for limitations. Legacy stable build.yaml deprecation/schema warnings and non-fatal Chromium startup warnings are maintenance items, not proof of a functional failure.

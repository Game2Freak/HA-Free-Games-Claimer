# Release checklist (both channels)

Use this checklist for every release. Stable and beta are independent; test experimental changes in beta before promotion.

- [ ] Read the current branch, installed version and upstream release; record the exact upstream pin for the beta. For beta.22+, use the [upstream review guide](UPSTREAM_UPDATES.md) and reviewed lock; match RELEASE_VERSION revision before publication.
- [ ] Preserve slug, profile, extension identity, existing option defaults, authentication and existing MQTT IDs unless an explicit migration is approved.
- [ ] Cover every option and published port in `translations/en.yaml`; explain purpose, default, validation limits, restart requirement and network/security implications. Stable must acquire translations before its next release.
- [ ] Update repository README, add-on README, DOCS.md, CHANGELOG.md and VALIDATION.md; include feature descriptions, dependencies, setup and troubleshooting, known limitations, upstream credits and GPL licensing.
- [ ] Test syntax, translation keys against config schema, report validation and functionality in scope. Do not invent test results.
- [ ] Run native AMD64 and ARM64 builds. For GHCR releases, publish immutable version tags, verify anonymous native downloads on both architectures, then activate the new version in config.yaml. Never replace an existing tag.
- [ ] Follow [backup and recovery guidance](RECOVERY.md). Preserve previous images and back up app data before upgrade; don't remove working profiles to roll back.
- [ ] Confirm live device health, version, authentication/status, claim counter and relevant new features after install. Record whether actual mobile notifications were received.
- [ ] Provide a Lovelace handover only when entity or dashboard changes are needed; use verified IDs. No dashboard edits in this add-on repository.

The prebuilt beta and stable currently have different extension distribution methods and configuration options. Do not promote beta wholesale into main.

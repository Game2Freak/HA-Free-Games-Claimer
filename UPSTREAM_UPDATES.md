# Reviewing upstream updates (beta only)

The beta bundles a reviewed **source commit** of [Free Game Claimer](https://github.com/spin311/epic-free-games-claim) by spin311 and contributors (GPL-3.0). It does not automatically install arbitrary upstream commits or change store authentication logic. The upstream published GitHub release reported by MQTT may be older than the reviewed source.

## One lock file

`free-games-beta/monitoring/upstream-lock.json` contains upstream package version, full 40-character Git commit SHA and the positive overlay revision. The Docker build fetches only that commit, checks the actual Git SHA and package version, and applies the fail-closed overlay. Both native CI jobs and publication use the same bundle verifier; no duplicate hardcoded upstream version or worker filename. The published image contains the lock, exact upstream revision and modified source archive and licence.

## Review workflow

1. Inspect the upstream release or source commit and its diff. Keep the known working pin until the change is reviewed; note whether it is a published release or a source-only candidate.
2. On a separate beta candidate branch, edit the lock to the exact reviewed commit and source package version, increment the overlay revision. Do not change stable or the advertised add-on version.
3. Fetch the commit in a clean checkout. Run `python3 free-games-beta/monitoring/upstream_lock.py validate-source /path/to/checkout` and `python3 free-games-beta/monitoring/prepare.py /path/to/checkout` (without --apply) to validate the overlay anchors. If an anchor changes, inspect and adapt only reporting integration, fail closed otherwise. Never automatically weaken browser permissions or authentication.
4. Run the monitoring, manifest and presentation tests and native ARM64/AMD64 image workflows. The image verifier checks the expected source commit, manifest version, fixed extension identity, optional (not required) native messaging, worker and upgrade assets, upstream license and source archive.
5. Only after explicit approval, set RELEASE_VERSION in beta-publish.yml to the intended beta version matching the lock revision, then merge or push to beta-integration. The publish job rejects mismatched revision before building, never overwrites a versioned manifest, and must complete native public download verification before version activation in config.yaml. Keep previous images; back up data before install.
6. Verify live worker, user sign-in, actual scheduled-store check/claim and alerts on the Pi. Do not promote to stable until the relevant live evidence is recorded.

No schedule automatically tracks upstream main or publishes unreviewed code. GitHub scheduled workflows generally need to be on the default branch; this project keeps stable separate. The existing MQTT release update alert remains available as a notification to review upstream changes. Use this checklist for every later upstream upgrade.

## Home Assistant

The existing extension version sensor exposes the reviewed source version, exact commit, overlay revision, expected bundle version and reported latest published upstream release as attributes. The state is still the actual parsed bundled upstream version, not a guess based on the lock. No account data is exposed.

## Read-only compatibility review (beta.23)

On pushes to `beta-*` branches changing the reporting overlay or review workflow, **Review upstream compatibility** has two independent jobs: `baseline` checks the precise lock commit and package version in a clean checkout; `latest` checks the upstream repository default-branch HEAD (not necessarily a published release). See the job summaries for source version, exact commit, pinned version/commit, overlay revision, anchor result and number of planned files. The current-head job is advisory: an anchor check failure requests maintainer review, and a pass is not approval or a guarantee of runtime compatibility. The workflow does not compile or execute upstream code, modify source, edit the lock, publish images or install anything. A source-only change can have the same version number. No scheduled or default-branch change is introduced.

To reproduce locally: `python3 free-games-beta/monitoring/review_upstream.py /path/to/clean/upstream --baseline` for the locked checkout; omit `--baseline` for an advisory candidate. Review the actual diff before selecting a new pin, then run the full native build and live acceptance checklist. Incompatible or non-clean checkouts exit nonzero. This is a structural check only, not a replacement for TypeScript compilation, browser tests, security review or genuine scheduled claims.

Publication retries transient staging-image uploads up to three times. If a workflow fails before manifest creation, start a new full publication run so both platform staging tags share the same run and attempt. Never overwrite an existing release tag.

## Live source-change detection (beta.24 candidate; not released)

When optional MQTT monitoring is enabled, the add-on checks the public GitHub default-branch commit independently of the latest published release, about every six hours on success and every 15 minutes after failure. The source status is current, review_required (different commit, not necessarily newer), or unknown on a failed/invalid response. Attributes distinguish current lookup from the last successful SHA. No account data is sent; no source code is downloaded or installed. A new source SHA is a review signal, not release approval. The optional source-change notification alerts on a transition between known distinct successful SHAs, excluding the pinned SHA; initial discovery and restart without a previous known SHA are deliberately silent. See the separate CI review and native build checklist before changing the pin.

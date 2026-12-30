#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Apply the maintained reporting overlay to a clean upstream checkout, or fail closed."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Increase for every released bundled overlay, even if upstream is unchanged.
OVERLAY_REVISION = 14
PUBLIC_KEY = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAt6rsB5qKWQZt3kfO/YtZLee/8vCbpzKzRfIlAwBPuiUMCqUmyTcC7LnSPvN0qIXdPgAcMAi9WfFfRR0pa/Tcm7naiRxK4lJrYR4/fnmvweaL7oNcBGjByqTlXGExRip/nWhz7AekQv2RdpQTfoeq7xLE3QoFXqZeL468qzQFfjL4fQ1caia8wMcNdb+DvvwvdebWpTLoYcP3wz1oFiz2AvXP/BFUrAjn70skb0vmzf+X1i+GO+p/vtn19ffrq/Cn2nhGhZpWEm+NeAC3Oco7XFLM/9h+icS1E+CIMjhqXmLDGX1YO+aCc+9G5WMVumYibPDww+5MnsLZlZgx1f/VxwIDAQAB"

def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Upstream compatibility anchor changed: {before!r}")
    return text.replace(before, after, 1)

def plan(root):
    src = root / "wxt-dev-wxt"
    checks = {
        "entrypoints/utils/loginState.ts": ["epicLoggedIn","steamLoggedIn","gogLoggedIn","indieGalaLoggedIn","primeGamingLoggedIn","fabLoggedIn"],
        "entrypoints/utils/health.ts": ["epicHealth","steamHealth","gogHealth","indieGalaHealth","primeGamingHealth","fabHealth","lastOkAt","lastError","ClaimHealth"],
        "entrypoints/enums/platforms.ts": ['Fab = "Fab"'],
        "entrypoints/background.ts": ['"fabCheck"'],
        "entrypoints/utils/claimHistory.ts": ['"claimHistory"', "claimedAt", "title", "platform"],
        "entrypoints/utils/newGames.ts": ['"lastCheckAt"'],
        "entrypoints/utils/confirmedClaims.ts": ['"counter"'],
        "entrypoints/utils/scheduling.ts": ["ALARM_NAME", "FIRST_CLAIM_ALARM", "OFFLINE_RETRY_ALARM"],
    }
    for rel, anchors in checks.items():
        data = (src / rel).read_text()
        if any(a not in data for a in anchors):
            raise ValueError(f"Upstream data contract changed: {rel}")
    changes = {}
    manifest = src / "wxt.config.ts"
    data = manifest.read_text()
    if "key:" in data:
        raise ValueError("Review existing manifest key before applying")
    data = replace_once(data, "name: '__MSG_extName__',", "name: 'Free Game Claimer (HA Monitor)',\n    key: '"+PUBLIC_KEY+"',")
    data = replace_once(data, "optional_permissions: ['notifications'],", "optional_permissions: ['notifications', 'nativeMessaging'],")
    changes[manifest] = data
    background = src / "entrypoints/background.ts"
    changes[background] = 'import {installHAMonitor} from "./utils/haBridge";\n' + replace_once(background.read_text(), "  main() {", "  main() {\n    installHAMonitor();")
    # Observe the existing confirmation path only, after its counter write succeeds.
    # Never add an extra store request or change authentication/claim decisions.
    confirmed = src / "entrypoints/utils/confirmedClaims.ts"
    data = confirmed.read_text()
    data = replace_once(data,
        "async function addToClaimHistory(claim: ClaimConfirmed, url: string | undefined, now: Date): Promise<void> {",
        "async function addToClaimHistory(claim: ClaimConfirmed, url: string | undefined, now: Date): Promise<ReturnType<typeof claimRecord>> {")
    data = replace_once(data, "        return;\n    }\n    await updateStorageItem<unknown>(CLAIM_HISTORY_KEY, (stored) => addClaimRecord(readClaimHistory(stored), record));",
        "        return null;\n    }\n    await updateStorageItem<unknown>(CLAIM_HISTORY_KEY, (stored) => addClaimRecord(readClaimHistory(stored), record));\n    return record;")
    data = replace_once(data,
        '    await addToClaimHistory(claim, url, now).catch((error: unknown) => logError("claimHistory", error, now));',
        '    let confirmedTitle = claim.title;\n    await addToClaimHistory(claim, url, now).then(record => { if (record) confirmedTitle = record.title; }).catch((error: unknown) => logError("claimHistory", error, now));')
    data = replace_once(data,
        '    await updateStorageItem<unknown>("counter", (stored) => readCounter(stored) + 1);',
        '    const total = await updateStorageItem<unknown>("counter", (stored) => readCounter(stored) + 1);\n'
        '    try {\n'
        '        if (await getStorageItem(HA_MONITOR_KEY) === true) {\n'
        '            const recordedAt = new Date().toISOString();\n'
        '            await updateStorageItem<unknown>(CONFIRMED_KEY, stored => appendConfirmation(stored, total, claim.platform, confirmedTitle, recordedAt));\n'
        '        }\n'
        '    } catch { console.warn("HA monitoring: confirmation detail unavailable"); }')
    changes[confirmed] = 'import {KEY as HA_MONITOR_KEY, CONFIRMED_KEY, appendConfirmation} from "./haSnapshot";\n' + data
    popup = src / "entrypoints/popup/App.tsx"
    changes[popup] = 'import MonitorSwitch from "../utils/haMonitorSwitch";\n' + replace_once(popup.read_text(), "<Footer/>", "<MonitorSwitch/>\n            <Footer/>")
    for source, dest in [("snapshot.ts","haSnapshot.ts"), ("diagnostics.ts","haDiagnostics.ts"), ("bridge.ts","haBridge.ts"), ("MonitorSwitch.tsx","haMonitorSwitch.tsx")]:
        target = src / "entrypoints/utils" / dest
        if target.exists():
            raise ValueError(f"Overlay already exists: {target}")
        content = (ROOT / source).read_text()
        if source == "diagnostics.ts":
            content = replace_once(content, "/* BUILD_REVISION */ 0", str(OVERLAY_REVISION))
        changes[target] = content
    return changes

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream",type=Path)
    parser.add_argument("--apply",action="store_true")
    args = parser.parse_args()
    changes = plan(args.upstream)
    if args.apply:
        for path, content in changes.items():
            path.write_text(content)
    print(f"{'Applied' if args.apply else 'Verified'} {len(changes)} overlay files")




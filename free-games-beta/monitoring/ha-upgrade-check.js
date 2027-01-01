// SPDX-License-Identifier: GPL-3.0-only
// Local extension-owned page, opened only once when the add-on bundle changes.
const READY = "haMonitorWorkerReadyV1";
const ATTEMPT = "haMonitorUpgradeRefreshV1";
const OUTCOME = "haMonitorUpgradeOutcomeV1";

export async function checkUpgrade(api, show, sleep, now = Date.now) {
    const version = api.runtime.getManifest().version;
    const revision = Number(version.split(".").at(-1));
    if (!/^\d+\.\d+\.\d+\.\d+$/.test(version) || !Number.isInteger(revision) || revision < 1 || revision > 65535) {
        show("Cannot verify the bundled version. Use Reporting diagnostics."); return "unknown";
    }
    const record = result => ({version, result, checkedAt: new Date(now()).toISOString()});
    // Preserve evidence of a requested reload when Chrome reopens this tab.
    // Diagnostics must never cause an additional reload or disrupt a ready worker.
    async function finish(value, result, text, status) {
        if (!(value[OUTCOME]?.version === version && ["refresh_requested", "error"].includes(value[OUTCOME]?.result))) {
            try { await api.storage.local.set({[OUTCOME]: record(result)}); } catch { /* best effort */ }
        }
        show(text);
        return status;
    }
    try {
        // Give slower ARM64 starts up to 30 seconds before considering a reload.
        for (let n = 0; n < 16; n++) {
            const value = await api.storage.local.get([READY, ATTEMPT, OUTCOME, "isClaiming"]);
            const ready = value[READY];
            const age = now() - ready?.at;
            if (ready?.revision === revision && Number.isFinite(age) && age >= 0 && age <= 120000) {
                return finish(value, "already_current", "The updated background worker is ready. No refresh needed.", "ready");
            }
            if (value[ATTEMPT] === version) {
                return finish(value, "already_attempted", "Refresh already attempted for this version. Check Reporting diagnostics if needed.", "attempted");
            }
            if (n < 15) await sleep(2000);
        }
        // Do not interrupt an ongoing (or uncertain/stale) upstream claim run.
        // The stored marker is conservative; leave a manual decision if it is set.
        const final = await api.storage.local.get([READY, ATTEMPT, OUTCOME, "isClaiming"]);
        const age = now() - final[READY]?.at;
        if (final[READY]?.revision === revision && Number.isFinite(age) && age >= 0 && age <= 120000) {
            return finish(final, "already_current", "The updated background worker is ready. No refresh needed.", "ready");
        }
        if (final[ATTEMPT] === version) {
            return finish(final, "already_attempted", "Refresh already attempted for this version. Check Reporting diagnostics if needed.", "attempted");
        }
        if (final.isClaiming === true) {
            return finish(final, "claim_in_progress", "A store claim may be in progress. Automatic refresh skipped; check Reporting diagnostics later.", "busy");
        }
        // Persist the guard before reload; never clear storage or prompt a new login.
        await api.storage.local.set({[ATTEMPT]: version, [OUTCOME]: record("refresh_requested")});
        show("Refreshing the extension once. Close this tab after the refresh.");
        api.runtime.reload();
        return "refresh";
    } catch {
        try { await api.storage.local.set({[OUTCOME]: record("error")}); } catch { /* storage unavailable */ }
        show("Automatic refresh could not be verified. Use Reporting diagnostics."); return "error";
    }
}
if (typeof document !== "undefined" && typeof chrome !== "undefined") {
    void checkUpgrade(chrome, text => { document.getElementById("status").textContent = text; },
        ms => new Promise(resolve => setTimeout(resolve, ms)));
}

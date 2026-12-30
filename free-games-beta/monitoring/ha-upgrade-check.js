// SPDX-License-Identifier: GPL-3.0-only
// Local extension-owned page, opened only once when the add-on bundle changes.
const READY = "haMonitorWorkerReadyV1";
const ATTEMPT = "haMonitorUpgradeRefreshV1";

export async function checkUpgrade(api, show, sleep, now = Date.now) {
    const version = api.runtime.getManifest().version;
    const revision = Number(version.split(".").at(-1));
    if (!/^\d+\.\d+\.\d+\.\d+$/.test(version) || !Number.isInteger(revision) || revision < 1 || revision > 65535) {
        show("Cannot verify the bundled version. Use Reporting diagnostics."); return "unknown";
    }
    try {
        for (let n = 0; n < 5; n++) {
            const value = await api.storage.local.get([READY, ATTEMPT, "isClaiming"]);
            const ready = value[READY];
            const age = now() - ready?.at;
            if (ready?.revision === revision && Number.isFinite(age) && age >= 0 && age <= 120000) {
                show("The updated background worker is ready. No refresh needed."); return "ready";
            }
            if (value[ATTEMPT] === version) {
                show("Refresh already attempted for this version. Check Reporting diagnostics if needed."); return "attempted";
            }
            if (n < 4) await sleep(2000);
        }
        // Do not interrupt an ongoing (or uncertain/stale) upstream claim run.
        // The stored marker is conservative; leave a manual decision if it is set.
        const final = await api.storage.local.get([READY, ATTEMPT, "isClaiming"]);
        const age = now() - final[READY]?.at;
        if (final[READY]?.revision === revision && Number.isFinite(age) && age >= 0 && age <= 120000) {
            show("The updated background worker is ready. No refresh needed."); return "ready";
        }
        if (final[ATTEMPT] === version) {
            show("Refresh already attempted for this version. Check Reporting diagnostics if needed."); return "attempted";
        }
        if (final.isClaiming === true) {
            show("A store claim may be in progress. Automatic refresh skipped; check Reporting diagnostics later."); return "busy";
        }
        // Persist the guard before reload; never clear storage or prompt a new login.
        await api.storage.local.set({[ATTEMPT]: version});
        show("Refreshing the extension once. Close this tab after the refresh.");
        api.runtime.reload();
        return "refresh";
    } catch {
        show("Automatic refresh could not be verified. Use Reporting diagnostics."); return "error";
    }
}
if (typeof document !== "undefined" && typeof chrome !== "undefined") {
    void checkUpgrade(chrome, text => { document.getElementById("status").textContent = text; },
        ms => new Promise(resolve => setTimeout(resolve, ms)));
}

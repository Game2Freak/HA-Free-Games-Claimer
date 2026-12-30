// SPDX-License-Identifier: GPL-3.0-only
import {useEffect, useState} from "react";
import {browser} from "wxt/browser";
import {KEY, KEYS, snapshot} from "./haSnapshot";
import {DIAGNOSTIC_KEY, BACKGROUND_KEY, OVERLAY_REVISION, UPGRADE_KEY, upgradeOutcome, type UpgradeOutcome, type Diagnostic} from "./haDiagnostics";
import {runReport, ACCEPTED_KEY, ALARM} from "./haBridge";
const descriptions: Record<Diagnostic["code"], string> = {
    accepted: "Accepted by the local add-on",
    disabled: "Reporting is disabled",
    permission_missing: "Native messaging permission is missing",
    preference_error: "Could not read reporting preference",
    permission_error: "Could not check reporting permission",
    snapshot_error: "Could not create the monitoring report",
    native_unreachable: "No response from the local native host",
    native_rejected: "Native host did not acknowledge the report",
    invalid_frame: "Native host rejected the message format",
    invalid_report: "Native host rejected the report data",
    report_fields_mismatch: "Report fields are incompatible",
    unsupported_schema: "Unsupported report schema",
    legacy_store_set: "Old five-store reporting worker; reload the extension",
    store_set_mismatch: "Store list is incompatible",
    invalid_timestamp: "Invalid report timestamp",
    invalid_count: "Invalid confirmed count",
    invalid_store: "Invalid store state",
    invalid_status: "Invalid check or claim state",
    invalid_history: "Invalid library history",
    invalid_confirmed_claims: "Invalid confirmed claim details",
    invalid_worker_revision: "Invalid background revision",
    invalid_upgrade_check: "Invalid upgrade check diagnostics",
    invalid_run_activity: "Invalid run activity diagnostics",
    invalid_run_events: "Invalid scheduled run diagnostics",
    write_failed: "Native host could not save its report",
    unexpected_caller: "Native host rejected the caller",
    host_error: "Unexpected native host error",
};
const upgradeLabels: Record<UpgradeOutcome["result"], string> = {
    already_current: "Worker already current — no refresh needed",
    refresh_requested: "Refresh requested — check background revision for confirmation",
    already_attempted: "Refresh already attempted",
    claim_in_progress: "Skipped — a claim may be in progress",
    error: "Upgrade check could not complete",
};
const displayTime = (value?: string) => value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString() : "Not recorded";
export default function MonitorSwitch() {
    const [on,setOn] = useState(false);
    const [allowed,setAllowed] = useState<boolean | null>(null);
    const [alarm,setAlarm] = useState<string>("Unknown");
    const [diagnostic,setDiagnostic] = useState<Diagnostic>();
    const [upgrade,setUpgrade] = useState<UpgradeOutcome | null>(null);
    const [background,setBackground] = useState<Diagnostic>();
    const [lastAccepted,setLastAccepted] = useState<string>();
    const [message,setMessage] = useState("");
    const [ready,setReady] = useState(false);
    const [working,setWorking] = useState(false);
    const [copyReport,setCopyReport] = useState("");
    async function refresh() {
        try {
            const value = await browser.storage.local.get([KEY, DIAGNOSTIC_KEY, BACKGROUND_KEY, ACCEPTED_KEY, UPGRADE_KEY]);
            setOn(value[KEY] === true);
            setUpgrade(upgradeOutcome(value[UPGRADE_KEY], browser.runtime.getManifest().version));
            setDiagnostic(value[DIAGNOSTIC_KEY] as Diagnostic | undefined);
            setBackground(value[BACKGROUND_KEY] as Diagnostic | undefined);
            setLastAccepted(value[ACCEPTED_KEY] as string | undefined);
            setAllowed(await browser.permissions.contains({permissions:["nativeMessaging"]}));
            setReady(true);
            try {
                const next = await browser.alarms.get(ALARM);
                setAlarm(next ? displayTime(new Date(next.scheduledTime).toISOString()) : "Not scheduled");
            } catch { setAlarm("Unable to read schedule"); }
        } catch { setMessage("Unable to load reporting diagnostics."); }
    }
    useEffect(() => {
        const changed = () => { void refresh(); };
        const storageChanged = (changes: Record<string, unknown>, area: string) => {
            if (area === "local" && [KEY, DIAGNOSTIC_KEY, BACKGROUND_KEY, ACCEPTED_KEY, UPGRADE_KEY].some(key => key in changes)) changed();
        };
        browser.storage.onChanged.addListener(storageChanged);
        browser.permissions.onAdded.addListener(changed);
        browser.permissions.onRemoved.addListener(changed);
        void refresh();
        return () => {
            browser.storage.onChanged.removeListener(storageChanged);
            browser.permissions.onAdded.removeListener(changed);
            browser.permissions.onRemoved.removeListener(changed);
        };
    }, []);
    async function toggle() {
        setWorking(true);
        try {
            if ((!on || !allowed) && !await browser.permissions.request({permissions:["nativeMessaging"]})) {
                setMessage("Reporting permission not granted."); return;
            }
            await browser.storage.local.set({[KEY]: !on || !allowed});
            setMessage(on && allowed ? "Reporting disabled. Earlier reports may remain on the local host." : "Reporting enabled.");
            await refresh();
        } catch { setMessage("Could not change reporting preference."); }
        finally { setWorking(false); }
    }
    async function test() {
        setWorking(true);
        try {
            const result = await runReport("manual");
            await refresh();
            setDiagnostic(result);
            setMessage(descriptions[result.code] + ". This checks monitoring only, not MQTT delivery or game claims.");
        } catch { setMessage("Could not run the reporting test."); }
        finally { setWorking(false); }
    }
    async function prepareDiagnosticReport() {
        try {
            const value = snapshot(await browser.storage.local.get(KEYS), new Date().toISOString(), null);
            const report = JSON.stringify({
                version: browser.runtime.getManifest().version,
                reportingEnabled: on, permissionGranted: allowed,
                lastAttempt: diagnostic ? {at: diagnostic.attemptedAt, code: diagnostic.code} : null,
                lastAutomaticAttempt: background ? {at: background.attemptedAt, code: background.code, revision: background.overlayRevision ?? null} : null,
                upgradeCheck: upgrade,
                generatedAt: value.reportedAt,
                stores: value.stores,
            }, null, 2);
            setCopyReport(report);
            setMessage("Diagnostic report ready. Use Copy report, or select the text.");
        } catch { setMessage("Could not prepare diagnostic report."); }
    }
    async function copyDiagnosticReport() {
        try {
            await navigator.clipboard.writeText(copyReport);
            setMessage("Diagnostic report copied.");
        } catch { setMessage("Clipboard unavailable. Select and copy the report text instead."); }
    }
    return <section aria-label="Home Assistant reporting">
        <h3>Home Assistant reporting</h3>
        <p>Optional local reporting: store status, timestamps and game/asset titles only. Diagnostics contain no account details or raw errors.</p>
        <button type="button" disabled={!ready || working} onClick={() => void toggle()}>{on ? allowed === false ? "Grant reporting permission" : "Disable HA reporting" : "Enable HA reporting"}</button>
        <p>Reporting: {on ? "Enabled" : "Disabled"} · Permission: {allowed === null ? "Unknown" : allowed ? "Granted" : "Missing"}</p>
        <button type="button" disabled={!ready || working} onClick={() => void test()}>{working ? "Please wait…" : "Test reporting now"}</button>
        <p role="status">{message}</p>
        <details open>
            <summary>Reporting diagnostics</summary>
            <p>Upstream extension: {browser.runtime.getManifest().version_name ?? browser.runtime.getManifest().version}</p>
            <p>Bundled version: {browser.runtime.getManifest().version} · Reporting revision: {OVERLAY_REVISION}</p>
            <p>Last automatic attempt: {displayTime(background?.attemptedAt)} ({background ? descriptions[background.code] ?? "Unknown result" : "not recorded"})</p>
            <p>Upgrade check: {upgrade ? upgradeLabels[upgrade.result] : "Not recorded for this version"}</p>
            {upgrade && <p>Upgrade checked: {displayTime(upgrade.checkedAt)}</p>}
            <p>Background revision: {background?.overlayRevision ?? "Not recorded"}</p>
            {background && background.overlayRevision !== OVERLAY_REVISION && <p>Background reporting revision differs. Reload the extension without removing it.</p>}
            <p>Last attempt: {displayTime(diagnostic?.attemptedAt)} ({diagnostic?.source ?? "not recorded"})</p>
            <p>Result: {diagnostic ? descriptions[diagnostic.code] ?? "Unknown result" : "No attempt recorded"} {diagnostic ? "(" + diagnostic.code + ")" : ""}</p>
            <button type="button" disabled={working} onClick={() => browser.runtime.reload()}>Refresh extension (keep profile)</button>
            <p>Next monitoring alarm: {alarm}</p>
            <p>Last native acceptance: {displayTime(lastAccepted)}</p>
            {diagnostic?.scheduleAvailable === false && <p>Next-check schedule unavailable; reporting continues.</p>}
            <button type="button" onClick={() => void prepareDiagnosticReport()}>Prepare diagnostic report</button>
            {copyReport && <>
                <button type="button" onClick={() => void copyDiagnosticReport()}>Copy report</button>
                <textarea aria-label="Privacy-safe diagnostic report" readOnly rows={6} value={copyReport} onFocus={event => event.currentTarget.select()}/>
            </>}
        </details>
    </section>;
}


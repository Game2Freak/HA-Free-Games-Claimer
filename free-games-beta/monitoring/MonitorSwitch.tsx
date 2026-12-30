// SPDX-License-Identifier: GPL-3.0-only
import {useEffect, useState} from "react";
import {browser} from "wxt/browser";
import {KEY} from "./haSnapshot";
import {DIAGNOSTIC_KEY, type Diagnostic} from "./haDiagnostics";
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
    write_failed: "Native host could not save its report",
    unexpected_caller: "Native host rejected the caller",
    host_error: "Unexpected native host error",
};
const displayTime = (value?: string) => value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString() : "Not recorded";
export default function MonitorSwitch() {
    const [on,setOn] = useState(false);
    const [allowed,setAllowed] = useState<boolean | null>(null);
    const [alarm,setAlarm] = useState<string>("Unknown");
    const [diagnostic,setDiagnostic] = useState<Diagnostic>();
    const [lastAccepted,setLastAccepted] = useState<string>();
    const [message,setMessage] = useState("");
    const [ready,setReady] = useState(false);
    const [working,setWorking] = useState(false);
    async function refresh() {
        try {
            const value = await browser.storage.local.get([KEY, DIAGNOSTIC_KEY, ACCEPTED_KEY]);
            setOn(value[KEY] === true);
            setDiagnostic(value[DIAGNOSTIC_KEY] as Diagnostic | undefined);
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
            if (area === "local" && [KEY, DIAGNOSTIC_KEY, ACCEPTED_KEY].some(key => key in changes)) changed();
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
    return <section aria-label="Home Assistant reporting">
        <h3>Home Assistant reporting</h3>
        <p>Optional local reporting: store status, timestamps and game titles only. Diagnostics contain no account details or raw errors.</p>
        <button type="button" disabled={!ready || working} onClick={() => void toggle()}>{on ? allowed === false ? "Grant reporting permission" : "Disable HA reporting" : "Enable HA reporting"}</button>
        <p>Reporting: {on ? "Enabled" : "Disabled"} · Permission: {allowed === null ? "Unknown" : allowed ? "Granted" : "Missing"}</p>
        <button type="button" disabled={!ready || working} onClick={() => void test()}>{working ? "Please wait…" : "Test reporting now"}</button>
        <p role="status">{message}</p>
        <details open>
            <summary>Reporting diagnostics</summary>
            <p>Extension: {browser.runtime.getManifest().version}</p>
            <p>Last attempt: {displayTime(diagnostic?.attemptedAt)} ({diagnostic?.source ?? "not recorded"})</p>
            <p>Result: {diagnostic ? descriptions[diagnostic.code] ?? "Unknown result" : "No attempt recorded"} {diagnostic ? "(" + diagnostic.code + ")" : ""}</p>
            <p>Next monitoring alarm: {alarm}</p>
            <p>Last native acceptance: {displayTime(lastAccepted)}</p>
            {diagnostic?.scheduleAvailable === false && <p>Next-check schedule unavailable; reporting continues.</p>}
        </details>
    </section>;
}

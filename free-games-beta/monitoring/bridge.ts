// SPDX-License-Identifier: GPL-3.0-only
import {browser} from "wxt/browser";
import {KEY, KEYS, snapshot} from "./haSnapshot";
import {DIAGNOSTIC_KEY, BACKGROUND_KEY, OVERLAY_REVISION, diagnose, type Diagnostic, type Source} from "./haDiagnostics";
import {ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM} from "@/entrypoints/utils/scheduling.ts";
const HOST = "org.hafreegames.monitor";
const ALARM = "ha-monitor-snapshot-v1";
const ACCEPTED_KEY = "haMonitorLastAcceptedV1";
let busy = false;
const preference = async () => (await browser.storage.local.get(KEY))[KEY] === true;
const permission = () => browser.permissions.contains({permissions: ["nativeMessaging"]});
export async function runReport(source: Source): Promise<Diagnostic> {
    let scheduleAvailable = true;
    const result = await diagnose({
        enabled: preference,
        permission,
        snapshot: async () => {
            const stored = await browser.storage.local.get(KEYS);
            let next: number | undefined;
            try {
                const alarms = await Promise.all([ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM].map(name => browser.alarms.get(name)));
                next = alarms.flatMap(a => a && Number.isFinite(a.scheduledTime) ? [a.scheduledTime] : []).sort((a,b)=>a-b)[0];
            } catch { scheduleAvailable = false; }
            return snapshot(stored, new Date().toISOString(), next === undefined ? null : new Date(next).toISOString());
        },
        send: payload => browser.runtime.sendNativeMessage(HOST, payload),
    }, source);
    result.scheduleAvailable = scheduleAvailable;
    result.overlayRevision = OVERLAY_REVISION;
    try {
        await browser.storage.local.set({[DIAGNOSTIC_KEY]: result,
            ...(source === "background" ? {[BACKGROUND_KEY]: result} : {}),
            ...(result.code === "accepted" ? {[ACCEPTED_KEY]: new Date().toISOString()} : {})});
    } catch { console.warn("HA monitoring: diagnostic storage unavailable"); }
    if (result.code !== "accepted" && result.code !== "disabled") console.warn("HA monitoring:", result.code);
    return result;
}
async function report() {
    if (busy) return;
    busy = true;
    try { await runReport("background"); }
    finally { busy = false; }
}
async function configure() {
    try {
        if (!await preference() || !await permission()) {
            await browser.alarms.clear(ALARM);
            await report();
            return;
        }
        if (!await browser.alarms.get(ALARM)) await browser.alarms.create(ALARM, {periodInMinutes: 1});
    } catch {
        console.warn("HA monitoring: alarm configuration failed");
    }
    // An alarm failure must not prevent an immediate report.
    await report();
}
export function installHAMonitor() {
    browser.alarms.onAlarm.addListener(alarm => { if (alarm.name === ALARM) void report(); });
    browser.storage.onChanged.addListener((changes, area) => {
        if (area === "local" && KEY in changes) void configure();
    });
    browser.permissions.onAdded.addListener(() => { void configure(); });
    browser.permissions.onRemoved.addListener(() => { void configure(); });
    browser.runtime.onStartup.addListener(() => { void configure(); });
    browser.runtime.onInstalled.addListener(() => { void configure(); });
    void configure();
}
export {ACCEPTED_KEY, ALARM};


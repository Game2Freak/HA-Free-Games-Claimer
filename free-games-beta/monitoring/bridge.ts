// SPDX-License-Identifier: GPL-3.0-only
import {browser} from "wxt/browser";
import {KEY, KEYS, snapshot} from "./haSnapshot";
import {DIAGNOSTIC_KEY, BACKGROUND_KEY, OVERLAY_REVISION, UPGRADE_KEY, upgradeOutcome, diagnose, type Diagnostic, type Source} from "./haDiagnostics";
import {ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM} from "@/entrypoints/utils/scheduling.ts";
const HOST = "org.hafreegames.monitor";
const ALARM = "ha-monitor-snapshot-v1";
const ACCEPTED_KEY = "haMonitorLastAcceptedV1";
const WORKER_READY_KEY = "haMonitorWorkerReadyV1";
let busy = false;
const preference = async () => (await browser.storage.local.get(KEY))[KEY] === true;
const permission = () => browser.permissions.contains({permissions: ["nativeMessaging"]});
export async function runReport(source: Source): Promise<Diagnostic> {
    let scheduleAvailable = true;
    const result = await diagnose({
        enabled: preference,
        permission,
        snapshot: async () => {
            const stored = await browser.storage.local.get([...KEYS, BACKGROUND_KEY, UPGRADE_KEY]);
            let next: number | undefined;
            try {
                const alarms = await Promise.all([ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM].map(name => browser.alarms.get(name)));
                next = alarms.flatMap(a => a && Number.isFinite(a.scheduledTime) ? [a.scheduledTime] : []).sort((a,b)=>a-b)[0];
            } catch { scheduleAvailable = false; }
            const prior = stored[BACKGROUND_KEY] as Diagnostic | undefined;
            const age = prior ? Date.now() - Date.parse(prior.attemptedAt) : Infinity;
            const revision = source === "background" ? OVERLAY_REVISION :
                prior?.source === "background" && age >= 0 && age <= 180000 &&
                typeof prior.overlayRevision === "number" && Number.isInteger(prior.overlayRevision) &&
                prior.overlayRevision >= 1 && prior.overlayRevision <= 65535 ? prior.overlayRevision : null;
            const upgrade = upgradeOutcome(stored[UPGRADE_KEY], browser.runtime.getManifest().version);
            return {...snapshot(stored, new Date().toISOString(), next === undefined ? null : new Date(next).toISOString()),
                reportSource: source, workerRevision: revision, ...(upgrade ? {upgradeCheck: upgrade} : {})};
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
    // Local-only readiness marker; no account information and no store requests.
    void browser.storage.local.set({[WORKER_READY_KEY]: {revision: OVERLAY_REVISION, at: Date.now()}})
        .catch(() => console.warn("HA monitoring: worker readiness unavailable"));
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


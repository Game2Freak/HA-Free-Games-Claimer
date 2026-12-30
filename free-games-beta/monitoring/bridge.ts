// SPDX-License-Identifier: GPL-3.0-only
import {browser} from "wxt/browser";
import {KEY, KEYS, snapshot, runActivity, RUN_EVENTS_KEY, CONFIRMED_KEY, readRunEvents, createRunRecorder} from "./haSnapshot";
import {DIAGNOSTIC_KEY, BACKGROUND_KEY, OVERLAY_REVISION, UPGRADE_KEY, upgradeOutcome, diagnose, type Diagnostic, type Source} from "./haDiagnostics";
import {ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM} from "@/entrypoints/utils/scheduling.ts";
const HOST = "org.hafreegames.monitor";
const ALARM = "ha-monitor-snapshot-v1";
const ACCEPTED_KEY = "haMonitorLastAcceptedV1";
const WORKER_READY_KEY = "haMonitorWorkerReadyV1";
let busy = false;
let pending = false;
let timer: ReturnType<typeof setTimeout> | undefined;
let readLive: (() => {running: unknown; outcomes: unknown; batchStore: unknown}) | undefined;
const active = new Map<string, number>();
// Coalesce local status changes; never wait for diagnostics inside store code.
function requestReport() {
    if (timer !== undefined) return;
    timer = setTimeout(() => { timer = undefined; void report(); }, 1000);
}
export function observeStore(platform: string): () => void {
    try {
        active.set(platform, (active.get(platform) ?? 0) + 1);
        requestReport();
    } catch { /* monitoring must not break a store check */ }
    return () => {
        try {
            const count = active.get(platform) ?? 0;
            if (count <= 1) active.delete(platform);
            else active.set(platform, count - 1);
            requestReport();
        } catch { /* monitoring must not break a store check */ }
    };
}
const preference = async () => (await browser.storage.local.get(KEY))[KEY] === true;
const permission = () => browser.permissions.contains({permissions: ["nativeMessaging"]});
const recordScheduledRun = createRunRecorder({
    enabled: preference,
    read: ()=>browser.storage.local.get([RUN_EVENTS_KEY,CONFIRMED_KEY]),
    write: events=>browser.storage.local.set({[RUN_EVENTS_KEY]:events}),
    changed: requestReport,
    now: ()=>new Date().toISOString(),
});
export function observeScheduledRun(trigger: string): (completed:boolean, results:unknown)=>void {
    try {
        const finish = recordScheduledRun(trigger);
        return (completed, results) => { try { finish(completed,results); } catch { /* never change run outcome */ } };
    } catch { return ()=>{}; }
}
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
            // Manual popup reports lack live worker state; never present a stored stale flag as live.
            let activity: ReturnType<typeof runActivity> | undefined;
            try {
                if (source === "background" && readLive) activity = runActivity(stored, {...readLive(), active: [...active.keys()]});
            } catch { /* retain normal report if live diagnostics are unavailable */ }
            return {...snapshot(stored, new Date().toISOString(), next === undefined ? null : new Date(next).toISOString()),
                reportSource: source, workerRevision: revision, ...(upgrade ? {upgradeCheck: upgrade} : {}), ...(activity ? {runActivity: activity} : {}), runEvents: readRunEvents(stored[RUN_EVENTS_KEY])};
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
    if (busy) { pending = true; return; }
    busy = true;
    try { await runReport("background"); }
    finally { busy = false; if (pending) { pending = false; requestReport(); } }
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
export function installHAMonitor(live: NonNullable<typeof readLive>) {
    readLive = live;
    // Local-only readiness marker; no account information and no store requests.
    void browser.storage.local.set({[WORKER_READY_KEY]: {revision: OVERLAY_REVISION, at: Date.now()}})
        .catch(() => console.warn("HA monitoring: worker readiness unavailable"));
    browser.alarms.onAlarm.addListener(alarm => { if (alarm.name === ALARM) void report(); });
    browser.storage.onChanged.addListener((changes, area) => {
        if (area === "local" && KEY in changes) void configure();
        if (area === "local" && ("isClaiming" in changes || "claimProgress" in changes || UPGRADE_KEY in changes)) requestReport();
    });
    browser.permissions.onAdded.addListener(() => { void configure(); });
    browser.permissions.onRemoved.addListener(() => { void configure(); });
    browser.runtime.onStartup.addListener(() => { void configure(); });
    browser.runtime.onInstalled.addListener(() => { void configure(); });
    void configure();
}
export {ACCEPTED_KEY, ALARM};


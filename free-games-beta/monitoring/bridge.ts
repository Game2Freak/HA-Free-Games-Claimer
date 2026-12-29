// SPDX-License-Identifier: GPL-3.0-only
import {browser} from "wxt/browser";
import {KEY, KEYS, snapshot} from "./haSnapshot";
import {ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM} from "@/entrypoints/utils/scheduling.ts";
const HOST = "org.hafreegames.monitor";
const ALARM = "ha-monitor-snapshot-v1";
let busy = false;
async function enabled() {
    return (await browser.storage.local.get(KEY))[KEY] === true &&
        await browser.permissions.contains({permissions: ["nativeMessaging"]});
}
async function report() {
    if (busy) return;
    busy = true;
    try {
        if (!await enabled()) return;
        const stored = await browser.storage.local.get(KEYS);
        const alarms = await Promise.all([ALARM_NAME, FIRST_CLAIM_ALARM, OFFLINE_RETRY_ALARM, EPIC_UNLOCK_ALARM].map(name => browser.alarms.get(name)));
        const next = alarms.flatMap(a => a && Number.isFinite(a.scheduledTime) ? [a.scheduledTime] : []).sort((a,b)=>a-b)[0];
        if (!await enabled()) return;
        await browser.runtime.sendNativeMessage(HOST, snapshot(stored, new Date().toISOString(), next === undefined ? null : new Date(next).toISOString()));
    } catch {
        // A missing native host must never disrupt an upstream run.
        console.warn("HA monitoring report unavailable");
    } finally { busy = false; }
}
async function configure() {
    try {
        if (!await enabled()) { await browser.alarms.clear(ALARM); return; }
        if (!await browser.alarms.get(ALARM)) await browser.alarms.create(ALARM, {periodInMinutes: 1});
        await report();
    } catch { console.warn("HA monitoring unavailable"); }
}
export function installHAMonitor() {
    browser.alarms.onAlarm.addListener(alarm => { if (alarm.name === ALARM) void report(); });
    browser.storage.onChanged.addListener((changes, area) => {
        if (area === "local" && KEY in changes) void configure();
    });
    browser.permissions.onRemoved.addListener(() => { void configure(); });
    void configure();
}

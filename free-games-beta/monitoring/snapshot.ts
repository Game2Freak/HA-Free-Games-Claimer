// SPDX-License-Identifier: GPL-3.0-only
// Independent reporting adapter for spin311's Free Game Claimer.
// No store requests, credentials, URLs, redemption codes or raw errors are emitted.
const stores = {
    epic: ["Epic Games", "epic"],
    steam: ["Steam", "steam"],
    gog: ["GOG", "gog"],
    indiegala: ["IndieGala", "indieGala"],
    prime: ["Prime Gaming", "primeGaming"],
    fab: ["Fab", "fab"],
} as const;
export const KEY = "haMonitorEnabled";
export const CONFIRMED_KEY = "haConfirmedClaimsV1";
export const RUN_EVENTS_KEY = "haScheduledRunEventsV1";
const CONFIRMED_LIMIT = 50;
export const KEYS = [KEY, CONFIRMED_KEY, RUN_EVENTS_KEY, "counter", "lastCheckAt", "claimHistory", "isClaiming", "claimProgress",
    ...Object.values(stores).flatMap(([, p]) => [p+"LoggedIn",p+"Health",p+"ClaimHealth",p+"Check"])];
function obj(value: unknown): Record<string, unknown> {
    return value && typeof value === "object" && !Array.isArray(value) ? value as Record<string, unknown> : {};
}
function date(value: unknown): string | null {
    if (typeof value !== "string" || !Number.isFinite(Date.parse(value))) return null;
    return new Date(value).toISOString();
}
function stage(value: unknown) {
    const data = obj(value), error = obj(data.lastError);
    const ok = date(data.lastOkAt), failed = date(error.at), dismissed = date(data.dismissedAt);
    return { lastOkAt: ok, lastErrorAt: failed,
        state: failed && (!ok || failed > ok) ? (dismissed && dismissed >= failed ? "unknown" : "error") : ok ? "ok" : "unknown" };
}
// Match the pinned upstream counter's initial value and legacy list format.
// Invalid values remain unknown instead of being substituted with a claimed count.
function confirmedCount(stored: unknown): number | null {
    if (stored == null) return 0;
    const valid = (value: unknown): value is number =>
        typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
    if (valid(stored)) return stored;
    if (!Array.isArray(stored)) return null;
    let total = 0;
    for (const item of stored) {
        if (!valid(item)) return null;
        total += item;
        if (!Number.isSafeInteger(total)) return null;
    }
    return total;
}
// Only the background confirmation path writes this list. Never seed it from library history.
type Confirmation = { sequence: number; store: string; title: string | null; recordedAt: string };
function confirmationRows(value: unknown): Confirmation[] {
    return (Array.isArray(value) ? value : []).flatMap((entry: unknown) => {
        const row = obj(entry), at = date(row.recordedAt);
        if (!at || typeof row.sequence !== "number" || !Number.isSafeInteger(row.sequence) || row.sequence < 1
            || typeof row.store !== "string" || !Object.hasOwn(stores, row.store)) return [];
        const title = typeof row.title === "string" ? row.title.trim().slice(0, 200) || null : null;
        return [{sequence: row.sequence, store: row.store, title, recordedAt: at}];
    }).slice(0, CONFIRMED_LIMIT);
}
export function appendConfirmation(stored: unknown, sequence: unknown, platform: string, title: unknown, at: string): Confirmation[] {
    const store = Object.entries(stores).find(([, [name]]) => name === platform)?.[0];
    const old = confirmationRows(stored);
    const entry = confirmationRows([{sequence, store, title, recordedAt: at}])[0];
    if (!entry) return old;
    // A reused sequence after reset can be ambiguous; preserve different times for the
    // publisher to reject rather than silently replace a possible earlier confirmation.
    return [entry, ...old].slice(0, CONFIRMED_LIMIT);
}
export function snapshot(stored: Record<string, unknown>, now: string, nextCheckAt: string | null) {
    const history = Array.isArray(stored.claimHistory) ? stored.claimHistory : [];
    const rows = history.flatMap((entry: unknown) => {
        const row = obj(entry), at = date(row.claimedAt);
        const platform = Object.entries(stores).find(([, [name]]) => name === row.platform)?.[0];
        if (!platform || !at || typeof row.title !== "string" || !row.title.trim()) return [];
        return [{store: platform, title: row.title.trim().slice(0, 200), recordedAt: at}];
    }).slice(0, 200);
    return {
        schema: 1, reportedAt: now, lastCheckAt: date(stored.lastCheckAt), nextCheckAt: date(nextCheckAt),
        confirmedCount: confirmedCount(stored.counter),
        // Upstream history includes previously owned games; it is not a list of newly confirmed claims.
        libraryHistory: rows,
        confirmedClaims: confirmationRows(stored[CONFIRMED_KEY]),
        stores: Object.fromEntries(Object.entries(stores).map(([id, [, p]]) => {
            const login = stored[p+"LoggedIn"], enabled = stored[p+"Check"];
            return [id, {enabled: typeof enabled === "boolean" ? enabled : id === "steam" || id === "epic",
                login: login === true ? "signed_in" : login === false ? "signed_out" : "unknown",
                check: stage(stored[p+"Health"]), claim: stage(stored[p+"ClaimHealth"])}];
        })),
    };
}

type LiveRun = {running: unknown; active: unknown; outcomes: unknown; batchStore: unknown};
const storeId = (name: unknown) => Object.entries(stores).find(([, [label]]) => label === name)?.[0] ?? null;
function storeIds(values: unknown): string[] {
    return Array.isArray(values) ? [...new Set(values.map(storeId).filter((id): id is string => id !== null))].sort() : [];
}
export function runActivity(stored: Record<string, unknown>, live: LiveRun) {
    // The live worker flag is authoritative for its own run, not the persisted
    // isClaiming flag (which can survive interruption). Never equate tabs with claims.
    const state = live.running === true ? "running" : live.running === false && stored.isClaiming !== true ? "idle" : "uncertain";
    const activeStores = state === "running" ? storeIds(live.active) : [];
    const observedStores = state === "running" && Array.isArray(live.outcomes)
        ? storeIds(live.outcomes.map(entry => obj(entry).platform)) : [];
    const progress = obj(stored.claimProgress);
    const owner = storeId(live.batchStore);
    const batch = state === "running" && owner && activeStores.includes(owner) &&
        typeof progress.current === "number" && Number.isSafeInteger(progress.current) &&
        typeof progress.total === "number" && Number.isSafeInteger(progress.total) &&
        progress.current >= 1 && progress.total >= 2 && progress.total <= 100000 && progress.current <= progress.total
        ? {store: owner, current: progress.current, total: progress.total} : null;
    return {state, activeStores, observedStores, batch};
}

const outcomeCodes = {"OK":"ok","signed out":"signed_out","network":"network","changed":"changed","captcha":"captcha","action":"action","unfinished":"unfinished","notFree":"not_free"} as const;
type StoreResult = {store: string; result: typeof outcomeCodes[keyof typeof outcomeCodes]};
type ClaimDetail = {store: string; title: string | null};
type RunFinish = {startedAt: string; endedAt: string; status: "finished" | "ended_with_error"; observedClaims: number; stores: StoreResult[]; claims: ClaimDetail[]};
type RunEvents = {lastStart: string | null; lastFinish: RunFinish | null};
function summarizeStores(value: unknown): StoreResult[] {
    const results = new Map<string, StoreResult>();
    if (Array.isArray(value)) for (const item of value) {
        const row = obj(item), store = storeId(row.platform);
        if (store && typeof row.outcome === "string" && Object.hasOwn(outcomeCodes, row.outcome))
            results.set(store,{store,result:outcomeCodes[row.outcome as keyof typeof outcomeCodes]});
    }
    return [...results.values()].sort((a,b)=>a.store.localeCompare(b.store));
}
function eventDate(value: unknown): string | null {
    return typeof value === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(value)
        && !value.startsWith("0000-") && date(value) === value ? value : null;
}
export function readRunEvents(value: unknown): RunEvents {
    const row = obj(value), lastStart = eventDate(row.lastStart), finish = obj(row.lastFinish);
    const startedAt = eventDate(finish.startedAt), endedAt = eventDate(finish.endedAt);
    const status = finish.status, count = finish.observedClaims;
    if (!lastStart || !startedAt || !endedAt || startedAt > endedAt || startedAt > lastStart ||
        (status !== "finished" && status !== "ended_with_error") ||
        typeof count !== "number" || !Number.isSafeInteger(count) || count < 0 || count > CONFIRMED_LIMIT ||
        !Array.isArray(finish.stores) || finish.stores.length > 6 ||
        !Array.isArray(finish.claims) || finish.claims.length > Math.min(10,count))
        return {lastStart, lastFinish:null};
    const storesResult = new Map<string,StoreResult>();
    for (const item of finish.stores) {
        const itemRow = obj(item);
        if (typeof itemRow.store !== "string" || !Object.hasOwn(stores,itemRow.store) ||
            !Object.values(outcomeCodes).includes(itemRow.result as StoreResult["result"]) || storesResult.has(itemRow.store))
            return {lastStart,lastFinish:null};
        storesResult.set(itemRow.store,{store:itemRow.store,result:itemRow.result as StoreResult["result"]});
    }
    const claims: ClaimDetail[] = [];
    for (const item of finish.claims) {
        const itemRow = obj(item);
        if (typeof itemRow.store !== "string" || !Object.hasOwn(stores,itemRow.store) ||
            !(itemRow.title === null || typeof itemRow.title === "string" && itemRow.title.length > 0 && itemRow.title.length <= 200))
            return {lastStart,lastFinish:null};
        claims.push({store:itemRow.store,title:itemRow.title as string | null});
    }
    return {lastStart,lastFinish:{startedAt,endedAt,status,observedClaims:count,stores:[...storesResult.values()],claims}};
}
export function summarizeScheduledRun(startedAt: string, endedAt: string, completed: boolean, storeResults: StoreResult[], stored: unknown): RunFinish {
    // Metadata observed during the time window only, not proof of attribution.
    // Later asynchronous claim tabs still use the independent confirmation alerts.
    const rows = confirmationRows(stored).filter(row => row.recordedAt >= startedAt && row.recordedAt <= endedAt);
    const unique = new Map(rows.map(row=>[row.sequence + ":" + row.recordedAt,row]));
    const claims = [...unique.values()].sort((a,b)=>a.recordedAt.localeCompare(b.recordedAt) || a.sequence-b.sequence);
    return {startedAt,endedAt,status:completed ? "finished" : "ended_with_error",observedClaims:claims.length,
        stores:storeResults,claims:claims.slice(0,10).map(row=>({store:row.store,title:row.title}))};
}
export function createRunRecorder(io: {
    enabled: ()=>Promise<boolean>; read: ()=>Promise<Record<string,unknown>>;
    write: (events: RunEvents)=>Promise<void>; changed: ()=>void; now: ()=>string;
}) {
    // Serialize all diagnostic writes; do not await them from upstream claim code.
    let queue = Promise.resolve();
    const enqueue = (task: ()=>Promise<void>) => { queue = queue.then(task).catch(()=>{}); };
    return (trigger: string) => {
        if (trigger !== "scheduled") return (_completed:boolean,_results:unknown)=>{};
        const startedAt = io.now();
        let recorded = false, finished = false;
        enqueue(async()=>{
            if (!await io.enabled()) return;
            const old = readRunEvents((await io.read())[RUN_EVENTS_KEY]);
            if (old.lastStart && startedAt <= old.lastStart) return; // duplicate or clock regression
            if (!await io.enabled()) return;
            await io.write({...old,lastStart:startedAt});
            recorded = true;
            io.changed();
        });
        return (completed: boolean, results: unknown) => {
            if (finished) return;
            finished = true;
            const endedAt = io.now(), storeResults = summarizeStores(results);
            enqueue(async()=>{
                if (!recorded || endedAt < startedAt || !await io.enabled()) return;
                const stored = await io.read(), old = readRunEvents(stored[RUN_EVENTS_KEY]);
                if (old.lastStart !== startedAt || !await io.enabled()) return;
                const lastFinish = summarizeScheduledRun(startedAt,endedAt,completed,storeResults,stored[CONFIRMED_KEY]);
                await io.write({lastStart:startedAt,lastFinish});
                io.changed();
            });
        };
    };
}

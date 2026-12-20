// SPDX-License-Identifier: GPL-3.0-only
// Independent reporting adapter for spin311's Free Game Claimer.
// No store requests, credentials, URLs, redemption codes or raw errors are emitted.
const stores = {
    epic: ["Epic Games", "epic"],
    steam: ["Steam", "steam"],
    gog: ["GOG", "gog"],
    indiegala: ["IndieGala", "indieGala"],
    prime: ["Prime Gaming", "primeGaming"],
} as const;
export const KEY = "haMonitorEnabled";
export const KEYS = [KEY, "counter", "lastCheckAt", "claimHistory",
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
    const ok = date(data.lastOkAt), failed = date(error.at);
    return { lastOkAt: ok, lastErrorAt: failed,
        state: failed && (!ok || failed > ok) ? "error" : ok ? "ok" : "unknown" };
}
export function snapshot(stored: Record<string, unknown>, now: string, nextCheckAt: string | null) {
    const counter = stored.counter;
    const history = Array.isArray(stored.claimHistory) ? stored.claimHistory : [];
    const rows = history.flatMap((entry: unknown) => {
        const row = obj(entry), at = date(row.claimedAt);
        const platform = Object.entries(stores).find(([, [name]]) => name === row.platform)?.[0];
        if (!platform || !at || typeof row.title !== "string" || !row.title.trim()) return [];
        return [{store: platform, title: row.title.trim().slice(0, 200), recordedAt: at}];
    }).slice(0, 200);
    return {
        schema: 1, reportedAt: now, lastCheckAt: date(stored.lastCheckAt), nextCheckAt: date(nextCheckAt),
        confirmedCount: typeof counter === "number" && Number.isSafeInteger(counter) && counter >= 0 ? counter : null,
        // Upstream history includes previously owned games; it is not a list of newly confirmed claims.
        libraryHistory: rows,
        stores: Object.fromEntries(Object.entries(stores).map(([id, [, p]]) => {
            const login = stored[p+"LoggedIn"], enabled = stored[p+"Check"];
            return [id, {enabled: typeof enabled === "boolean" ? enabled : id === "steam" || id === "epic",
                login: login === true ? "signed_in" : login === false ? "signed_out" : "unknown",
                check: stage(stored[p+"Health"]), claim: stage(stored[p+"ClaimHealth"])}];
        })),
    };
}

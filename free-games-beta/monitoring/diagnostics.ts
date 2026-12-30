// SPDX-License-Identifier: GPL-3.0-only
export const OVERLAY_REVISION = /* BUILD_REVISION */ 0;
export const BACKGROUND_KEY = "haMonitorBackgroundDiagnosticV1";
export const DIAGNOSTIC_KEY = "haMonitorDiagnosticV1";
export type Source = "background" | "manual";
const rejectionCodes = ["invalid_frame", "invalid_report", "report_fields_mismatch", "unsupported_schema", "legacy_store_set", "store_set_mismatch", "invalid_timestamp", "invalid_count", "invalid_store", "invalid_status", "invalid_history", "invalid_confirmed_claims", "invalid_worker_revision", "invalid_upgrade_check", "invalid_run_activity", "invalid_run_events", "write_failed", "unexpected_caller", "host_error"] as const;
type Rejection = typeof rejectionCodes[number];
export type Code = "accepted" | "disabled" | "permission_missing" | "preference_error" | "permission_error" | "snapshot_error" | "native_unreachable" | "native_rejected" | Rejection;
export type Diagnostic = {source: Source; attemptedAt: string; code: Code; scheduleAvailable: boolean; overlayRevision?: number};
export function acknowledgement(reply: unknown): Code {
    if (!reply || typeof reply !== "object") return "native_rejected";
    const value = reply as {accepted?: unknown; reason?: unknown};
    if (value.accepted === true) return "accepted";
    return value.accepted === false && rejectionCodes.includes(value.reason as Rejection) ? value.reason as Rejection : "native_rejected";
}
export async function diagnose(steps: {
    enabled: () => Promise<boolean>;
    permission: () => Promise<boolean>;
    snapshot: () => Promise<object>;
    send: (payload: object) => Promise<unknown>;
}, source: Source, scheduleAvailable = true, now = () => new Date().toISOString()): Promise<Diagnostic> {
    let code: Code = "preference_error";
    const attemptedAt = now();
    try {
        code = "preference_error";
        if (!await steps.enabled()) return {source, attemptedAt, code: "disabled", scheduleAvailable};
        code = "permission_error";
        if (!await steps.permission()) return {source, attemptedAt, code: "permission_missing", scheduleAvailable};
        code = "snapshot_error";
        const payload = await steps.snapshot();
        // Recheck consent immediately before sending the allowlisted snapshot.
        code = "preference_error";
        if (!await steps.enabled()) return {source, attemptedAt, code: "disabled", scheduleAvailable};
        code = "permission_error";
        if (!await steps.permission()) return {source, attemptedAt, code: "permission_missing", scheduleAvailable};
        code = "native_unreachable";
        code = acknowledgement(await steps.send(payload));
    } catch {
        // Retain the stage code only; never persist exception messages or payloads.
        return {source, attemptedAt, code, scheduleAvailable};
    }
    return {source, attemptedAt, code, scheduleAvailable};
}


export const UPGRADE_KEY = "haMonitorUpgradeOutcomeV1";
export const upgradeResults = ["already_current", "refresh_requested", "already_attempted", "claim_in_progress", "error"] as const;
export type UpgradeOutcome = {version: string; result: typeof upgradeResults[number]; checkedAt: string};
// Exclude previous releases and unexpected local data. Send only these three fields.
export function upgradeOutcome(value: unknown, version: string): UpgradeOutcome | null {
    if (!value || typeof value !== "object") return null;
    const row = value as Partial<UpgradeOutcome>;
    if (row.version !== version || !/^\d{1,5}(\.\d{1,5}){3}$/.test(version) ||
        version.split(".").some(x => Number(x) > 65535) ||
        !upgradeResults.includes(row.result as UpgradeOutcome["result"]) ||
        typeof row.checkedAt !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(row.checkedAt) ||
        row.checkedAt.startsWith("0000-") || !Number.isFinite(Date.parse(row.checkedAt)) || new Date(row.checkedAt).toISOString() !== row.checkedAt) return null;
    return {version, result: row.result!, checkedAt: row.checkedAt};
}

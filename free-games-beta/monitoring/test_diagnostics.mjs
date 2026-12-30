import assert from 'node:assert/strict';
import {diagnose, acknowledgement, upgradeOutcome} from './diagnostics.ts';
const stages = {enabled: async () => true, permission: async () => true, snapshot: async () => ({}), send: async () => ({accepted:true})};
const test = async (override, code) => {
  const result = await diagnose({...stages, ...override}, 'manual');
  assert.equal(result.code, code);
  assert.equal(result.source, 'manual');
  assert.ok(!JSON.stringify(result).includes('PRIVATE'));
};
const fail = async () => {throw new Error('PRIVATE');};
await test({}, 'accepted');
await test({enabled:async()=>false,send:fail},'disabled');
await test({permission:async()=>false,send:fail},'permission_missing');
await test({enabled:fail},'preference_error');
await test({permission:fail},'permission_error');
await test({snapshot:fail},'snapshot_error');
await test({send:fail},'native_unreachable');
await test({send:async()=>({accepted:false,reason:'invalid_report'})},'invalid_report');
await test({send:async()=>({accepted:false,reason:'legacy_store_set'})},'legacy_store_set');
await test({send:async()=>({accepted:false,reason:'PRIVATE'})},'native_rejected');
await test({send:async()=>undefined},'native_rejected');
let reads = 0;
await test({enabled:async()=>++reads===1,send:fail},'disabled');
assert.equal(acknowledgement({accepted:'true'}),'native_rejected');
console.log('Diagnostic checks passed');


const outcome = {version:"4.4.1.15", result:"refresh_requested", checkedAt:"2026-12-30T19:00:00.000Z"};
assert.deepEqual(upgradeOutcome({...outcome, private:"PRIVATE"},outcome.version),outcome);
for (const value of [null, {...outcome,version:"4.4.1.14"}, {...outcome,result:"PRIVATE"}, {...outcome,checkedAt:"2026-02-30T19:00:00.000Z"}, {...outcome,checkedAt:"PRIVATE"}]) {
  assert.equal(upgradeOutcome(value,outcome.version),null);
}

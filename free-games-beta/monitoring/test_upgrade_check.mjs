import assert from "node:assert/strict";
import {checkUpgrade} from "./ha-upgrade-check.js";
const READY = "haMonitorWorkerReadyV1", ATTEMPT = "haMonitorUpgradeRefreshV1", OUTCOME = "haMonitorUpgradeOutcomeV1";
const version = "4.4.1.18", now = 123456789;
const run = async (initial, fail=false, reloadFail=false) => {
    let count=0, writes=0, storage={...initial};
    const api={runtime:{getManifest:()=>({version}),reload:()=>{count++; if(reloadFail) throw Error("PRIVATE")}},
        storage:{local:{get:async()=>({...storage}),set:async v=>{if(fail) throw Error("private");writes++;Object.assign(storage,v)}}}};
    const status=await checkUpgrade(api,()=>{},async()=>{},()=>now);
    return {status,count,writes,storage};
};
const ready = await run({[READY]:{revision:18,at:now}});
assert.equal(ready.status,"ready");
assert.equal(ready.storage[OUTCOME].result,"already_current");
assert.equal(ready.count,0);
const outdated=await run({[READY]:{revision:10,at:now}});
assert.equal(outdated.count,1);
assert.equal(outdated.storage[ATTEMPT],version);
assert.equal(outdated.storage[OUTCOME].result,"refresh_requested");
assert.equal(outdated.storage[OUTCOME].checkedAt,new Date(now).toISOString());
assert.deepEqual((await run({...outdated.storage,[READY]:{revision:18,at:now}})).storage[OUTCOME],outdated.storage[OUTCOME]);
assert.deepEqual((await run(outdated.storage)).storage[OUTCOME],outdated.storage[OUTCOME]);
assert.equal((await run({[ATTEMPT]:version})).storage[OUTCOME].result,"already_attempted");
const error = await run({},false,true);
assert.equal(error.storage[OUTCOME].result,"error");
assert.equal(error.storage[ATTEMPT],version);
assert.equal((await run(error.storage)).count,0);
assert.equal((await run(error.storage)).storage[OUTCOME].result,"error");
assert.ok(!JSON.stringify(error.storage).includes("PRIVATE"));
assert.equal((await run(outdated.storage)).count,0);
assert.equal((await run({[READY]:{revision:18,at:now-180000}})).count,1);
assert.equal((await run({},true)).count,0);
assert.equal((await run({isClaiming:true})).status,"busy");
assert.equal((await run({isClaiming:true})).count,0);
assert.equal((await run({isClaiming:true})).storage[OUTCOME].result,"claim_in_progress");
// Simulate a slower Pi worker becoming ready after the previous eight-second window.
let retries = 0, reloads = 0;
const slowStorage = {};
const slowApi = {runtime:{getManifest:()=>({version}),reload:()=>{reloads++}},
    storage:{local:{get:async()=>({...slowStorage}),set:async v=>Object.assign(slowStorage,v)}}};
const delayed = await checkUpgrade(slowApi,()=>{},async ms=>{
    assert.equal(ms,2000);
    if (++retries === 10) slowStorage[READY] = {revision:18,at:now};
},()=>now);
assert.equal(delayed,"ready");
assert.equal(reloads,0);
assert.equal(retries,10);
assert.equal(slowStorage[OUTCOME].result,"already_current");
console.log("Upgrade check tests passed");

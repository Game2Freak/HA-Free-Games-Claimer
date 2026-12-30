import assert from "node:assert/strict";
import {checkUpgrade} from "./ha-upgrade-check.js";
const READY = "haMonitorWorkerReadyV1", ATTEMPT = "haMonitorUpgradeRefreshV1";
const version = "4.4.1.14", now = 123456789;
const run = async (initial, fail=false) => {
    let count=0, writes=0, storage={...initial};
    const api={runtime:{getManifest:()=>({version}),reload:()=>count++},
        storage:{local:{get:async()=>({...storage}),set:async v=>{if(fail) throw Error("private");writes++;Object.assign(storage,v)}}}};
    const status=await checkUpgrade(api,()=>{},async()=>{},()=>now);
    return {status,count,writes,storage};
};
assert.equal((await run({[READY]:{revision:14,at:now}})).status,"ready");
const outdated=await run({[READY]:{revision:10,at:now}});
assert.equal(outdated.count,1);
assert.equal(outdated.storage[ATTEMPT],version);
assert.equal((await run(outdated.storage)).count,0);
assert.equal((await run({[READY]:{revision:14,at:now-180000}})).count,1);
assert.equal((await run({},true)).count,0);
assert.equal((await run({isClaiming:true})).status,"busy");
assert.equal((await run({isClaiming:true})).count,0);
console.log("Upgrade check tests passed");

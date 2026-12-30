import assert from 'node:assert/strict';
import {snapshot, KEYS, CONFIRMED_KEY, appendConfirmation, runActivity, RUN_EVENTS_KEY, createRunRecorder, readRunEvents} from './snapshot.ts';
const stamp='2026-12-20T12:00:00.000Z';
const value=snapshot({counter:4,lastCheckAt:stamp,steamLoggedIn:false,epicLoggedIn:true,
    steamHealth:{lastOkAt: stamp,lastError:{at:'2026-12-20T13:00:00Z',detail:'PRIVATE'}},
    claimHistory:[{title:'Game',platform:'Steam',claimedAt:stamp,link:'PRIVATE',img:'PRIVATE',code:'PRIVATE'},{title:'Bad',platform:'Other',claimedAt:stamp}],
    password:'PRIVATE',cookies:'PRIVATE'},stamp,null);
assert.equal(value.stores.steam.login,'signed_out');
assert.equal(value.stores.epic.login,'signed_in');
assert.equal(value.stores.gog.login,'unknown');
assert.equal(value.stores.steam.check.state,'error');
assert.equal(value.confirmedCount,4);
assert.equal(value.libraryHistory.length,1);
assert.equal(value.nextCheckAt,null);
assert.equal(value.stores.fab.enabled,false);
assert.equal(value.stores.fab.login,'unknown');
const fab=snapshot({fabCheck:true,fabLoggedIn:true,fabHealth:{lastOkAt:stamp},
    fabClaimHealth:{lastError:{at:'2026-12-20T13:00:00Z',detail:'PRIVATE'}},
    claimHistory:[{title:'Asset',platform:'Fab',claimedAt:stamp,link:'PRIVATE'}],counter:3},stamp,null);
assert.equal(fab.stores.fab.enabled,true);
assert.equal(fab.stores.fab.login,'signed_in');
assert.equal(fab.stores.fab.check.state,'ok');
assert.equal(fab.stores.fab.claim.state,'error');
assert.equal(fab.libraryHistory[0].store,'fab');
assert.equal(fab.confirmedCount,3);
assert.equal(snapshot({fabCheck:true,fabLoggedIn:false},stamp,null).stores.fab.login,'signed_out');
assert.ok(!JSON.stringify(fab).includes('PRIVATE'));
for(const key of ['fabCheck','fabLoggedIn','fabHealth','fabClaimHealth']) assert.ok(KEYS.includes(key));
assert.ok(!JSON.stringify(value).includes('PRIVATE'));
assert.ok(!KEYS.some(x=>/password|cookie|token/i.test(x)));
assert.equal(snapshot({counter:'4'},stamp,null).confirmedCount,null);
// Missing or null upstream counter means zero; the current UI uses the same default.
assert.equal(snapshot({},stamp,null).confirmedCount,0);
assert.equal(snapshot({counter:null},stamp,null).confirmedCount,0);
assert.equal(snapshot({counter:0},stamp,null).confirmedCount,0);
// Old upstream append-style storage represents the same count.
assert.equal(snapshot({counter:[]},stamp,null).confirmedCount,0);
assert.equal(snapshot({counter:[1,1,1]},stamp,null).confirmedCount,3);
assert.equal(snapshot({counter:[1,2,4]},stamp,null).confirmedCount,7);
// Never infer confirmed claims from previously-owned game history.
assert.equal(snapshot({claimHistory:[{title:'Owned',platform:'Steam',claimedAt:stamp}]},stamp,null).confirmedCount,0);
// Refuse malformed, negative, fractional, or oversized values.
for (const counter of [-1, 0.5, NaN, Infinity, Number.MAX_SAFE_INTEGER+1, {}, '0', [1,-1], [1,'1'], [0.5], [Number.MAX_SAFE_INTEGER,1]]) {
    assert.equal(snapshot({counter},stamp,null).confirmedCount,null);
}
assert.equal(snapshot({counter:Number.MAX_SAFE_INTEGER},stamp,null).confirmedCount,Number.MAX_SAFE_INTEGER);

assert.equal(snapshot({epicClaimHealth:{lastError:{at:stamp},dismissedAt:stamp}},stamp,null).stores.epic.claim.state,'unknown');

// Confirmations are an independent allowlisted ledger, never inferred from library history.
assert.deepEqual(snapshot({claimHistory:[{title:"Owned",platform:"Steam",claimedAt:stamp}]},stamp,null).confirmedClaims,[]);
let ledger = appendConfirmation([], 4, "Epic Games", "New game", stamp);
ledger = appendConfirmation(ledger, 5, "Fab", null, stamp);
assert.deepEqual(ledger.map(({sequence,store,title}) => ({sequence,store,title})),[
    {sequence:5,store:"fab",title:null}, {sequence:4,store:"epic",title:"New game"}]);
assert.deepEqual(appendConfirmation(ledger,-1,"Steam","Bad",stamp),ledger);
assert.deepEqual(appendConfirmation(ledger,6,"Other","Bad",stamp),ledger);
const clean = snapshot({[CONFIRMED_KEY]:[{...ledger[0],code:"PRIVATE",url:"PRIVATE"}]},stamp,null);
assert.ok(!JSON.stringify(clean).includes("PRIVATE"));
assert.equal(clean.confirmedClaims.length,1);
assert.ok(KEYS.includes(CONFIRMED_KEY));
for(let i=6;i<80;i++) ledger=appendConfirmation(ledger,i,"Steam","x".repeat(300),stamp);
assert.equal(ledger.length,50);
assert.equal(ledger[0].title.length,200);

const live = {running:true, active:["Epic Games","Steam","Epic Games","PRIVATE"],outcomes:[{platform:"Steam",detail:"PRIVATE"},{platform:"GOG"}],batchStore:"Epic Games"};
const activity = runActivity({isClaiming:true,claimProgress:{current:2,total:5,link:"PRIVATE"}},live);
assert.deepEqual(activity,{state:"running",activeStores:["epic","steam"],observedStores:["gog","steam"],batch:{store:"epic",current:2,total:5}});
assert.ok(!JSON.stringify(activity).includes("PRIVATE"));
assert.equal(runActivity({isClaiming:true},{...live,running:false}).state,"uncertain");
assert.deepEqual(runActivity({isClaiming:false},{...live,running:false}),{state:"idle",activeStores:[],observedStores:[],batch:null});
assert.equal(runActivity({},{...live,running:undefined}).state,"uncertain");
for (const progress of [{current:0,total:5},{current:3,total:2},{current:1,total:1},{current:1,total:100001},{current:1.1,total:2},null]) {
    assert.equal(runActivity({claimProgress:progress},live).batch,null);
}
assert.equal(runActivity({claimProgress:{current:1,total:2}},{...live,batchStore:"GOG"}).batch,null);


let stored = {[CONFIRMED_KEY]:[
    {sequence:1,store:"epic",title:"Earlier",recordedAt:"2026-12-20T11:59:00.000Z"},
    {sequence:2,store:"fab",title:"Asset",recordedAt:"2026-12-20T12:00:01.000Z",url:"PRIVATE"},
    {sequence:2,store:"fab",title:"Asset",recordedAt:"2026-12-20T12:00:01.000Z"},
    {sequence:3,store:"steam",title:"Later",recordedAt:"2026-12-20T12:00:20.000Z"}]};
let now=stamp, writes=0, enabled=true;
const rec=createRunRecorder({enabled:async()=>enabled,read:async()=>stored,write:async events=>{stored[RUN_EVENTS_KEY]=events;writes++},changed:()=>{},now:()=>now});
const end=rec("scheduled");
now="2026-12-20T12:00:10.000Z";
end(true,[{platform:"Epic Games",outcome:"OK"},{platform:"Fab",outcome:"signed out"},{platform:"Steam",outcome:"PRIVATE"}]);
end(true,[]);
await new Promise(resolve=>setImmediate(resolve));
const events=readRunEvents(stored[RUN_EVENTS_KEY]);
assert.equal(writes,2);
assert.equal(events.lastStart,stamp);
assert.equal(events.lastFinish.endedAt,now);
assert.equal(events.lastFinish.status,"finished");
assert.equal(events.lastFinish.observedClaims,1);
assert.deepEqual(events.lastFinish.claims,[{store:"fab",title:"Asset"}]);
assert.deepEqual(events.lastFinish.stores,[{store:"epic",result:"ok"},{store:"fab",result:"signed_out"}]);
assert.ok(!JSON.stringify(events).includes("PRIVATE"));
rec("Claim now")(true,[]);
await new Promise(resolve=>setImmediate(resolve));
assert.equal(writes,2);
now="2026-12-20T12:01:00.000Z";
const errEnd=rec("scheduled");
now="2026-12-20T12:01:01.000Z";
errEnd(false,[]);
await new Promise(resolve=>setImmediate(resolve));
assert.equal(readRunEvents(stored[RUN_EVENTS_KEY]).lastFinish.status,"ended_with_error");
assert.equal(writes,4);
enabled=false;
now="2026-12-20T12:02:00.000Z";
rec("scheduled")(true,[]);
await new Promise(resolve=>setImmediate(resolve));
assert.equal(writes,4);
assert.deepEqual(readRunEvents({lastStart:"bad",lastFinish:{}}),{lastStart:null,lastFinish:null});

// Interrupted runs have a start but never manufacture a finish.
enabled=true;
now="2026-12-20T12:03:00.000Z";
rec("scheduled");
await new Promise(resolve=>setImmediate(resolve));
assert.equal(readRunEvents(stored[RUN_EVENTS_KEY]).lastStart,now);
assert.equal(readRunEvents(stored[RUN_EVENTS_KEY]).lastFinish.endedAt,"2026-12-20T12:01:01.000Z");
const prior=readRunEvents(stored[RUN_EVENTS_KEY]);
let failedWrites=0;
const failed=createRunRecorder({enabled:async()=>true,read:async()=>stored,write:async()=>{failedWrites++;throw Error("PRIVATE")},changed:()=>{},now:()=> "2026-12-20T12:04:00.000Z"});
failed("scheduled")(true,[]);
await new Promise(resolve=>setImmediate(resolve));
assert.equal(failedWrites,1);
assert.deepEqual(readRunEvents(stored[RUN_EVENTS_KEY]),prior);
console.log(JSON.stringify({...value, reportSource: "background", workerRevision:17, runActivity:activity, runEvents:events, stores:{...value.stores,fab:fab.stores.fab}, libraryHistory:[...value.libraryHistory,...fab.libraryHistory], confirmedClaims:[{sequence:4,store:"epic",title:"Example confirmed game",recordedAt:stamp}]}));

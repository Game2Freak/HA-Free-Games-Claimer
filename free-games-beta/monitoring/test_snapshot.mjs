import assert from 'node:assert/strict';
import {snapshot, KEYS} from './snapshot.ts';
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
console.log(JSON.stringify({...value, stores:{...value.stores,fab:fab.stores.fab}, libraryHistory:[...value.libraryHistory,...fab.libraryHistory]}));

assert.equal(snapshot({epicClaimHealth:{lastError:{at:stamp},dismissedAt:stamp}},stamp,null).stores.epic.claim.state,'unknown');

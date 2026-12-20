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
assert.ok(!JSON.stringify(value).includes('PRIVATE'));
assert.ok(!KEYS.some(x=>/password|cookie|token/i.test(x)));
assert.equal(snapshot({counter:'4'},stamp,null).confirmedCount,null);
console.log(JSON.stringify(value));

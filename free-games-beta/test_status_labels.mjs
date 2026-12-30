// SPDX-License-Identifier: GPL-3.0-only
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const source = readFileSync(new URL('./index.html', import.meta.url), 'utf8');
const helper = source.match(/function storeStageLabel\(value\) \{[\s\S]*?\n\}/)?.[0];
assert.ok(helper, 'Missing store status helper');
const label = runInNewContext(helper + '\nstoreStageLabel');
assert.equal(label('ok'), 'Last result OK');
assert.equal(label('error'), 'Needs attention');
assert.equal(label('unknown'), 'No current result');
assert.equal(label(undefined), 'No current result');
assert.ok(source.includes('Checks and claims disabled'));
assert.ok(source.includes("fab:'Fab'"));
assert.ok(source.includes('No current claim result is not a failure'));
console.log('Store status wording tests passed');

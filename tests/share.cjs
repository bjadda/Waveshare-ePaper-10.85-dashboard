const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const env={onPi:true,hub:{catalog:{grid:{},custom_private:{}}},clockKeys:new Set(['time']),
 D:{profiles:{daylight:{}}},SCENES:[{id:'sun'}],ICON_GROUPS:{},READ_GROUPS:{},
 BASE:{font:0},THEMES:[],freshID:k=>k+'-8-9',uniqueLabel:s=>s};
vm.runInNewContext(fs.readFileSync('studio/editor/sharing.js','utf8'),env);
const original={sets:[{id:'set-7-2',label:'private',boards:['daylight'],order:['daylight'],minutes:12}],
 activeSet:'set-7-2',displayAll:{sleepEnabled:true},bindings:{grid:'private'},photos:[{src:'private'}],
 appearances:{daylight:{base:{font:2,privacy:'private'}}},copies:{},
 layouts:{daylight:[{kind:'picture',asset:'mine-1234',title:'private',
 x:0,y:0,w:24,h:8,readout:{picture:'mine-1234',format:'grid',items:[{key:'grid',label:'private'},{key:'custom_private'}]}}]}};
const shared=env.shareProject(original);
assert(!/private|mine-|sleepEnabled|set-7-2/.test(JSON.stringify(shared)));
const tile=shared.layouts['copy-1-1'][0];
assert.equal(tile.asset,'sun');
assert.equal(tile.readout.items[0].key,'grid');
assert.equal(tile.readout.items[1].key,'unlinked');
assert.equal(shared.appearances['copy-1-1'].base.font,2);
const merged=env.addSharedProfile(structuredClone(original),shared);
assert.equal(merged.sets.length,2);
assert.deepEqual(merged.sets[0],original.sets[0]);
assert.deepEqual(merged.displayAll,original.displayAll);
assert.deepEqual(merged.photos,original.photos);
assert.deepEqual(merged.layouts.daylight,original.layouts.daylight);
assert.equal(merged.activeSet,'set-8-9');
console.log('Template privacy and non-destructive import passed');

import assert from 'node:assert/strict'
import { validRecordId,validPreference,canSaveSaint,validSavedList,saintPath,splitSaints,toggleSaintPreference,hasSaintMembership } from '../src/utils/mySaints.js'
const meta={visibility:'approved',lang:'en',release_id:'release'}
const saint={id:'joseph',kind:'individual_saint',meta,primary_biographies:[]}
assert.ok(canSaveSaint(saint,'celebration'))
assert.ok(!canSaveSaint({...saint,kind:'saint_group'},'celebration'))
assert.ok(!canSaveSaint({...saint,primary_biographies:[{id:'other'}]},'celebration'))
assert.ok(!canSaveSaint({...saint,meta:{visibility:'draft'}},'celebration'))
assert.ok(canSaveSaint({id:'saint:example',kind:'saint',meta},'identity'))
assert.ok(!canSaveSaint({id:'saint:example',kind:'saint',meta,biography:{id:'example'}},'identity'))
assert.ok(!canSaveSaint({id:'group:example',kind:'saint',meta,group_member_count:2},'identity'))
assert.ok(!validRecordId('../bad'))
assert.ok(validPreference('patron'))
assert.ok(!validPreference('other'))
assert.equal(saintPath('identity','saint:example'),'/saints-feasts/identities/saint%3Aexample')
assert.equal(saintPath('celebration','../bad'),null)
const a={...saint,type:'celebration',preference:'patron',available:true,name:'Joseph'}
const b={id:'other',type:'celebration',preference:'favorite',available:false}
assert.ok(validSavedList({account_id:'1',items:[a,b]},'1','en'))
assert.ok(!validSavedList({account_id:'2',items:[a]},'1','en'))
assert.ok(!validSavedList({account_id:'1',items:[a,a]},'1','en'))
assert.ok(!validSavedList({account_id:'1',items:[a]},'1','es'))
assert.deepEqual(splitSaints([b,a],'en'),{patrons:[a],favorites:[b]})
console.log('My Saints eligibility, approved records, account scope, links and patron grouping passed.')

assert.equal(toggleSaintPreference('none','patron'),'patron')
assert.equal(toggleSaintPreference('patron','patron'),'none')
assert.equal(toggleSaintPreference('none','favorite'),'favorite')
assert.equal(toggleSaintPreference('favorite','favorite'),'none')
assert.equal(toggleSaintPreference('patron','favorite'),'both')
assert.equal(toggleSaintPreference('favorite','patron'),'both')
assert.deepEqual(splitSaints([a],'en'),{patrons:[a],favorites:[]})

assert.equal(toggleSaintPreference('both','favorite'),'patron')
assert.equal(toggleSaintPreference('both','patron'),'favorite')
for(const current of ['none','favorite','patron','both']) {
  for(const membership of ['favorite','patron']) {
    const other=membership==='favorite'?'patron':'favorite'
    const next=toggleSaintPreference(current,membership)
    assert.equal(hasSaintMembership(next,membership),!hasSaintMembership(current,membership))
    assert.equal(hasSaintMembership(next,other),hasSaintMembership(current,other))
    assert.equal(toggleSaintPreference(next,membership),current)
  }
}
const both={...a,preference:'both'}
assert.ok(validSavedList({account_id:'1',items:[both]},'1','en'))
assert.deepEqual(splitSaints([both],'en'),{patrons:[both],favorites:[both]})
console.log('All independent membership transitions and dual-list membership passed.')

import assert from 'node:assert/strict'
import {APPROVED_NOVENAS} from '../src/data/novenaCatalog.js'
import {NOVENAS_ENABLED,releaseReady} from '../src/data/novenaRelease.js'
import {validNovenaSnapshot,mergeConfirmedRuns} from '../src/utils/novenaSyncCore.js'
import {startRun,completeDay,abandonRun} from '../src/utils/novenaProgress.js'
assert.equal(NOVENAS_ENABLED,false)
assert.equal(releaseReady(true,[]),false)
assert.equal(releaseReady(false,APPROVED_NOVENAS),false)
const l={title:'TEST',sourceLabel:'TEST',sourceUrl:'https://example.invalid',days:[['TEST']]}
const edition={id:'fixture',revision:'v1',approved:true,form:'repeated-daily',languages:{en:l,es:l}}
assert.equal(releaseReady(true,[edition]),true)
assert.equal(releaseReady(false,[edition]),false)
assert.equal(releaseReady(true,[edition,edition]),false)
assert.equal(releaseReady(true,[{...edition,approved:false}]),false)
const account='1',id='00000000-0000-4000-8000-000000000001',id2='00000000-0000-4000-8000-000000000002'
const r={...startRun({id,catalogId:'fixture',catalogRevision:'v1',startDate:'2026-12-22'}),restartedFrom:null}
const base={account_id:account,active:[r],recent:[]}
assert.ok(validNovenaSnapshot(base,account))
assert.equal(validNovenaSnapshot(base,'2'),false)
assert.equal(validNovenaSnapshot({...base,active:[r,r]},account),false)
assert.equal(validNovenaSnapshot({...base,active:[r,{...r,id:id2}]},account),false)
assert.equal(validNovenaSnapshot({...base,recent:[r]},account),false)
const done=completeDay(r,{date:'2026-12-22',day:1,expectedRevision:0})
const after=mergeConfirmedRuns(base,account,[done])
assert.deepEqual(after.active[0].completedDates,['2026-12-22'])
assert.deepEqual(base.active[0].completedDates,[])
assert.throws(()=>mergeConfirmedRuns(after,account,[r]),/stale/)
const old=abandonRun(done,1),fresh={...startRun({id:id2,catalogId:'fixture',catalogRevision:'v1',startDate:'2026-12-22'}),restartedFrom:id}
const next=mergeConfirmedRuns(after,account,[old,fresh])
assert.equal(next.active[0].id,id2)
assert.equal(next.recent[0].id,id)
assert.deepEqual(next.recent[0].completedDates,['2026-12-22'])
assert.throws(()=>mergeConfirmedRuns(after,account,[fresh]),/response/)

assert.throws(()=>mergeConfirmedRuns(base,account,[{...done,revision:0}]),/stale/)
assert.throws(()=>mergeConfirmedRuns(next,account,[{...old,status:'active',revision:old.revision+1}]),/stale/)
assert.throws(()=>mergeConfirmedRuns(after,account,[{...done,status:'abandoned'}]),/stale/)

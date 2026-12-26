// Verify owner-authorized runtime copies against historical source bytes.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {fileURLToPath} from 'node:url'
import {readWithin} from './novena-source-integrity.mjs'
import {APPROVED_NOVENAS} from '../src/data/novenaCatalog.js'
import {validEdition,latestEditions,readerState} from '../src/utils/novenaView.js'
import {startRun,completeDay} from '../src/utils/novenaProgress.js'
const root=fileURLToPath(new URL('../../',import.meta.url))
const read=path=>readWithin(root,path)
const manifest=JSON.parse(read('docs/novenas/expansion-batch-01.json'))
assert.equal(manifest.publication,'research-only')
assert.equal(manifest.approved,false)
assert.deepEqual(manifest.entries.map(e=>e.id),['holy-spirit-veni-creator','sacred-heart-offering'])
const authorization=JSON.parse(read('docs/novenas/expansion-batch-01-authorization.json'))
assert.equal(authorization.approved,true)
assert.equal(authorization.source_record,'docs/novenas/expansion-batch-01.json')
assert.equal(authorization.entries.length,manifest.entries.length)
const candidates=[]
for(const e of manifest.entries){
 assert.equal(e.approved,false)
 assert.equal(e.origin,'published-human-source')
 assert.equal(e.duration_days,9)
 assert.equal(e.form,'repeated-daily')
 assert.ok(e.cadence_evidence&&e.rights_evidence&&e.limitations)
 const review=JSON.parse(read(e.review_record))
 assert.equal(review.approved,false)
 const approved=authorization.entries.find(a=>a.id===e.id&&a.revision===e.revision)
 assert.ok(approved)
 assert.equal(approved.form,e.form)
 const languages={}
 for(const lang of ['en','es']){
  const l=e.languages[lang],r=review.languages[lang]
  assert.equal(l.text_path,r.text_path)
  assert.equal(l.sha256,r.sha256)
  assert.deepEqual(approved.languages[lang],{text_path:l.text_path,sha256:l.sha256,git_blob:l.git_blob})
  const bytes=read(l.text_path)
  assert.equal(createHash('sha256').update(bytes).digest('hex'),l.sha256)
  const data=JSON.parse(bytes)
  assert.equal(data.language,lang)
  assert.deepEqual(data.sequence.map(d=>d.day),[1])
  assert.equal(data.sequence[0].blocks.length,l.blocks)
  languages[lang]={title:l.title,sourceLabel:l.sourceLabel,sourceUrl:l.sourceUrl,days:[data.sequence[0].blocks]}
 }
 // Exact runtime edition is separately owner-authorized; research snapshots remain unchanged.
 const edition={id:e.id,revision:e.revision,form:e.form,approved:true,languages}
 assert.ok(validEdition(edition))
 assert.equal(validEdition({...edition,approved:false}),false)
 let run=startRun({id:'test-'+e.id,catalogId:e.id,catalogRevision:e.revision,startDate:'2027-01-01'})
 for(let i=1;i<=9;i++){
  const date='2027-01-0'+i
  for(const lang of ['en','es']){
   const view=readerState(edition,run,date,lang)
   assert.equal(view.day,i)
   assert.deepEqual(view.blocks,languages[lang].days[0])
   assert.equal(view.sourceUrl,languages[lang].sourceUrl)
  }
  run=completeDay(run,{date,day:i,expectedRevision:i-1})
 }
 assert.equal(run.status,'completed')
 candidates.push(edition)
}
assert.equal(APPROVED_NOVENAS.length,3)
assert.equal(APPROVED_NOVENAS[0].id,'st-joseph-seven-sorrows-joys-raccolta')
assert.deepEqual(APPROVED_NOVENAS.slice(1),candidates)
assert.equal(latestEditions(APPROVED_NOVENAS).length,3)
console.log('Two historical bilingual released editions match the exact historical source bytes across all nine days.')

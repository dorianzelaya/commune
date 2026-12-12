import assert from 'node:assert/strict'
import { landingObservances, landingIntroduction, loadLandingSnapshot } from '../src/utils/saintsLanding.js'
const primary={role:'primary',celebration_id:'guadalupe'},optional={role:'optional',celebration_id:'damasus'},weekday={role:'primary',celebration_id:null}
assert.equal(landingObservances({occurrences:[primary]}).additional,null)
assert.equal(landingObservances({occurrences:[weekday,optional]}).additional.occurrences[0],weekday)
assert.equal(landingObservances({occurrences:[primary,optional]}).additional.occurrences[0],optional)
assert.equal(landingObservances({occurrences:[primary],obligation:'obligatory'}).additional.occurrences.length,0)
assert.notEqual(landingObservances({occurrences:[primary],reading_options:[{}]}).additional,null)
assert.equal(landingObservances({occurrences:[weekday]}).featured,null)
assert.equal(landingIntroduction({introduction:' Approved introduction. ',significance:'other'},'en'),'Approved introduction.')
assert.equal(landingIntroduction({significance:'First complete sentence. '+('Long words '.repeat(50))+'End.'},'en'),'First complete sentence.')
assert.equal(landingIntroduction({overview:'Texto aprobado.'},'es'),'Texto aprobado.')
assert.equal(landingIntroduction(null,'en'),null)
const approvedDay={meta:{release_id:'a'},occurrences:[primary]}
const article={id:'guadalupe',meta:{release_id:'a'},significance:'Approved description'}
let releaseArticle, articleStarted, resolved=false
const started=new Promise(resolve=>{articleStarted=resolve})
const pending=loadLandingSnapshot(async()=>approvedDay,()=>{articleStarted();return new Promise(resolve=>{releaseArticle=resolve})})
  .then(data=>{resolved=true;return data})
await started
assert.equal(resolved,false)
releaseArticle(article)
assert.equal((await pending).featured_article,article)
let reads=0
const retried=await loadLandingSnapshot(async()=>({...approvedDay,meta:{release_id:++reads===1?'old':'a'}}),async()=>article)
assert.equal(reads,2)
assert.equal(retried.featured_article,article)
await assert.rejects(loadLandingSnapshot(async()=>approvedDay,async()=>{throw Error('offline')}))
await assert.rejects(loadLandingSnapshot(async()=>approvedDay,async()=>({...article,meta:{release_id:'wrong'}})),{status:502})
await assert.rejects(loadLandingSnapshot(async()=>approvedDay,async()=>({...article,id:'wrong'})),{status:502})
const noFeature=await loadLandingSnapshot(async()=>({...approvedDay,occurrences:[weekday]}),async()=>{throw Error('Unexpected article request')})
assert.equal(noFeature.featured_article,null)
console.log('Saints landing checks passed')

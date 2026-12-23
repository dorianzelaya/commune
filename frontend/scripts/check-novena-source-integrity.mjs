import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { validateSourcePair } from './novena-source-integrity.mjs'
const fixtures={}
function source(lang){
 const sequence=[{day:1,blocks:['TEST FIXTURE '+lang]}]
 const bytes=Buffer.from(JSON.stringify({language:lang,sequence}))
 const path=lang+'.json'
 fixtures[path]=bytes
 return {edition:'TEST',author:'TEST',translator:'TEST',locator:'TEST',source_url:'https://example.invalid',rights_evidence:'TEST',text_path:path,sha256:createHash('sha256').update(bytes).digest('hex'),reviewer:'TEST',reviewed_at:'TEST',transcription:'faithful-source-copy',translation:'existing-published',scan_comparison:true,rights_review:true,sequence}
}
const make=()=>({origin:'published-human-source',approved:false,form:'repeated-daily',cadence:'daily',languages:{en:source('en'),es:source('es')},comparison:{reviewer:'TEST',evidence:'TEST',same_work:true,same_sequence:true}})
const read=p=>{if(!fixtures[p])throw Error('missing');return fixtures[p]}
assert.deepEqual(validateSourcePair(make(),read),[])
for(const change of [
 r=>r.origin='ai-generated',r=>r.approved=true,r=>r.cadence='weekly',
 r=>delete r.languages.es,r=>r.languages.es.translation='machine',
 r=>r.languages.en.sha256='0'.repeat(64),r=>r.languages.en.sequence[0].blocks.push('altered'),
 r=>r.languages.es.scan_comparison=false,r=>r.comparison.same_work=false,
 r=>r.languages.en.text_path='missing',r=>r.form='distinct-daily',
 r=>r.languages.es.text_path=r.languages.en.text_path
]){const r=make();change(r);assert.ok(validateSourcePair(r,read).length>0)}
console.log('Research intake checks passed (synthetic nonreligious fixtures only).')

// Disposable test fixture only. Never use as an approved edition.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {fileURLToPath} from 'node:url'
import {readWithin} from './novena-source-integrity.mjs'
const root=fileURLToPath(new URL('../../',import.meta.url))
const read=path=>readWithin(root,path)
const proposal=JSON.parse(read('docs/novenas/proposed-first-release.json'))
assert.equal(proposal.publication,'research-only')
assert.equal(proposal.approved,false)
assert.deepEqual(proposal.gates,{scan_verified:false,rights_cleared:false,sequence_reviewed:false,approved:false})
assert.equal(proposal.id,'st-joseph-seven-sorrows-joys-raccolta')
assert.equal(proposal.duration_days,9)
assert.equal(proposal.form,'repeated-daily')
const review=JSON.parse(read(proposal.review_record))
assert.equal(review.publication,'research-only')
assert.equal(review.approved,false)
export const languages={}
for(const lang of ['en','es']){
 const l=proposal.languages[lang]
 assert.equal(l.text_path,review.languages[lang].text_path)
 assert.equal(l.expected_sha256,review.languages[lang].sha256)
 const bytes=read(l.text_path)
 assert.equal(createHash('sha256').update(bytes).digest('hex'),l.expected_sha256)
 const data=JSON.parse(bytes)
 assert.equal(data.language,lang)
 assert.equal(data.sequence.length,1)
 assert.equal(data.sequence[0].day,1)
 assert.equal(data.sequence[0].blocks.length,10)
 languages[lang]={title:l.proposed_title,sourceLabel:l.source_edition+' · '+(l.display_locator??l.locator),sourceUrl:l.source_url,days:[data.sequence[0].blocks]}
}
if(process.argv[2]==='emit-test-fixture'){
 assert.equal(process.env.COMMUNE_RESEARCH_PREVIEW,'1')
 process.stdout.write('// DISPOSABLE RESEARCH PREVIEW; NOT APPROVED FOR PUBLICATION\nexport const APPROVED_NOVENAS=Object.freeze('+JSON.stringify([{id:'fixture',revision:'v1',approved:true,form:'repeated-daily',languages}])+')\n')
}

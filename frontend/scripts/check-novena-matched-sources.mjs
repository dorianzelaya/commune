import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const read=n=>JSON.parse(readFileSync(new URL('../../docs/novenas/'+n,import.meta.url),'utf8'))
const pairs=read('matched-source-candidates.json'),catalog=read('candidates.json')
assert.equal(pairs.publication,'research-only')
assert.equal(new Set(pairs.entries.map(e=>e.id)).size,pairs.entries.length)
for(const p of pairs.entries){
 assert.equal(p.days,9)
 assert.ok(['repeated-daily','distinct-daily'].includes(p.form))
 assert.ok(catalog.entries.find(e=>e.id===p.candidate)?.pairing_candidates.includes(p.id))
 for(const lang of ['english','spanish']) {
  assert.ok(p[lang].edition&&p[lang].locator&&p[lang].url.startsWith('https://')&&p[lang].evidence)
  assert.equal(p[lang].text,undefined)
 }
 assert.ok(p.novena_rule.url&&p.rights.us&&p.rights.source_country&&p.rights.digital)
 assert.deepEqual(p.gates,{scan_verified:false,rights_cleared:false,sequence_reviewed:false,approved:false})
}
assert.ok(catalog.entries.every(e=>!e.release.approved))
console.log('Matched-source evidence recorded; all publication gates remain closed.')

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const read=name=>JSON.parse(readFileSync(new URL('../../docs/novenas/'+name,import.meta.url),'utf8'))
const catalog=read('candidates.json'), withdrawn=read('bilingual-drafts.json')
assert.equal(catalog.schema_version,2)
assert.equal(catalog.publication,'research-only')
assert.equal(catalog.content_policy,'source-text-only')
assert.equal(catalog.entries.length,5)
assert.equal(new Set(catalog.entries.map(x=>x.id)).size,5)
assert.equal(withdrawn.publication,'withdrawn')
assert.deepEqual(withdrawn.entries,[])
assert.deepEqual(withdrawn.commonPrayers,{})
for(const e of catalog.entries){
  assert.equal(e.days,9)
  assert.ok(e.title.en&&e.title.es)
  assert.ok(e.source.edition&&e.source.url.startsWith('https://'))
  assert.equal(e.release.approved,false)
  assert.equal(e.release.english,'not-ingested')
  assert.equal(e.release.spanish,'not-ingested')
  assert.equal(e.release.matching_form,'unverified')
  assert.ok(!Object.hasOwn(e,'daily')&&!Object.hasOwn(e,'instructions')&&!Object.hasOwn(e,'draft_file'))
  assert.notEqual(e.rights.status,'cleared')
  if(e.id==='divine-mercy'){
    assert.equal(e.status,'rights-held')
    assert.equal(e.rights.status,'permission-required')
  } else {
    assert.equal(e.status,'source-located')
    assert.ok(e.spanish_sources.length)
    for(const s of e.spanish_sources) assert.ok(s.title&&s.edition&&s.url.startsWith('https://')&&s.evidence&&s.rights&&s.pairing)
  }
}
console.log('Source-only inventory and withdrawn generated drafts verified. No publication clearance implied.')

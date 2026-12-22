import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const read=name=>JSON.parse(readFileSync(new URL('../../docs/novenas/'+name,import.meta.url),'utf8'))
const drafts=read('bilingual-drafts.json'), candidates=read('candidates.json')
assert.equal(drafts.publication,'research-only')
assert.equal(drafts.entries.length,2)
for(const entry of drafts.entries) {
  assert.equal(entry.duration,9)
  assert.equal(entry.form,'repeated-daily')
  assert.equal(entry.gates.publication,'blocked')
  assert.equal(entry.gates.pastoral,'pending')
  assert.ok(entry.source.urls.length>=2)
  assert.ok(entry.source.evidence.includes('not inspected'))
  for(const field of ['title','description','instruction']) assert.ok(entry[field].en&&entry[field].es)
  assert.ok(entry.prayers.length>=2)
  for(const prayer of entry.prayers) {
    assert.ok(prayer.source&&prayer.text.en&&prayer.text.es)
    assert.notEqual(prayer.text.en,prayer.text.es)
  }
  const candidate=candidates.entries.find(x=>x.id===entry.id)
  assert.equal(candidate.draft_revision,entry.revision)
  assert.equal(candidate.rights.status,'pending-review')
}
assert.equal(candidates.entries.find(x=>x.id==='st-joseph').day_topics.length,9)
assert.equal(candidates.entries.find(x=>x.id==='divine-mercy').status,'rights-held')
console.log('Two complete bilingual repeated-day drafts; nine Joseph day topics; all publication gates remain closed.')

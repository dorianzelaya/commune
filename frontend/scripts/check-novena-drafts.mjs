import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const read=name=>JSON.parse(readFileSync(new URL('../../docs/novenas/'+name,import.meta.url),'utf8'))
const drafts=read('bilingual-drafts.json'), candidates=read('candidates.json')
const bilingual=x=>{assert.ok(typeof x?.en==='string'&&x.en.trim()&&typeof x?.es==='string'&&x.es.trim());assert.notEqual(x.en,x.es)}
assert.equal(drafts.publication,'research-only')
assert.equal(drafts.entries.length,4)
assert.equal(new Set(drafts.entries.map(e=>e.id)).size,4)
for(const entry of drafts.entries) {
  assert.equal(entry.duration,9)
  assert.equal(entry.gates.publication,'blocked')
  assert.equal(entry.gates.pastoral,'pending')
  assert.ok(entry.source.urls.length>=2)
  assert.ok(entry.source.evidence.includes('not inspected'))
  for(const field of ['title','description','instruction']) bilingual(entry[field])
  if(entry.form==='distinct-daily') {
    assert.deepEqual(entry.days.map(x=>x.day),[1,2,3,4,5,6,7,8,9])
    for(const day of entry.days){bilingual(day.theme);bilingual(day.prayer)}
  } else {
    assert.equal(entry.form,'repeated-daily')
    assert.ok(entry.prayers.length>=2)
    for(const prayer of entry.prayers){assert.ok(prayer.source);bilingual(prayer.text)}
  }
  for(const ref of [...(entry.beforeDaily||[]),...(entry.afterDaily||[])]) {
    assert.ok(Object.hasOwn(drafts.commonPrayers,ref.prayerId))
    assert.ok(Number.isInteger(ref.count)&&ref.count>=1&&ref.count<=3)
  }
  if(entry.closing)bilingual(entry.closing)
  const candidate=candidates.entries.find(x=>x.id===entry.id)
  assert.equal(candidate.draft_revision,entry.revision)
  assert.equal(candidate.rights.status,'pending-review')
}
for(const prayer of Object.values(drafts.commonPrayers))bilingual(prayer)
assert.equal(candidates.entries.find(x=>x.id==='st-joseph').day_topics.length,9)
assert.equal(candidates.entries.find(x=>x.id==='divine-mercy').status,'rights-held')
assert.ok(!drafts.entries.some(x=>x.id==='divine-mercy'))
console.log('Four bilingual editorial forms, nine ordered Joseph days, common prayer references, and closed publication gates passed.')

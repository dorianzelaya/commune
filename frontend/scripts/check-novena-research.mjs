import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const catalog=JSON.parse(readFileSync(new URL('../../docs/novenas/candidates.json',import.meta.url),'utf8'))
assert.equal(catalog.publication,'research-only')
assert.equal(catalog.schema_version,1)
assert.equal(catalog.entries.length,5)
assert.equal(new Set(catalog.entries.map(x=>x.id)).size,5)
for(const entry of catalog.entries) {
  assert.equal(entry.days,9)
  assert.ok(entry.title.en && entry.title.es)
  assert.ok(entry.source.edition && entry.source.locator && entry.source.url.startsWith('https://'))
  assert.ok(entry.rights.us && entry.rights.source_country && entry.rights.translation)
  assert.ok(['draft','source-located','rights-held'].includes(entry.status))
  assert.ok(entry.review.length)
  assert.notEqual(entry.rights.status,'cleared')
  if(entry.status==='draft') {
    if(entry.daily) assert.ok(entry.daily.en && entry.daily.es && entry.instructions.en && entry.instructions.es)
    else assert.ok(entry.draft_file && entry.draft_revision)
  } else assert.equal(entry.daily,undefined)
}
const mercy=catalog.entries.find(x=>x.id==='divine-mercy')
assert.equal(mercy.status,'rights-held')
assert.equal(mercy.rights.status,'permission-required')
assert.ok(mercy.source.permissions)
console.log('Five research candidates; four editorial drafts; no unreviewed text approved for publication.')

import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { ARTWORK, SHARED_ARTWORK } from '../src/data/saintsArtwork.js'
import { approvedCelebrationArtwork } from '../src/utils/saintsArtwork.js'
const keys = Object.keys(ARTWORK)
assert.equal(keys.length, 146)
assert.equal(Object.keys(SHARED_ARTWORK).length, 7)
const dir = new URL('../public/saints-artwork/', import.meta.url)
assert.equal(readdirSync(dir).filter(s=>s.endsWith('.webp')).length, keys.length)
const credits = JSON.parse(readFileSync(new URL('credits.json', dir)))
assert.equal(credits.length, keys.length)
for (const [id, work] of Object.entries(ARTWORK)) {
  assert.equal(work.url, '/saints-artwork/'+id+'.webp')
  const bytes = readFileSync(new URL(id+'.webp', dir))
  assert.equal(bytes.toString('ascii',0,4), 'RIFF')
  assert.equal(bytes.toString('ascii',8,12), 'WEBP')
  assert.equal(createHash('sha256').update(bytes).digest('hex'),work.sha256)
  const credit = credits.find(c=>c.asset===work.url)
  assert.equal(credit.sha256,work.sha256)
  assert.equal(credit.license_url,work.license_url)
  assert.equal(credit.source_url,work.source_url)
  assert.equal(credit.creator,work.artist)
  assert.ok(credit.modification && credit.title)
  for (const lang of ['en','es']) {
    const article = {id,name:'Approved name',meta:{visibility:'approved',lang},artwork:{state:'placeholder'}}
    const artwork=approvedCelebrationArtwork(article,lang)
    assert.equal(artwork.url,work.url)
    assert.ok(artwork.credit.includes(work.artist))
    assert.ok(artwork.credit.includes(lang==='es'?'WebP; sin recorte':'WebP; no additional crop'))
  }
}
for (const [id,target] of Object.entries(SHARED_ARTWORK)) {
  assert.ok(!Object.hasOwn(ARTWORK,id) && Object.hasOwn(ARTWORK,target))
  const article={id,name:'Approved name',meta:{visibility:'approved',lang:'en'},artwork:{state:'placeholder'}}
  assert.equal(approvedCelebrationArtwork(article,'en').url,ARTWORK[target].url)
}
const article={id:'our-lady-of-guadalupe',name:'Our Lady of Guadalupe',meta:{visibility:'approved',lang:'en'},artwork:{state:'placeholder'}}
assert.equal(approvedCelebrationArtwork(article,'en').url,'/saints-artwork/our-lady-of-guadalupe.webp')
assert.equal(approvedCelebrationArtwork({...article,meta:{visibility:'candidate',lang:'en'}},'en'),null)
assert.equal(approvedCelebrationArtwork(article,'es'),null)
assert.equal(approvedCelebrationArtwork({...article,id:'constructor'},'en').state,'placeholder')
assert.equal(approvedCelebrationArtwork({...article,id:'not-cleared'},'en').state,'placeholder')
const sealed={state:'approved_asset',url:'/existing.webp'}
assert.equal(approvedCelebrationArtwork({...article,artwork:sealed},'en'),sealed)
console.log('Validated all 146 file hashes, 7 reuse mappings, bilingual credits, and approval boundaries')

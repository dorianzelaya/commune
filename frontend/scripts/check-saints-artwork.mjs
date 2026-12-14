import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { ARTWORK, SHARED_ARTWORK, SHARED_ARTWORK_CONTEXT, ARTWORK_HELD } from '../src/data/saintsArtwork.js'
import { approvedCelebrationArtwork } from '../src/utils/saintsArtwork.js'
// Localized or shortened creator credits explicitly recorded in the reviewed catalog.
const creatorLabels = {
  'therese-of-lisieux': {en:'Thérèse de Lisieux',es:'Teresa de Lisieux'},
  'louis-de-montfort': {en:'Van de Vyvere-Petyt workshop',es:'Taller Van de Vyvere-Petyt'},
  'rose-philippine-duchesne': {es:'artista no identificado'},
  'pancras-of-rome': {en:'Lucas Cranach I',es:'Lucas Cranach I'},
}
const keys = Object.keys(ARTWORK)
assert.equal(keys.length, 248)
assert.equal(Object.keys(SHARED_ARTWORK).length, 12)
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
    assert.ok(artwork.credit.includes(creatorLabels[id]?.[lang] ?? work.artist), id+' '+lang+' creator attribution')
    assert.equal(artwork.caption,work.caption[lang])
    assert.equal(artwork.credit,work.credit_bilingual[lang])
    assert.equal(credit.credit_bilingual[lang],work.credit_bilingual[lang])
    assert.equal(credit.caption[lang],work.caption[lang])
    assert.ok(artwork.credit.includes('WebP'))
    assert.equal(artwork.show_caption,true)
    assert.ok(artwork.display_credit.includes(' — '), id+' '+lang+' compact credit')
    assert.equal(artwork.attribution_url, work.license.startsWith('CC BY') ? `/saints-artwork/attribution-${lang}.html#${id}` : null)
    if (artwork.attribution_url) {
      const html = readFileSync(new URL(`attribution-${lang}.html`, dir), 'utf8')
      assert.ok(html.includes(`id="${id}"`), id+' attribution anchor')
      assert.ok(html.includes(work.license_url), id+' attribution license')
    }
    assert.ok(!/https?:|\.(?:jpg|jpeg|png|tiff?|webp)\b|Converted to WebP|Conversión a WebP/i.test(artwork.display_credit), id+' '+lang+' no raw metadata')
  }
}
for (const [id,target] of Object.entries(SHARED_ARTWORK)) {
  assert.ok(!Object.hasOwn(ARTWORK,id) && Object.hasOwn(ARTWORK,target))
  const article={id,name:'Approved name',meta:{visibility:'approved',lang:'en'},artwork:{state:'placeholder'}}
  for (const lang of ['en','es']) {
    const result=approvedCelebrationArtwork({...article,meta:{visibility:'approved',lang}},lang)
    assert.equal(result.url,ARTWORK[target].url)
    assert.equal(result.caption,SHARED_ARTWORK_CONTEXT[id].caption[lang])
    assert.equal(result.contextual,true)
    assert.ok(result.display_credit.includes(' — '))
    assert.ok(result.credit.includes(ARTWORK[target].artist))
  }
}
const article={id:'our-lady-of-guadalupe',name:'Our Lady of Guadalupe',meta:{visibility:'approved',lang:'en'},artwork:{state:'placeholder'}}
assert.equal(approvedCelebrationArtwork(article,'en').url,'/saints-artwork/our-lady-of-guadalupe.webp')
assert.equal(approvedCelebrationArtwork({...article,meta:{visibility:'candidate',lang:'en'}},'en'),null)
assert.equal(approvedCelebrationArtwork(article,'es'),null)
assert.equal(approvedCelebrationArtwork({...article,id:'constructor'},'en').state,'placeholder')
assert.equal(approvedCelebrationArtwork({...article,id:'not-cleared'},'en').state,'placeholder')
const magallanes = approvedCelebrationArtwork({...article,id:'christopher-magallanes-and-companions'},'en')
assert.equal(magallanes.display_credit,'Parish church tower, Totatiche — Humberto')
assert.equal(magallanes.contextual,true)
assert.ok(magallanes.credit.includes('CC BY-SA 3.0'))
assert.ok(magallanes.caption.includes('not a depiction of the martyrs'))
assert.equal(approvedCelebrationArtwork({...article,id:'agatha'},'en').display_credit,'Saint Agatha (detail) — Francisco de Zurbarán')
assert.equal(approvedCelebrationArtwork({...article,id:'agatha',meta:{visibility:'approved',lang:'es'}},'es').display_credit,'Santa Águeda (detalle) — Francisco de Zurbarán')
assert.equal(approvedCelebrationArtwork({...article,id:'annunciation',meta:{visibility:'approved',lang:'es'}},'es').display_credit,'La Anunciación — Botticelli (Alessandro di Mariano Filipepi)')
const component = readFileSync(new URL('../src/pages/saintsFeasts/Detail.jsx',import.meta.url),'utf8').split('export function Artwork')[1].split('function biblePreviews')[0]
assert.ok(!/<details|<summary|artwork\.credit\b/.test(component), 'no artwork dropdown or raw visible credit')
const sealed={state:'approved_asset',url:'/existing.webp'}
assert.equal(approvedCelebrationArtwork({...article,artwork:sealed},'en'),sealed)
assert.equal(Object.keys(ARTWORK_HELD).length,4)
for (const id of Object.keys(ARTWORK_HELD)) {
  assert.ok(!Object.hasOwn(ARTWORK,id) && !Object.hasOwn(SHARED_ARTWORK,id))
  assert.equal(approvedCelebrationArtwork({...article,id},'en').state,'placeholder')
}
assert.equal(keys.length+Object.keys(SHARED_ARTWORK).length+Object.keys(ARTWORK_HELD).length,264)
console.log('Validated 248 file hashes, 12 reuse mappings, four holds, bilingual captions and approval boundaries')

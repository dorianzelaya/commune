import assert from 'node:assert/strict'
import { seasonalLandingFeature, seasonalLandingArtwork, seasonalLandingAdditional } from '../src/utils/saintsSeasonalFeature.js'
import { prepareLandingSnapshot } from '../src/utils/saintsLandingCache.js'
import { calendarObligationKey } from '../src/utils/saintsCalendar.js'

const day = (lang, season, name, extra = {}) => ({
  date: '2026-12-13', meta: { lang, visibility: 'approved', release_id: 'test' },
  season_label: season, occurrences: [{ role: 'primary', name, celebration_id: null }],
  obligation: 'obligatory', featured_article: null, ...extra,
})
const en = day('en', 'Advent', 'Third Sunday of Advent')
const es = day('es', 'Adviento', 'Tercer domingo de Adviento')
assert.equal(seasonalLandingFeature(en, 'en').subtitle, 'Gaudete Sunday')
assert.equal(seasonalLandingFeature(es, 'es').subtitle, 'Domingo de Gaudete')
assert.equal(seasonalLandingArtwork(en, 'en').url, '/saints-artwork/visitation-of-mary.webp')
assert.match(seasonalLandingArtwork(es, 'es').display_credit, /^La Visitación — /)
assert.equal(calendarObligationKey(en), 'saints.sundayObligation')
assert.equal(seasonalLandingAdditional(en, seasonalLandingFeature(en, 'en')), null)
for (const [lang, season, name, key] of [
  ['en', 'Advent', 'Monday of Advent', 'annunciation'],
  ['es', 'Navidad', 'Feria de Navidad', 'christmas'],
  ['en', 'Lent', 'Friday of Lent', 'good-friday'],
  ['es', 'Triduo Pascual', 'Sábado Santo', 'good-friday'],
  ['en', 'Easter', 'Monday of Easter', 'easter-sunday'],
  ['es', 'Tiempo Ordinario', 'Feria', 'christ-the-king-sunday'],
  ['en', 'Unrecognized', 'Weekday', 'christ-the-king-sunday'],
]) {
  const d = day(lang, season, name)
  assert.equal(seasonalLandingFeature(d, lang).title, name)
  assert.equal(seasonalLandingArtwork(d, lang).url, '/saints-artwork/' + key + '.webp')
  assert.equal(seasonalLandingArtwork(d, lang).contextual, true)
}
const extra = day('en', 'Advent', 'Third Sunday of Advent', { occurrences: [...en.occurrences, {role:'restricted',name:'Other observance'}], reading_options:[{label:'Reading'}] })
const additional = seasonalLandingAdditional(extra, seasonalLandingFeature(extra,'en'))
assert.equal(additional.occurrences.length, 1)
assert.equal(additional.obligation, null)
assert.equal(additional.reading_options.length, 1)
assert.equal(seasonalLandingFeature(null, 'en'), null)
assert.equal(seasonalLandingFeature(en, 'es'), null)
assert.equal(seasonalLandingFeature({...en,meta:{...en.meta,visibility:'candidate'}}, 'en'), null)
assert.equal(seasonalLandingFeature({...en,occurrences:[]}, 'en'), null)
const articleDay = {...en, featured_article:{id:'lucy'}}
assert.equal(seasonalLandingFeature(articleDay,'en'), null)
const artwork = {state:'approved_asset',url:'/saints-artwork/lucy.webp'}
const prepared = await prepareLandingSnapshot(en, () => {throw Error('No article')}, async work => ({...work,width:200,height:300}), d => seasonalLandingArtwork(d,'en'))
assert.equal(prepared.featured_artwork, null)
assert.equal(prepared.seasonal_artwork.width, 200)
assert.equal(prepared.artwork_unavailable,false)
const broken = await prepareLandingSnapshot(en, () => null, async () => null, d => seasonalLandingArtwork(d,'en'))
assert.equal(broken.seasonal_artwork,null)
assert.equal(broken.artwork_unavailable,true)
const existing = await prepareLandingSnapshot(articleDay, () => artwork, async work => work, () => {throw Error('No fallback for approved article')})
assert.equal(existing.featured_artwork,artwork)
assert.equal(existing.seasonal_artwork,null)
console.log('Seasonal landing: bilingual Sunday and weekday features, approved artwork, obligations, additional observances, preloading and existing profiles passed')

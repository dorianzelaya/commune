import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const source = readFileSync(new URL('../src/pages/SaintsFeasts.jsx', import.meta.url), 'utf8')
const landing = source.slice(source.indexOf('function Landing('), source.indexOf('function storedProfile('))
assert.ok(landing.startsWith('function Landing('))
const order = ['sf-landing-date', 'sf-feature-cross', 'readings-eyebrow', '<h2>{publishedArticle.name}</h2>', 'sf-feature-subtitle', '{introduction &&', '<Artwork artwork={approvedCelebrationArtwork(publishedArticle, lang)} />', 'sf-feature-link', 'sf-landing-explore']
let previous = -1
for (const item of order) {
  const at = landing.indexOf(item)
  assert.ok(at > previous, 'Landing content out of order: ' + item)
  previous = at
}
assert.equal(landing.split('<Artwork ').length, 2)
assert.ok(landing.includes('featured && publishedArticle'))
const css = readFileSync(new URL('../src/styles/saints-feasts.css', import.meta.url), 'utf8')
const img = css.match(/\.sf-feature \.sf-artwork img\s*\{([^}]+)\}/)?.[1] || ''
assert.match(img, /max-width:\s*min\(100%, 200px\)/)
assert.match(img, /max-height:\s*220px/)
assert.match(img, /object-fit:\s*contain/)
assert.match(css, /\.sf-feature:has\(\.sf-artwork:not\(\[hidden\]\)\) \.sf-feature-cross/)
console.log('Landing hierarchy, bounded artwork, and placeholder fallback checks passed')

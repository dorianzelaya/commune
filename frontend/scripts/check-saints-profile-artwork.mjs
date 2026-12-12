import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const source=readFileSync(new URL('../src/pages/saintsFeasts/Detail.jsx',import.meta.url),'utf8')
const profile=source.slice(source.indexOf('function ProfileFrontispiece('),source.indexOf('export function CelebrationDetail('))
const order=['<h1 className="sf-profile-name">','sf-designation','sf-profile-cross','<Artwork key={data.id} artwork={approvedCelebrationArtwork(data, lang)} />','sf-feature-ornament','sf-profile-facts']
let previous=-1
for(const item of order){const index=profile.indexOf(item);assert.ok(index>previous,'Profile content out of order: '+item);previous=index}
const css=readFileSync(new URL('../src/styles/saints-feasts.css',import.meta.url),'utf8')
const img=css.match(/\.sf-profile-frontispiece \.sf-artwork img\s*\{([^}]+)\}/)?.[1]||''
assert.match(img,/max-width:\s*min\(100%, 200px\)/)
assert.match(img,/max-height:\s*220px/)
assert.match(img,/object-fit:\s*contain/)
assert.match(css,/\.sf-profile-frontispiece:has\(\.sf-artwork:not\(\[hidden\]\)\) \.sf-profile-cross/)
assert.match(source,/artwork\.credit/)
assert.match(source,/artwork\.license_url/)
assert.match(source,/artwork\.source_url/)
console.log('Title-first profile, compact artwork, attribution and fallback checks passed')

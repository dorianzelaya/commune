import assert from 'node:assert/strict'
import { saintThumbnail } from '../src/utils/saintThumbnail.js'
const base={state:'approved_asset',url:'/saints-artwork/joseph.webp',license_url:'https://creativecommons.org/publicdomain/mark/1.0/'}
assert.deepEqual(saintThumbnail(base),{url:base.url,creditUrl:null,contextual:false})
assert.equal(saintThumbnail({...base,url:'//external.example/x'}),null)
assert.equal(saintThumbnail({...base,state:'placeholder'}),null)
assert.equal(saintThumbnail({...base,license_url:'https://creativecommons.org/licenses/by-sa/4.0/'}),null)
assert.deepEqual(saintThumbnail({...base,license_url:'https://creativecommons.org/licenses/by-sa/4.0/',attribution_url:'/saints-artwork/attribution-en.html#joseph',contextual:true}),{url:base.url,creditUrl:'/saints-artwork/attribution-en.html#joseph',contextual:true})
console.log('Compact saint thumbnail rights and context checks passed.')

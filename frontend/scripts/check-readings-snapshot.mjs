import assert from 'node:assert/strict'
import { currentReadingSnapshot, resolvedReadingLocation } from '../src/utils/readingsSnapshot.js'
const old={psalm_ref:'Judith 13:18bcde, 19'}
assert.equal(currentReadingSnapshot(old),false)
assert.equal(currentReadingSnapshot({...old,scripture_revision:2}),true)
assert.equal(currentReadingSnapshot({psalm_ref:'Judith 13:18BCDE,19.'}),false)
assert.equal(currentReadingSnapshot({psalm_ref:'Psalm 23:1-3'}),true)
assert.deepEqual(resolvedReadingLocation([{slot:'psalm',ref:old.psalm_ref,book_slug:'judith',chapter:13,verse:23,verse_end:25}],'psalm',old.psalm_ref,{OT:[{slug:'judith'}]}),{slug:'judith',chapter:13,verse:23,verseEnd:25,testament:'OT'})
assert.equal(resolvedReadingLocation([], 'psalm',old.psalm_ref,{OT:[]}),null)
console.log('Reading snapshot checks passed')

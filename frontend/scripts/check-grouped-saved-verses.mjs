import assert from 'node:assert/strict'
globalThis.localStorage={data:new Map(),getItem(k){return this.data.get(k)??null},setItem(k,v){this.data.set(k,String(v))}}
const {getSavedVerses,savedVerseAddresses,savedVerseNumbers}=await import('../src/utils/savedVerses.js')
const {toggleGroupedBlocks,selectionIsSaved,blockCoveredByBookmark}=await import('../src/utils/verseAddresses.js')
const meta={bookSlug:'john',bookName:'John',chapter:3}
const block=n=>({verse:n,text:'TEST '+n})
const chosen=[block(16),block(17),block(19)]
let list=toggleGroupedBlocks([],chosen,meta)
assert.equal(list.length,1)
assert.deepEqual(savedVerseAddresses(list[0]),[16,17,19])
assert.equal(savedVerseNumbers(list[0]),'16-17, 19')
assert.deepEqual(getSavedVerses(),list)
assert.equal(selectionIsSaved(list,'john',3,chosen),true)
assert.equal(selectionIsSaved(list,'john',3,[block(16)]),false)
assert.equal(blockCoveredByBookmark(list,'john',3,block(17)),true)
assert.equal(blockCoveredByBookmark(list,'john',3,block(18)),false)
list=toggleGroupedBlocks(list,[block(16)],meta)
assert.equal(list.length,2)
list=toggleGroupedBlocks(list,chosen,meta)
assert.equal(list.length,1)
const old={id:'john-3-11',...meta,verse:11,verseEnd:12,text:'legacy'}
assert.deepEqual(savedVerseAddresses(old),[11,12])
assert.deepEqual(toggleGroupedBlocks([old],[block(11),block(12)],meta),[])
const merged={verse:11,shared_verses:[11,12],native_label:'11',text:'TEST MERGED'}
list=toggleGroupedBlocks([], [merged,block(13),{verse:14,failed:true,text:'NOT SCRIPTURE'}],meta)
assert.equal(list.length,1)
assert.deepEqual(savedVerseAddresses(list[0]),[11,12,13])
assert.equal(list[0].text,'TEST MERGED TEST 13')
assert.equal(savedVerseNumbers(list[0]),'11-13')
assert.deepEqual(toggleGroupedBlocks(list,[merged,block(13)],meta),[])
console.log('Grouped storage checks passed')

const {savedBibleHash,parseSavedBibleHash}=await import('../src/utils/savedVerses.js')
const sparse={...meta,verse:16,verseNums:[16,17,19]}
assert.equal(savedBibleHash(sparse),'#saved/john/3/16,17,19')
assert.deepEqual(parseSavedBibleHash(savedBibleHash(sparse)),{slug:'john',chapter:3,verseNums:[16,17,19]})
assert.equal(savedBibleHash(old),'#saved/john/3/11,12')
assert.deepEqual(parseSavedBibleHash('#saved'),{shelf:true})
assert.deepEqual(parseSavedBibleHash('#saved/not-valid'),{shelf:true,invalid:true})
assert.equal(parseSavedBibleHash('#other'),null)

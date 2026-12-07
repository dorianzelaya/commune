// Checks the shared-address helpers the Spanish reader depends on.
//
//     node scripts/check-verse-addresses.mjs
//
// No test runner and no new dependency: this is plain node against the
// module the pages import, run from the repo root or from frontend/.
//
// The fixtures are the real output of scripture/spanish.py's
// chapter_blocks for the three shapes of difference between this Spanish
// edition and our shared addresses, plus an English chapter, which is the
// case that must not change. Regenerate them with:
//
//     python3 - <<'PY'
//     import gzip, json, sys; sys.path.insert(0, 'backend')
//     from scripture import spanish as sp
//     rows = json.load(gzip.open(
//         'backend/data/torres-amat-1884-es.json.gz', 'rt', encoding='utf-8'))['rows']
//     native = {r['verse']: r['text'] for r in rows
//               if r['book_slug'] == 'psalms' and r['chapter'] == 15}
//     print(json.dumps(sp.chapter_blocks('psalms', 15, native)[-1], ensure_ascii=False))
//     PY

import {
  sharedOf, verseLabel, blockSaved, bySharedAddress, isScriptureNotice,
  noticeRun, isNoticeBlock, chapterIsKeepable,
} from '../src/utils/verseAddresses.js'

// verseAddresses now imports the saved-verse store, which writes to
// localStorage. Nothing below saves anything, but the import has to resolve.
globalThis.localStorage = globalThis.localStorage || {
  _d: new Map(),
  getItem(k) { return this._d.has(k) ? this._d.get(k) : null },
  setItem(k, v) { this._d.set(k, String(v)) },
  removeItem(k) { this._d.delete(k) },
  clear() { this._d.clear() },
}

let failures = 0
function check(what, got, want) {
  const a = JSON.stringify(got)
  const b = JSON.stringify(want)
  if (a === b) return console.log(`  ok    ${what}`)
  failures++
  console.log(`  FAIL  ${what}\n          got  ${a}\n          want ${b}`)
}

// --- the three shapes, as the backend really emits them ------------------

// Their 4:11 carries our 4:11 and 4:12.
const merged = {
  verse: 11, shared_verses: [11, 12], native_verses: [11],
  native_label: '11', text: 'Y procureis vivir quietos...',
}
// Their 15:10 and 15:11 are our 15:10, joined.
const split = {
  verse: 10, shared_verses: [10], native_verses: [10, 11],
  native_label: '10-11', text: 'Porque yo sé que no has de abandonar...',
}
// Our Sirach 29:16 and 29:17 are not in this edition.
const absent = {
  verse: 16, shared_verses: [16], native_verses: [], native_label: '',
  text: 'Este pasaje no está incluido en esta edición de la Biblia.',
  unavailable: true, failed: false,
}
const absent17 = { ...absent, verse: 17, shared_verses: [17] }
// Our copy is short of this one, or of half of a split verse. A different
// fact and a different sentence.
const failed = {
  verse: 5, shared_verses: [5], native_verses: [], native_label: '',
  text: 'No se pudo cargar este pasaje.',
  unavailable: false, failed: true, missing_native: [5],
}
// English: no shared_verses, no native_label. Nothing may change here.
const english = { verse: 11, text: 'And that you use your endeavour...' }

console.log('shared addresses')
check('a merged verse answers for both of ours', sharedOf(merged), [11, 12])
check('a split verse answers for the one', sharedOf(split), [10])
check('an English verse answers for itself', sharedOf(english), [11])

console.log('\nthe margin')
check('a merged verse prints its own number', verseLabel(merged), '11')
check('a split verse prints both of its own', verseLabel(split), '10-11')
check('an English verse prints ours', verseLabel(english), '11')

console.log('\nsaved verses')
// A merged block is saved once, as a range at its first shared address.
// The real store's entry shape. scripts/check-saved-verses.mjs covers
// saving and unsaving in full; these three are the address side of it.
const saved = [{ id: '1-thessalonians-4-11', bookSlug: '1-thessalonians',
                 chapter: 4, verse: 11, verseEnd: 12 }]
check('the merged block reads as saved',
  blockSaved(saved, '1-thessalonians', 4, merged), true)
check('an unsaved block does not',
  blockSaved(saved, '1-thessalonians', 4,
    { verse: 13, shared_verses: [13] }), false)
check('English is unchanged: one address, one entry',
  blockSaved(saved, '1-thessalonians', 4, english), true)

console.log('\nlooking a chapter up by our numbers')
{
  // What the psalm stanzas do. A merged block answers for two addresses
  // from one source, so a stanza naming both prints the words once.
  const { text, source } = bySharedAddress([merged, { verse: 13, text: 'B' }])
  check('both of our addresses find the merged words',
    [text[11], text[12]], [merged.text, merged.text])
  check('and they share a source, so a stanza can print it once',
    source[11] === source[12], true)
  check('the next verse is its own source', source[13] !== source[12], true)
}
{
  // A split arrives already joined in the one block, so one address
  // carries both halves and nothing is lost.
  const { text } = bySharedAddress([split])
  check('a split verse arrives whole under our one address',
    text[10], split.text)
}
{
  const { text, source } = bySharedAddress([absent, { verse: 18, text: 'C' }])
  check('an absent verse contributes no text', text[16], undefined)
  check('and no source', source[16], undefined)
}
{
  const { text, source } = bySharedAddress(
    [{ verse: 1, text: 'A' }, { verse: 2, text: 'B' }])
  check('English is the one-to-one mapping it always was',
    [text[1], text[2], source[1], source[2]], ['A', 'B', 0, 1])
}

console.log('\nwhich chapter responses may be cached')
{
  const served = { verses: [{ verse: 1, text: 'A' }, { verse: 2, text: 'B' }] }
  check('a served chapter', chapterIsKeepable(served), true)
  check('a whole-chapter load failure',
    chapterIsKeepable({ verses: [], unavailable: failed.text }), false)
  check('an empty response', chapterIsKeepable({ verses: [] }), false)
  check('no response at all', chapterIsKeepable(null), false)
  // The case the whole-chapter check missed: the chapter was served, and
  // some of its verses could not be loaded. Those end when the missing
  // rows are imported, so caching the chapter would pin the gaps in place
  // for the rest of the session.
  check('a chapter with one verse-level failure',
    chapterIsKeepable({ verses: [{ verse: 1, text: 'A' }, failed] }), false)
  check('a failure in the last position too',
    chapterIsKeepable({ verses: [{ verse: 1, text: 'A' },
                                  { verse: 2, text: 'B' }, failed] }), false)
  // An edition omission is true of the printing and is kept, or Sirach 29
  // would never cache at all.
  check('a chapter with an edition omission is still cached',
    chapterIsKeepable({ verses: [{ verse: 15, text: 'A' }, absent, absent17,
                                 { verse: 18, text: 'B' }] }), true)
  // And once the rows are imported the same chapter is keepable.
  check('the repaired chapter is cached',
    chapterIsKeepable({ verses: [{ verse: 1, text: 'A' },
                                 { ...failed, failed: false, text: 'C' }] }),
    true)
}

console.log('\nconsolidated notices keep their addresses')
{
  // Sirach 29 renders one notice for 16 and 17, and the element that
  // survives has to answer for both or navigating to 29:17 finds nothing.
  const blocks = [{ verse: 15, text: 'A' }, absent, absent17,
                  { verse: 18, text: 'B' }]
  check('the run carries both addresses', noticeRun(blocks, 1), [16, 17])
  check('a run of one carries its own', noticeRun([failed], 0), [5])
  // Two different notices must not merge: they say different things.
  check('an omission and a load failure do not merge',
    noticeRun([absent, failed], 0), [16])
  check('and the failure run starts its own',
    noticeRun([absent, failed], 1), [5])
}

console.log('\nnotice blocks are never Scripture')
check('an edition omission', isNoticeBlock(absent), true)
check('a load failure', isNoticeBlock(failed), true)
check('an ordinary verse', isNoticeBlock(merged), false)
check('an English verse', isNoticeBlock(english), false)
check('a failed block contributes no text',
  bySharedAddress([failed]).text[5], undefined)

console.log('\nnotices are not Scripture')
check('the edition omission', isScriptureNotice(absent.text), true)
check('the load failure', isScriptureNotice(failed.text), true)
check('a verse that merely mentions a Bible',
  isScriptureNotice('Este pasaje es de la Biblia.'), false)
check('empty text', isScriptureNotice(''), false)

console.log(failures === 0
  ? '\nAll checks passed.'
  : `\n${failures} check(s) failed.`)
process.exit(failures === 0 ? 0 : 1)

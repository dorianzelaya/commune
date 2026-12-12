// Saved verses across a merged Spanish verse, against the real store.
//
//     node scripts/check-saved-verses.mjs
//
// This imports src/utils/savedVerses.js itself, not a stand-in for it. The
// earlier version of these checks passed a two-line fake isVerseSaved into
// blockSaved, which proved the helper called something but nothing about
// what the app actually does with the store: the id format, the toggle's
// add-or-remove rule, the write to localStorage, and the fact that a
// merged block is one entry with a verseEnd rather than two entries.
//
// localStorage is what the store writes to and node has none, so it gets a
// minimal in-memory one. Everything else is the real module.

globalThis.localStorage = {
  _d: new Map(),
  getItem(k) { return this._d.has(k) ? this._d.get(k) : null },
  setItem(k, v) { this._d.set(k, String(v)) },
  removeItem(k) { this._d.delete(k) },
  clear() { this._d.clear() },
}

const {
  getSavedVerses, isVerseSaved, toggleSavedVerse, savedVerseNumbers, verseId,
} = await import('../src/utils/savedVerses.js')
const {
  sharedOf, blockSaved, toggleSavedBlocks, savedAddressesOf, isNoticeBlock,
} = await import('../src/utils/verseAddresses.js')

let failures = 0
function check(what, got, want) {
  const a = JSON.stringify(got), b = JSON.stringify(want)
  if (a === b) return console.log(`  ok    ${what}`)
  failures++
  console.log(`  FAIL  ${what}\n          got  ${a}\n          want ${b}`)
}
function reset() { localStorage.clear() }

// The real blocks. 1 Thess 4:11 and 4:12 are one printed verse; in English
// they are two ordinary verses.
const SLUG = '1-thessalonians'
const merged = { verse: 11, shared_verses: [11, 12], native_verses: [11],
                 native_label: '11', text: 'Y procureis vivir quietos...',
                 unavailable: false, failed: false }
const en11 = { verse: 11, text: 'And that you use your endeavour...' }
const en12 = { verse: 12, text: 'And that you walk honestly...' }

// What the reader's save button runs. Not a restatement of it: Bible.jsx's
// handleSaveVerse works out which blocks are chosen and hands them to this
// same function, so these checks exercise the code that ships.
function save(list, v, bookName = '1 Tesalonicenses') {
  return saveAll(list, [v], bookName)
}
function saveAll(list, blocks, bookName = '1 Tesalonicenses') {
  return toggleSavedBlocks(list, blocks,
    { bookSlug: SLUG, bookName, chapter: 4 })
}
const isSaved = (list, v) => blockSaved(list, SLUG, 4, v)

console.log('saving a merged verse')
reset()
{
  let list = save([], merged)
  check('one entry, not two', list.length, 1)
  check('at the first shared address', list[0].id, verseId(SLUG, 4, 11))
  check('carrying the range', [list[0].verse, list[0].verseEnd], [11, 12])
  check('and the printed label', list[0].nativeLabel, '11')
  check('the saved list prints it as a passage', savedVerseNumbers(list[0]), '11-12')
  check('it reads as saved from the block', isSaved(list, merged), true)
  check('it persisted to the store', getSavedVerses().length, 1)
}

console.log('\nreachable from either shared address')
{
  const list = getSavedVerses()
  check('from our 11', isVerseSaved(list, SLUG, 4, 11), true)
  // 12 is not its own entry: the entry is the range starting at 11. The
  // block answers for both, which is what lights the star in the reader.
  check('from our 12, via the block', isSaved(list, merged), true)
  check('the star shows wherever the reader arrives',
    sharedOf(merged).map(n => isSaved(list, merged)), [true, true])
}

console.log('\nunsaving from either address')
reset()
{
  // Saved, then tapped again: the same block, so the same entry goes.
  let list = save([], merged)
  list = save(list, merged)
  check('tapping the block again removes it', list.length, 0)
  check('and the store is empty', getSavedVerses().length, 0)
}
reset()
{
  // Arrived at 4:12 from a reading, tapped the block there. Same entry id,
  // because the id comes from the block's first shared address and not from
  // where the reader came in.
  let list = save([], merged)
  const fromTwelve = { ...merged, verse: 12, shared_verses: [11, 12] }
  list = save(list, fromTwelve)
  check('tapping it after landing on 4:12 removes the same entry', list.length, 0)
}

console.log('\nsaved in Spanish, opened in English')
reset()
{
  const list = save([], merged)
  // The entry is at a shared address, so the English reader finds it.
  check('English 4:11 is saved', isSaved(list, en11), true)
  // English 4:12 is its own verse and was not saved on its own. This is
  // the same behaviour a range saved from Seek has had all along, so the
  // English reader is unchanged.
  check('English 4:12 is not, as with any saved range',
    isSaved(list, en12), false)
  check('the entry still reads as a passage', savedVerseNumbers(list[0]), '11-12')
  check('and its text is the Spanish that was saved',
    list[0].text, merged.text)
}

console.log('\nswitching language does not duplicate or lose anything')
reset()
{
  let list = save([], merged, '1 Tesalonicenses')
  const before = getSavedVerses().length
  // Switch to English and save the same verse from the English reader.
  list = save(list, en11, '1 Thessalonians')
  check('the English save removes the Spanish entry, same id',
    list.length, before - 1)
  // Save it again in English, then again in Spanish.
  list = save(list, en11, '1 Thessalonians')
  check('one entry after saving in English', list.length, 1)
  check('no verseEnd, because English 4:11 is one verse',
    list[0].verseEnd, undefined)
  list = save(list, merged, '1 Tesalonicenses')
  check('and the Spanish tap toggles that same entry off', list.length, 0)
  check('never two entries for one address', getSavedVerses().length, 0)
}

console.log('\noverlapping saved ranges')
reset()
{
  // A reading saved 4:11-14 earlier. Now the reader saves the merged
  // block, which is 4:11-12 and starts at the same address.
  let list = toggleSavedVerse([], { bookSlug: SLUG, bookName: 'x', chapter: 4,
                                    verse: 11, verseEnd: 14, text: 'range' })
  check('one entry to begin with', list.length, 1)
  list = save(list, merged)
  check('the same id, so it toggles rather than duplicating', list.length, 0)

  // A range that starts elsewhere is a different entry and coexists.
  reset()
  list = toggleSavedVerse([], { bookSlug: SLUG, bookName: 'x', chapter: 4,
                                verse: 10, verseEnd: 13, text: 'range' })
  list = save(list, merged)
  check('an overlapping range starting at 4:10 is its own entry',
    list.length, 2)
  check('both are in the store', getSavedVerses().length, 2)
  check('ids are distinct',
    new Set(list.map(v => v.id)).size, 2)
  check('the block still reads as saved', isSaved(list, merged), true)
}

console.log('\nno duplicates from repeated saves')
reset()
{
  let list = save([], merged)
  list = save(list, merged)      // off
  list = save(list, merged)      // on
  list = save(list, merged)      // off
  list = save(list, merged)      // on
  check('toggling five times leaves one entry', list.length, 1)
  check('and one in the store', getSavedVerses().length, 1)
  check('with no repeated ids',
    new Set(getSavedVerses().map(v => v.id)).size, 1)
}

console.log('\na verse this edition lacks cannot be saved')
{
  const absent = { verse: 16, shared_verses: [16], native_verses: [],
                   native_label: '', unavailable: true, failed: false,
                   text: 'Este pasaje no está incluido...' }
  const failed = { ...absent, unavailable: false, failed: true }
  check('an omission is a notice block', isNoticeBlock(absent), true)
  check('so is a load failure', isNoticeBlock(failed), true)
  check('an ordinary verse is not', isNoticeBlock(merged), false)
}

console.log('\nEnglish 4:12 saved on its own, then unsaved in Spanish')
reset()
{
  // The scenario, step by step. In English, 4:11 and 4:12 are two ordinary
  // verses and the reader saves only 4:12.
  let list = saveAll([], [en12], '1 Thessalonians')
  check('one entry, at 4:12', list.map(v => v.id), [verseId(SLUG, 4, 12)])
  check('and 4:11 is not saved', isVerseSaved(list, SLUG, 4, 11), false)

  // Switch to Spanish. 4:11 and 4:12 are one printed verse, so the reader
  // sees one block and it is starred.
  check('the merged block is starred', isSaved(list, merged), true)
  check('starred through 12, not 11',
    savedAddressesOf(list, SLUG, 4, merged), [12])

  // Tap it to unsave. This is the case that was broken: the block was
  // detected as saved via 12 and the toggle fired on 11, which had no
  // entry, so it added one. Two entries, and the star still lit.
  list = save(list, merged)
  check('the entry is gone', list.length, 0)
  check('nothing was added', list.map(v => v.id), [])
  check('the store agrees', getSavedVerses().length, 0)
  check('and the star is out', isSaved(list, merged), false)
}

console.log('\nthe same, with the entry under 4:11 instead')
reset()
{
  let list = saveAll([], [en11], '1 Thessalonians')
  check('starred through 11', savedAddressesOf(list, SLUG, 4, merged), [11])
  list = save(list, merged)
  check('also unsaves', list.length, 0)
}

console.log('\nand with an entry under both addresses')
reset()
{
  // Two separate English saves, then one Spanish tap over both.
  let list = saveAll([], [en11], '1 Thessalonians')
  list = saveAll(list, [en12], '1 Thessalonians')
  check('two entries', list.length, 2)
  check('both addresses', savedAddressesOf(list, SLUG, 4, merged), [11, 12])
  list = save(list, merged)
  check('one tap removes both, leaving nothing behind', list.length, 0)
  check('the store agrees', getSavedVerses().length, 0)
}

console.log('\nthe save button label agrees with the save button')
reset()
{
  // selectedIsSaved asks per block now. Asking isVerseSaved about each raw
  // selected address said "not saved" about 12 and offered to save
  // something the tap was about to remove.
  let list = saveAll([], [en12], '1 Thessalonians')
  const selected = [11, 12]
  const chosen = [merged].filter(v => !isNoticeBlock(v) &&
    sharedOf(v).some(n => selected.includes(n)))
  check('per block: saved', chosen.every(v => isSaved(list, v)), true)
  check('per raw address, as it was: wrong',
    selected.every(n => isVerseSaved(list, SLUG, 4, n)), false)
}

console.log('\na mixed selection still never deletes')
reset()
{
  const v13 = { verse: 13, shared_verses: [13], text: 'ES 13',
                native_label: '12', unavailable: false, failed: false }
  let list = saveAll([], [en12], '1 Thessalonians')   // merged block saved
  list = saveAll(list, [merged, v13])                 // one saved, one not
  check('the unsaved one was added', list.length, 2)
  check('the saved one was left exactly as it was',
    savedAddressesOf(list, SLUG, 4, merged), [12])
  // Now both are saved, so the next tap over both removes both.
  list = saveAll(list, [merged, v13])
  check('and now both go', list.length, 0)
}

console.log('\nnotice blocks are skipped, not saved')
reset()
{
  const absent = { verse: 16, shared_verses: [16], native_label: '',
                   unavailable: true, failed: false, text: 'no incluido' }
  const failed = { ...absent, verse: 17, shared_verses: [17],
                   unavailable: false, failed: true }
  check('a selection of notices alone saves nothing',
    saveAll([], [absent, failed]).length, 0)
  const list = saveAll([], [absent, merged, failed])
  check('mixed with a real verse, only the verse is saved', list.length, 1)
  check('at the verse\'s own address', list[0].id, verseId(SLUG, 4, 11))
}

console.log('\nMatthew 5 bookmarks keep their shared addresses')
reset()
{
  const context = { bookSlug: 'matthew', bookName: 'Mateo', chapter: 5 }
  const salt = { verse: 13, shared_verses: [13, 14], native_verses: [13],
                 native_label: '13', text: 'Vosotros sois la sal de la tierra.' }
  const oaths = { verse: 35, shared_verses: [35], native_verses: [34, 35],
                  native_label: '34-35', text: 'Yo os digo mas, que de ningun modo jureis.' }
  const oldBookmark = { id: 'matthew-5-14', ...context, verse: 14 }
  check('an existing shared 5:14 bookmark reaches the merged salt block',
    blockSaved([oldBookmark], 'matthew', 5, salt), true)
  check('toggling that salt block removes the old bookmark',
    toggleSavedBlocks([oldBookmark], [salt], context), [])
  const list = toggleSavedBlocks([], [salt, oaths], context)
  check('new saves keep shared IDs', list.map(v => v.id), ['matthew-5-13', 'matthew-5-35'])
  check('the salt bookmark retains both shared addresses',
    [list[0].verse, list[0].verseEnd], [13, 14])
  check('the oath bookmark retains the printed range', list[1].nativeLabel, '34-35')
  check('the English oath verse finds the same bookmark',
    blockSaved(list, 'matthew', 5, { verse: 35 }), true)
}

console.log(failures === 0
  ? '\nAll checks passed.'
  : `\n${failures} check(s) failed.`)
process.exit(failures === 0 ? 0 : 1)

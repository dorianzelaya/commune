// Shared addresses versus the printed edition's own verse numbers.
//
// Commune addresses Scripture by one shared set of numbers: the 1582/1610
// Douay's. That is what a saved verse stores, what navigation uses, what
// Seek and the Daily Readings resolve their citations to, and what a
// citation printed anywhere in the app means. Nothing here changes that.
//
// The Spanish edition is a different printing and numbers six of its 1,334
// chapters differently, so the backend sends one block per printed verse:
//
//   verse          the first shared address the block answers for
//   shared_verses  every shared address it answers for. Two of them where
//                  the edition prints two of our verses as one; one of
//                  them where it prints one of ours as two, in which case
//                  both halves arrive joined in the one block.
//   native_label   what belongs in the margin: the edition's own number,
//                  or "10-11" for a verse it splits.
//   unavailable    true for a verse this edition does not contain. The
//                  notice is the text, and there is nothing to save,
//                  share or tap.
//   failed         true when the mapping names verses this database does
//                  not hold, in whole or in part. A different fact from
//                  `unavailable` and a different sentence: that one is
//                  true of an 1884 printing forever, this one means our
//                  own copy is short and an import fixes it. Never merged,
//                  and in particular a split verse with only one half
//                  present is `failed`, never served as though whole.
//
// English sends none of the last three, so every helper here falls back to
// `verse` and the English reader behaves exactly as it did before any of
// this existed. That fallback is the contract: these are safe to use on
// any chapter in either language.

// With the .js extension, because scripts/check-saved-verses.mjs loads this
// module under bare node, which does not resolve extensionless paths. Vite
// resolves it either way.
import {
  isVerseSaved, toggleSavedVerse, removeSavedVerses,
  savedVerseAddresses, sameSavedSelection, toggleSavedSelection,
} from './savedVerses.js'

/** Every shared address a block answers for. */
export function sharedOf(v) {
  return v && v.shared_verses && v.shared_verses.length
    ? v.shared_verses
    : [v && v.verse]
}

/** What goes in the margin: the printed number, not ours. */
export function verseLabel(v) {
  return v && v.native_label ? v.native_label : `${v && v.verse}`
}

/**
 * Is this block saved, under any of its shared addresses?
 *
 * A merged block is saved once, as a range at its first shared address, so
 * tapping it and arriving at its second address both have to find it.
 * isVerseSaved itself is left alone: Seek, Learn and the Readings all share
 * it and none of their behaviour should change.
 */
export function blockSaved(savedVerses, slug, chapter, v) {
  return sharedOf(v).some(n => isVerseSaved(savedVerses, slug, chapter, n))
}

/** Which of a block's shared addresses actually have a saved entry. */
export function savedAddressesOf(savedVerses, slug, chapter, v) {
  return sharedOf(v).filter(n => isVerseSaved(savedVerses, slug, chapter, n))
}

/**
 * Save or unsave a set of blocks. This is the whole decision the reader's
 * save button makes, in one place, so it can be tested as the thing that
 * actually runs rather than re-described in a test.
 *
 * The rule the English reader has always had: adds whatever is not saved
 * yet, and removes only when every chosen block is already saved, so a
 * mixed selection never deletes.
 *
 * The part that was wrong: a block is detected as saved through *any* of
 * its shared addresses, and the removal then went through toggleSavedVerse
 * at the block's *first* address. Save English 4:12 on its own, switch to
 * Spanish, and tap the merged 4:11-12 block to unsave it: the block reads
 * as saved via 12, the toggle fires on 11, 11 has no entry, so it adds one.
 * Two entries, and the star still lit. Removal now goes by the addresses
 * that are actually saved.
 *
 * In English every block answers for one address, so all of this reduces to
 * what it did before.
 */
export function toggleSavedBlocks(savedVerses, blocks, meta) {
  const { bookSlug, bookName, chapter } = meta
  const usable = (blocks || []).filter(v => !isNoticeBlock(v))
  if (!usable.length) return savedVerses
  const allSaved = usable.every(
    v => blockSaved(savedVerses, bookSlug, chapter, v))
  if (allSaved) {
    // Every address of every chosen block, so whichever one the entry is
    // filed under goes, and a block saved under both goes once.
    const addresses = usable.flatMap(v => sharedOf(v))
    return removeSavedVerses(savedVerses, bookSlug, chapter, addresses)
  }
  let updated = savedVerses
  usable.forEach(v => {
    if (blockSaved(updated, bookSlug, chapter, v)) return   // leave it be
    const nums = sharedOf(v)
    updated = toggleSavedVerse(updated, {
      bookSlug,
      bookName,
      chapter,
      // The shared address, so this is the same entry as the same verse
      // saved in English, from Seek, or from a reading.
      verse: nums[0],
      // A merged block covers two shared addresses, and verseEnd is what
      // the saved list already uses to print "11-12".
      ...(nums.length > 1 ? { verseEnd: nums[nums.length - 1] } : {}),
      // What the margin showed when it was saved. The saved list reads in
      // whichever language it is opened in, so this records where the
      // words came from rather than a label to display.
      ...(v.native_label ? { nativeLabel: v.native_label } : {}),
      text: v.text,
    })
  })
  return updated
}

/**
 * The shared addresses of the run of notice blocks starting at `vi`.
 *
 * A run of consecutive verses this edition does not contain renders as one
 * notice rather than the same sentence repeated, but the element that
 * survives has to answer for every address in the run. Otherwise
 * navigating to Sirach 29:17 finds nothing in the page: its own block was
 * the one dropped, and the surviving one only claimed 29:16.
 *
 * `kind` matches on the same flag, so an edition omission and a load
 * failure never merge into one notice -- they are different sentences
 * about different things.
 */
export function noticeRun(blocks, vi) {
  const kind = blocks[vi].unavailable ? 'unavailable' : 'failed'
  const out = []
  for (let i = vi; i < blocks.length; i++) {
    const b = blocks[i]
    const isKind = b.unavailable ? 'unavailable' : (b.failed ? 'failed' : null)
    if (isKind !== kind) break
    out.push(...sharedOf(b))
  }
  return out
}

// May this chapter response be kept?
//
// No, when it carries a load failure. That notice means the dataset in the
// database is not the one the resolver maps, or our copy is short of the
// chapter: both are states that end the moment the import runs, and
// neither is a fact about the chapter. Cached, the reader who happened to
// open a chapter during the deployment window would keep seeing the notice
// for the rest of the session -- including on the prefetched neighbours
// they never even looked at -- and the only way out would be reloading the
// app. An edition omission is different and is cached like any other
// resolved text, but it arrives per verse inside a served chapter, never
// as the whole response.
export function chapterIsKeepable(data) {
  if (!data || data.unavailable) return false
  if (!Array.isArray(data.verses) || data.verses.length === 0) return false
  // Not only the whole-chapter notice. A served chapter can still carry
  // per-verse load failures, where the mapping names a verse this database
  // does not hold -- or holds only half of, for a verse the edition splits.
  // Those end the moment the missing rows are imported, exactly like the
  // whole-chapter case, so caching the chapter would pin the gaps in place
  // for the rest of the session and leave the reader no way back but
  // reloading the app. An edition omission is different: it is true of the
  // printing and is kept.
  return !data.verses.some(v => v && v.failed)
}

/** Is this block a notice rather than Scripture? */
export function isNoticeBlock(v) {
  return !!v && (!!v.unavailable || !!v.failed)
}

/**
 * {text, source} per shared address, for callers that look a chapter up by
 * our numbers rather than rendering it in order. The psalm stanzas do this.
 *
 * A verse the edition splits contributes both halves to the one shared
 * address. A verse it merges answers for two addresses from the one block,
 * so `source` is carried alongside: a caller joining consecutive addresses
 * uses it to print the words once rather than twice.
 */
export function bySharedAddress(blocks) {
  const text = {}
  const source = {}
  ;(blocks || []).forEach((v, i) => {
    if (isNoticeBlock(v)) return
    sharedOf(v).forEach(n => {
      text[n] = text[n] ? `${text[n]} ${v.text}` : v.text
      if (source[n] === undefined) source[n] = i
    })
  })
  return { text, source }
}

// The two sentences the backend sends in place of Scripture. The first is a
// fact about an 1884 printing and is true forever; the second means our own
// data or resolver did not produce the passage. Either way it is not
// Scripture, so it is not rendered as Scripture.
export const SCRIPTURE_NOTICES = [
  'Este pasaje no está incluido en esta edición de la Biblia.',
  'No se pudo cargar este pasaje.',
  'This Scripture passage could not be loaded.',
]

export function isScriptureNotice(text) {
  return !!text && SCRIPTURE_NOTICES.some(n => text.trim() === n)
}

export function selectedBlockAddresses(blocks) {
  return [...new Set((blocks||[]).filter(v=>!isNoticeBlock(v)).flatMap(sharedOf)
    .filter(n=>Number.isSafeInteger(n)&&n>0))].sort((a,b)=>a-b)
}
export function selectionIsSaved(list,slug,chapter,blocks) {
  const nums=selectedBlockAddresses(blocks)
  return nums.length>0&&list.some(v=>sameSavedSelection(v,slug,chapter,nums))
}
export function blockCoveredByBookmark(list,slug,chapter,block) {
  return list.some(v=>v.bookSlug===slug&&Number(v.chapter)===Number(chapter)&&
    sharedOf(block).some(n=>savedVerseAddresses(v).includes(n)))
}
export function toggleGroupedBlocks(list,blocks,meta) {
  const chosen=(blocks||[]).filter(v=>!isNoticeBlock(v)).sort((a,b)=>sharedOf(a)[0]-sharedOf(b)[0])
  const nums=selectedBlockAddresses(chosen)
  if(!nums.length)return list
  const consecutive=nums.every((n,i)=>i===0||n===nums[i-1]+1)
  return toggleSavedSelection(list,{...meta,verse:nums[0],verseNums:nums,
    text:chosen.map(v=>consecutive?v.text:verseLabel(v)+' '+v.text).join(' ')})
}

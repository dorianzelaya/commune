// The saved-verses store.
//
// This lived inside Bible.jsx until Seek's topic pages needed to save a
// passage too. Two copies of "what counts as saved" would have drifted
// the moment either one changed, so the reader, the Seek topic pages and
// anything else that saves scripture all go through these.
//
// One entry per verse, keyed by book slug, chapter and verse number, so a
// passage saved from Seek and the same verse saved from the reader are
// the same entry rather than a duplicate.

const KEY = 'saved_verses'

export function verseId(bookSlug, chapter, verseNum) {
  return `${bookSlug}-${chapter}-${verseNum}`
}

export function getSavedVerses() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || '[]')
  } catch {
    return []
  }
}

export function isVerseSaved(savedVerses, bookSlug, chapter, verseNum) {
  return savedVerses.some(v => v.id === verseId(bookSlug, chapter, verseNum))
}

export function toggleSavedVerse(savedVerses, entry) {
  const id = verseId(entry.bookSlug, entry.chapter, entry.verse)
  const exists = savedVerses.some(v => v.id === id)
  const updated = exists
    ? savedVerses.filter(v => v.id !== id)
    : [...savedVerses, { id, ...entry }]
  localStorage.setItem(KEY, JSON.stringify(updated))
  return updated
}

/**
 * Remove every saved entry at any of these addresses, in one write.
 *
 * toggleSavedVerse works from one address and flips it, which is right for
 * a single verse and wrong for a block that answers for two: it would have
 * to be told which of the two the entry is actually filed under, and if it
 * guesses it adds a second entry instead of removing the first. This takes
 * the addresses and removes whatever is there, so the caller does not have
 * to know.
 */
export function removeSavedVerses(savedVerses, bookSlug, chapter, verseNums) {
  const ids = new Set(verseNums.map(n => verseId(bookSlug, chapter, n)))
  const updated = savedVerses.filter(v => !ids.has(v.id))
  localStorage.setItem(KEY, JSON.stringify(updated))
  return updated
}

/** "12", or "12-14" when the entry is a passage rather than one verse. */
export function savedVerseNumbers(v) {
  return v.verseEnd && v.verseEnd !== v.verse ? `${v.verse}-${v.verseEnd}` : `${v.verse}`
}

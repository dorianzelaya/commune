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

// Legacy entries may have verseEnd; new ones record the exact selection.
export function savedVerseAddresses(v) {
  const first=Number(v.verse), last=Number(v.verseEnd??v.verse)
  const raw=Array.isArray(v.verseNums)&&v.verseNums.length?v.verseNums:
    Number.isSafeInteger(first)&&Number.isSafeInteger(last)&&first>0&&last>=first&&last-first<=1000?
    Array.from({length:last-first+1},(_,i)=>first+i):[]
  return [...new Set(raw.map(Number).filter(n=>Number.isSafeInteger(n)&&n>0))].sort((a,b)=>a-b)
}
export function savedVerseNumbers(v) {
  const nums=savedVerseAddresses(v),parts=[]
  for(let i=0;i<nums.length;){
    let j=i
    while(j+1<nums.length&&nums[j+1]===nums[j]+1)j++
    parts.push(i===j?String(nums[i]):nums[i]+'-'+nums[j]);i=j+1
  }
  return parts.join(', ')
}
export function sameSavedSelection(v,slug,chapter,nums) {
  return v.bookSlug===slug&&Number(v.chapter)===Number(chapter)&&savedVerseAddresses(v).join(',')===nums.join(',')
}
export function toggleSavedSelection(list,entry) {
  const nums=savedVerseAddresses(entry)
  if(!nums.length)return list
  const match=v=>sameSavedSelection(v,entry.bookSlug,entry.chapter,nums)
  // Toggle the exact selection, not unrelated overlapping bookmarks.
  const updated=list.some(match)?list.filter(v=>!match(v)):[
    ...list,{...entry,verse:nums[0],verseNums:nums,id:'selection:'+verseId(entry.bookSlug,entry.chapter,nums.join(','))}
  ]
  localStorage.setItem(KEY,JSON.stringify(updated))
  return updated
}

// Fragment destinations are local to the browser; no saved reference is
// sent to the server by a document navigation. Older single/range entries
// and new nonconsecutive groups all use exactly the same shared addresses.
export const SAVED_SHELF_HASH='#saved'
export function isSavedBibleHash(hash) {
  return hash===SAVED_SHELF_HASH || hash.startsWith(SAVED_SHELF_HASH+'/')
}
export function savedBibleHash(entry) {
  const nums=savedVerseAddresses(entry)
  const chapter=Number(entry.chapter)
  if(!entry.bookSlug || !Number.isSafeInteger(chapter) || chapter<1 || !nums.length)
    return SAVED_SHELF_HASH+'/invalid'
  return SAVED_SHELF_HASH+'/'+encodeURIComponent(entry.bookSlug)+'/'+chapter+'/'+nums.join(',')
}
export function parseSavedBibleHash(hash) {
  if(!isSavedBibleHash(hash)) return null
  if(hash===SAVED_SHELF_HASH) return {shelf:true}
  const match=/^#saved\/([^/]+)\/([1-9]\d*)\/([1-9]\d*(?:,[1-9]\d*)*)$/.exec(hash)
  if(!match || match[3].length>8000) return {shelf:true,invalid:true}
  try {
    const chapter=Number(match[2])
    const nums=match[3].split(',').map(Number)
    if(!Number.isSafeInteger(chapter)||nums.some(n=>!Number.isSafeInteger(n)))
      return {shelf:true,invalid:true}
    return {slug:decodeURIComponent(match[1]),chapter,verseNums:[...new Set(nums)].sort((a,b)=>a-b)}
  } catch {
    return {shelf:true,invalid:true}
  }
}

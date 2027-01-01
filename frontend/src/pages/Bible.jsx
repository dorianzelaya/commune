import { useState, useEffect, useRef, useLayoutEffect} from 'react'
import { useLang } from '../i18n/LanguageContext'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import BackButton from '../components/BackButton'
import { authFetch } from '../api'
import { getSavedVerses, savedVerseNumbers, savedBibleHash, parseSavedBibleHash, SAVED_SHELF_HASH } from '../utils/savedVerses'
// Shared addresses versus this Spanish edition's own verse numbers. See
// utils/verseAddresses.js: in English every one of these is the identity,
// which is what keeps the English reader exactly as it was.
import { sharedOf, verseLabel, blockCoveredByBookmark as blockIsSaved,
         toggleGroupedBlocks, selectionIsSaved, noticeRun, isNoticeBlock,
         chapterIsKeepable } from '../utils/verseAddresses'
import { copyText, shareText } from '../utils/shareText'
import { getLocalDateKey } from '../utils/dateKey'
import BIBLE_BOOKS, { getBookBySlug } from '../data/bible'
import { BOOK_SECTIONS } from '../data/bible'
// Aliased: this file already uses bookName for the stored field in
// bible_last_read and as a parameter of setLastRead.
import { bookName as bookLabel, localizeRef } from '../data/bibleIndex'
import PERICOPES from '../data/pericopes'
import PERICOPES_ES from '../data/pericopes.es'
import DAILY_VERSES from '../data/daily_verses'
import DAILY_VERSES_ES from '../data/daily_verses.es'

// A fresh launch starts at the testament picker. This runs once per page
// load rather than once per mount, so switching tabs inside a session
// still returns you to the book or the chapter you had open, while
// closing the app and coming back does not.
try {
  localStorage.removeItem('bible_testament')
  localStorage.removeItem('bible_book')
  localStorage.removeItem('bible_chapter')
} catch {}

function getReadChapters() {
  try {
    return JSON.parse(localStorage.getItem('bible_read_chapters') || '{}')
  } catch {
    return {}
  }
}

function toggleChapterRead(bookSlug, chapterNum) {
  const read = getReadChapters()
  if (!read[bookSlug]) read[bookSlug] = []
  if (read[bookSlug].includes(chapterNum)) {
    read[bookSlug] = read[bookSlug].filter(c => c !== chapterNum)
  } else {
    read[bookSlug].push(chapterNum)
  }
  localStorage.setItem('bible_read_chapters', JSON.stringify(read))
  return read
}

function getLastRead() {
  try {
    return JSON.parse(localStorage.getItem('bible_last_read') || 'null')
  } catch {
    return null
  }
}

function setLastRead(bookSlug, bookName, chapterNum) {
  localStorage.setItem('bible_last_read', JSON.stringify({
    bookSlug, bookName, chapter: chapterNum,
  }))
}

// Pick a position rather than a verse. The card then shows the same verse
// across re-renders, and switching language swaps the text instead of
// jumping to a different verse. daily_verses.es.js is generated from
// bible_verses_es and keeps the same month and day ordering.
function getRandomVersePick() {
  const months = Object.keys(DAILY_VERSES)
  const month = months[Math.floor(Math.random() * months.length)]
  return { month, index: Math.floor(Math.random() * DAILY_VERSES[month].length) }
}

// Saved bookmarks use shared verse addresses and the same local/account store.
// "3", "3-9", "3-9, 14" — runs collapse, gaps stay visible.
function formatVerseList(nums) {
  const sorted = [...nums].sort((a, b) => a - b)
  const parts = []
  let i = 0
  while (i < sorted.length) {
    let j = i
    while (j + 1 < sorted.length && sorted[j + 1] === sorted[j] + 1) j++
    parts.push(i === j ? `${sorted[i]}` : `${sorted[i]}-${sorted[j]}`)
    i = j + 1
  }
  return parts.join(', ')
}

function Bible() {
  const scrollRef = useRef(null)
  const { t, lang } = useLang()
  const location = useLocation()
  const navigate = useNavigate()

  // Set when the reader was opened from a Seek search result. The chapter is
  // shown without being adopted as the reader's position: for this entire
  // visit nothing writes bible_testament, bible_book, bible_chapter or
  // bible_last_read. Looking a verse up is not reading, so it must not move
  // where you left off or change the Continue Reading card. Opening the
  // Bible normally from the nav bar is a mount without this state and
  // behaves exactly as before.
  // State rather than read straight off location.state, because tapping the
  // Bible tab clears them: once the reader has been reset to its home view,
  // the visit is no longer a preview and reading from there should persist
  // normally again.
  // Saved entries have real browser destinations, independent of the
  // reader's in-place state and of the persisted Continue Reading pointer.
  const [savedRoute] = useState(() => {
    const route=parseSavedBibleHash(location.hash)
    if (!route || route.shelf) return route
    const target=getBookBySlug(route.slug)
    if (!target || route.chapter>target.chapters) return {shelf:true,invalid:true}
    return {...route,verse:route.verseNums[0],
      testament:BIBLE_BOOKS.OT.some(x=>x.slug===target.slug)?'OT':'NT'}
  })
  const [preview, setPreview] = useState(() => savedRoute
    ? {...savedRoute,saved:true} : location.state?.preview || null)
  const [returnTo, setReturnTo] = useState(() => savedRoute
    ? location.state?.returnTo === '/daily-walk?view=verses' ? '/daily-walk?view=verses' : null
    : location.state?.returnTo || null)
  const homeEntry=location.state?.bibleHome===true

  const [testament, setTestament] = useState(() => {
    if (preview) return preview.testament ?? null
    if (homeEntry) return null
    return localStorage.getItem('bible_testament') || null
  })
  const [book, setBook] = useState(() => {
    const slug = preview ? preview.slug : homeEntry ? null : localStorage.getItem('bible_book')
    return slug ? getBookBySlug(slug) : null
  })
  const [chapter, setChapter] = useState(() => {
    if (preview) return preview.chapter ?? null
    if (homeEntry) return null
    const ch = localStorage.getItem('bible_chapter')
    return ch ? parseInt(ch) : null
  })
  const [verses, setVerses] = useState([])
  // Set only when the backend declines to serve Spanish for this chapter.
  const [notice, setNotice] = useState('')
  // Set for the six chapters this Spanish edition numbers differently.
  const [editionNote, setEditionNote] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [chapterCache, setChapterCache] = useState({})
  const [direction, setDirection] = useState(0)
  const [readChapters, setReadChapters] = useState(getReadChapters)
  // Today's four passages, with the chapter each one opens at. The backend
  // resolves them, because a psalm citation arrives in Hebrew numbering
  // while this reader is Vulgate: "Psalm 98" is Vulgate 97, and resolving
  // that in the browser would quietly open the wrong psalm.
  const [todayReadings, setTodayReadings] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('cached_home_data') || 'null')
      return saved && saved.date === getLocalDateKey() ? (saved.locations || []) : []
    } catch {
      return []
    }
  })

  const [versePick] = useState(getRandomVersePick)
  const dailyVerse =
    (lang === 'es' ? DAILY_VERSES_ES : DAILY_VERSES)[versePick.month]?.[versePick.index] || null
  const [lastRead, setLastReadState] = useState(getLastRead)
  const [savedVerses, setSavedVerses] = useState(getSavedVerses)
  // 'saved' or 'history': the two shelves on the Bible home.
  const [shelf, setShelf] = useState(() => savedRoute?.shelf ? 'saved' : null)
  // Transient confirmation after copy, share or save.
  const [toast, setToast] = useState('')
  // Which book is open on the reading progress page, and where that page
  // was scrolled to when a chapter was opened from it.
  const [progOpen, setProgOpen] = useState(null)
  const progScroll = useRef(0)
  const [find, setFind] = useState('')
  // A verse arriving from a search result lands already highlighted. This
  // reuses the normal selection rather than inventing a second highlight
  // state, so the save bar appears with it, which is a fair next action
  // right after finding a verse.
  // preview.land means: scroll to this verse but do not select it, so the
  // save bar stays shut. Seek still selects; Learn and today's readings land.
  const [selectedVerses, setSelectedVerses] = useState(
    () => preview?.saved && preview?.verseNums ? preview.verseNums :
      (preview?.land || preview?.verse == null ? [] : [preview.verse]))
  // Which chapter the arriving selection belongs to, rather than a flag an
  // effect consumes: StrictMode runs effects twice, and the second run used
  // to wipe what the first one had just kept.
  const previewSelectAt = useRef(
    !preview?.land && preview?.verse != null ? preview.slug + ':' + preview.chapter : null)
  const scrolledToPreview = useRef(false)
  // A verse to land on after the chapter loads, set when a reading is
  // opened from this page's own list. The preview path above is for a verse
  // arriving through router state from Seek; this is the same idea for a
  // jump that never leaves the page.
  const pendingVerse = useRef(preview?.saved ? (preview.verse ?? null) : null)
  const chapterRequest = useRef(0)
  const [savedEntryError, setSavedEntryError] = useState(!!savedRoute?.invalid)
  // The verse a reading landed on. Separate from selectedVerse, which is
  // the tap-to-save selection and opens the save bar: arriving at a verse
  // is not asking to save it.
  const [landedVerse, setLandedVerse] = useState(preview?.land ? (preview.verse ?? null) : null)
  // The last verse of a landed passage. Null means the landing was a
  // single verse, so the range is just landedVerse.
  const [landedEnd, setLandedEnd] = useState(preview?.land ? (preview.verseEnd ?? null) : null)
  const landedAt = useRef(preview?.land ? preview.slug + ':' + preview.chapter : null)
  const dragStartX = useRef(null)
  const dragStartY = useRef(null)

  useEffect(() => {
    const img = new Image()
    img.src = '/parchment.png'
  }, [])

  // Fired by NavBar when the Bible tab is tapped while already on /bible.
  // Drops back to the testament picker from wherever you are, including a
  // chapter opened out of Seek. The saved position clears with it, via the
  // effects below, but bible_last_read does not, so Continue Reading still
  // offers the chapter you were actually reading.
  useEffect(() => {
    function reset() {
      pendingVerse.current=null
      chapterRequest.current++
      setLoading(false)
      setSavedEntryError(false)
      previewSelectAt.current=null
      setSelectedVerses([])
      setPreview(null)
      setReturnTo(null)
      setTestament(null)
      setBook(null)
      setChapter(null)
      setDirection(0)
      setShelf(null)
      setVerses([])
    }
    window.addEventListener('bible:reset', reset)
    return () => window.removeEventListener('bible:reset', reset)
  }, [])

  // Returning from the reader lands on the list rather than on a chapter
  // page, so the book you were in is scrolled back into view. Opening one
  // by tapping it does not scroll at all: the row is already under your
  // thumb, and moving it only hid the book's name under the header.
  // Two different arrivals at the same row. Tapping a book is a gesture,
  // so the list glides to it. Coming back from the reader is not: the
  // list should already be at the book you were reading, so that one is
  // instant and runs in a layout effect, before the frame is painted.
  // The second pass covers --header-h being republished by the page
  // wrapper after this runs, which would otherwise leave the row a few
  // pixels under the header.
  // Cards on the Bible home open a chapter directly, skipping the
  // testament and the book list. Back from the reader has to undo the
  // whole jump, or it lands on a book list you were never on.
  const fromHome = useRef(false)

  const prevChapter = useRef(chapter)
  useLayoutEffect(() => {
    const cameFromReader = prevChapter.current !== null
    prevChapter.current = chapter
    if (!book || chapter !== null) return
    const scroller = scrollRef.current
    const el = scroller?.querySelector(`[data-book="${book.slug}"]`)
    if (!el) return
    if (cameFromReader) el.scrollIntoView({ block: 'start' })
    const frame = requestAnimationFrame(() => {
      if (scrollRef.current === scroller && el.isConnected)
        el.scrollIntoView({ block: 'start', behavior: cameFromReader ? 'auto' : 'smooth' })
    })
    return () => cancelAnimationFrame(frame)
  }, [book, chapter])

  // The component stays mounted when a shelf closes, so its temporary
  // state has to be cleared on the transition or the next visit inherits
  // it. Completion data, saved verses and statistics are untouched.
  useEffect(() => {
    if (shelf) return
    setProgOpen(null)
    progScroll.current = 0
  }, [shelf])

  // Chapters opened from reading progress leave `testament` null, so
  // closing the reader falls through to the progress page rather than to
  // a book list. Arriving fresh starts at the top; arriving back from the
  // reader lands where it was, both before paint.
  useLayoutEffect(() => {
    if (shelf !== 'progress' || chapter !== null) return
    const el = scrollRef.current
    if (el) el.scrollTop = progScroll.current || 0
  }, [shelf, chapter])

  // Leaving the tab closes an open book. A book you were actually reading
  // still comes back, because that is restored from the chapter, not from
  // the open row.
  useEffect(() => () => {
    try {
      if (!localStorage.getItem('bible_chapter')) localStorage.removeItem('bible_book')
    } catch {}
  }, [])

  useEffect(() => {
    if (book && chapter) {
      loadChapter(book.slug, chapter)
    }
  }, [])

  useEffect(() => {
    if (preview) return
    if (testament) localStorage.setItem('bible_testament', testament)
    else localStorage.removeItem('bible_testament')
  }, [testament])

  useEffect(() => {
    if (preview) return
    if (book) localStorage.setItem('bible_book', book.slug)
    else localStorage.removeItem('bible_book')
  }, [book])

  useEffect(() => {
    if (preview) return
    if (chapter) localStorage.setItem('bible_chapter', chapter.toString())
    else localStorage.removeItem('bible_chapter')
  }, [chapter])

  // Screen boundaries own distinct scrollports. Keep the reader's node
  // stable across chapters so its existing page-turn animation survives.
  // Each new chapter starts at the top before paint.
  useLayoutEffect(() => {
    if (chapter !== null && scrollRef.current) scrollRef.current.scrollTop = 0
  }, [book, chapter])

  // Deselect any highlighted verse whenever the chapter changes. This also
  // fires once on mount, which would wipe a verse arriving from search
  // before it was ever seen, so that first run is skipped.
  useEffect(() => {
    if (book && chapter && previewSelectAt.current === book.slug + ':' + chapter) return
    setSelectedVerses([])
  }, [book, chapter])

  // The landed highlight lasts for the chapter it was opened at, then goes.
  useEffect(() => {
    if (book && chapter && landedAt.current === book.slug + ':' + chapter) return
    setLandedVerse(null); setLandedEnd(null)
  }, [book, chapter])

  // Bring the searched verse into view once the chapter has rendered. Once
  // only: paging to another chapter afterwards should start at the top as
  // usual. rAF waits for the chapter's enter animation to commit layout.
  useEffect(() => {
    if (scrolledToPreview.current) return
    if (preview?.saved || !preview?.verse || verses.length === 0) return
    scrolledToPreview.current = true
    const scroller = scrollRef.current
    const frame = requestAnimationFrame(() => {
      if (scrollRef.current !== scroller || !scroller?.isConnected) return
      // ~= matches one space-separated token in a merged verse block.
      scroller.querySelector(`[data-verses~="${preview.verse}"]`)?.scrollIntoView({ block: 'start' })
    })
    return () => cancelAnimationFrame(frame)
  }, [verses])

  // Land on the verse a reading starts at, once the chapter has rendered.
  // rAF so the enter animation has committed layout first.
  useEffect(() => {
    if (pendingVerse.current == null || loading || verses.length === 0) return
    const target = pendingVerse.current
    const scroller = scrollRef.current
    let frame, attempts=0, aligned=0
    // Scroll only the reader, not the enclosing app/document. A single
    // scrollIntoView can run before a mobile WebKit scrollport is ready.
    // Retry briefly across rendered frames; stop as soon as alignment is stable.
    function align() {
      if (scrollRef.current !== scroller || !scroller?.isConnected || pendingVerse.current !== target) return
      const el=scroller.querySelector(`[data-verses~="${target}"]`)
      if (el && scroller.clientHeight > 0) {
        const inset=(parseFloat(getComputedStyle(el).scrollMarginTop)||0)+
          (parseFloat(getComputedStyle(scroller).scrollPaddingTop)||0)
        const delta=el.getBoundingClientRect().top-scroller.getBoundingClientRect().top-scroller.clientTop-inset
        const top=Math.max(0,Math.min(scroller.scrollHeight-scroller.clientHeight,scroller.scrollTop+delta))
        if (Math.abs(scroller.scrollTop-top)<2) aligned++
        else { aligned=0; scroller.scrollTop=top }
        if (aligned>=2) { pendingVerse.current=null; return }
      }
      if (++attempts<30) frame=requestAnimationFrame(align)
    }
    frame=requestAnimationFrame(align)
    return () => cancelAnimationFrame(frame)
  }, [verses, loading, book, chapter])

  useEffect(() => {
    if (!book || !chapter) return

    if (chapter < book.chapters) {
      const nextKey = `${lang}-${book.slug}-${chapter + 1}`
      if (!chapterCache[nextKey]) {
        authFetch(`/bible/chapter/${book.slug}/${chapter + 1}?lang=${lang}`)
          .then(r => r.json())
          .then(data => { if (chapterIsKeepable(data)) setChapterCache(prev => ({ ...prev, [nextKey]: data })) })
          .catch(() => {})
      }
    }

    if (chapter > 1) {
      const prevKey = `${lang}-${book.slug}-${chapter - 1}`
      if (!chapterCache[prevKey]) {
        authFetch(`/bible/chapter/${book.slug}/${chapter - 1}?lang=${lang}`)
          .then(r => r.json())
          .then(data => { if (chapterIsKeepable(data)) setChapterCache(prev => ({ ...prev, [prevKey]: data })) })
          .catch(() => {})
      }
    }
  }, [book, chapter, lang])

  // Switching language must refetch: the verses on screen are in the
  // other language, and the cache key below no longer matches them.
  useEffect(() => {
    if (book && chapter) loadChapter(book.slug, chapter)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang])

  useEffect(() => {
    let cancelled = false
    async function loadToday() {
      try {
        const today = getLocalDateKey()
        const response = await authFetch(`/readings/today?date=${today}&lang=${lang}`)
        if (!response.ok) return
        const data = await response.json()
        if (cancelled) return
        setTodayReadings(data.locations || [])
        localStorage.setItem('cached_home_data', JSON.stringify(data))
      } catch (err) {
        // The page is still a Bible without it.
      }
    }
    loadToday()
    return () => { cancelled = true }
  }, [lang])

  function openReading(loc) {
    const b = getBookBySlug(loc.book_slug)
    if (!b) return
    const testamentFor = BIBLE_BOOKS.OT.some(x => x.slug === b.slug) ? 'OT' : 'NT'
    // Marked as a preview, which is what every guard in this file already
    // keys on: looking up today's reading is a lookup, not a reading
    // session, so it must not move "Continue reading" or overwrite the
    // stored position. Same reasoning as opening a verse from Seek.
    setPreview({
      slug: b.slug,
      chapter: loc.chapter,
      verse: loc.verse || null,
      testament: testamentFor,
    })
    if (loc.verse) {
      pendingVerse.current = loc.verse
      landedAt.current = b.slug + ':' + loc.chapter
      setLandedVerse(loc.verse)
    }
    setTestament(testamentFor)
    setBook(b)
    openChapter(b, loc.chapter)
  }

  async function loadChapter(bookSlug, chapterNum) {
    const request = ++chapterRequest.current
    const cacheKey = `${lang}-${bookSlug}-${chapterNum}`
    setError('')
    if (chapterCache[cacheKey]) {
      setLoading(false)
      const hit = chapterCache[cacheKey]
      setVerses(hit.verses || [])
      setNotice(hit.unavailable || '')
      setEditionNote(hit.edition_note || '')
      return
    }
    setLoading(true)
    setError('')
    try {
      const response = await authFetch(
        `/bible/chapter/${bookSlug}/${chapterNum}?lang=${lang}`)
      if (!response.ok) throw new Error(t('bible.loadError'))
      const data = await response.json()
      if (request !== chapterRequest.current) return
      setVerses(data.verses || [])
      // Spanish only, and only when the backend declines to serve: the
      // dataset in the database is not the one its resolver maps, or the
      // chapter is not in our copy. Either way it says so in Spanish
      // instead of handing back the English text under a Spanish heading.
      setNotice(data.unavailable || '')
      // Why this chapter's numbers are not the printed edition's.
      setEditionNote(data.edition_note || '')
      if (chapterIsKeepable(data)) {
        setChapterCache(prev => ({ ...prev, [cacheKey]: data }))
      }
    } catch (err) {
      if (request === chapterRequest.current) setError(err.message)
    } finally {
      if (request === chapterRequest.current) setLoading(false)
    }
  }

  // Opening a chapter is not a page turn. Clear any direction left over
  // from a previous reading session, regardless of the entry point.
  function openChapter(targetBook, num) {
    setDirection(0)
    setChapter(num)
    loadChapter(targetBook.slug, num)
  }

  function goToChapter(num, dir) {
    pendingVerse.current=null
    previewSelectAt.current=null
    setDirection(dir)
    setChapter(num)
    loadChapter(book.slug, num)
  }

  function handleToggleRead() {
    const updated = toggleChapterRead(book.slug, chapter)
    setReadChapters({ ...updated })
  }

  // Takes the block, not a number: where the Spanish edition prints our
  // 4:11 and 4:12 as one verse, tapping it selects both shared addresses,
  // so saving and sharing cover the words on screen exactly once and a
  // range built from the selection has no hole in it.
  function handleVerseTap(v) {
    if (isNoticeBlock(v)) return
    setLandedVerse(null); setLandedEnd(null)
    const nums = sharedOf(v)
    setSelectedVerses(prev => (nums.every(n => prev.includes(n))
      ? prev.filter(n => !nums.includes(n))
      : [...new Set([...prev, ...nums])].sort((a, b) => a - b)))
  }

  function handleSaveVerse() {
    if (selectedVerses.length === 0 || !book) return
    // A block is chosen when any of its shared addresses is selected, which
    // is how a merged verse selected from its second address still saves.
    const chosen = verses.filter(v => !isNoticeBlock(v) &&
      sharedOf(v).some(n => selectedVerses.includes(n)))
    if (chosen.length === 0) return
    // One bookmark per selection; the grouped-store checks exercise this helper.
    setSavedVerses(toggleGroupedBlocks(savedVerses, chosen, {
      bookSlug: book.slug, bookName: book.name, chapter,
    }))
    setSelectedVerses([])
  }

  function handleTouchStart(e) {
    dragStartX.current = e.touches[0].clientX
    dragStartY.current = e.touches[0].clientY
  }

  function handleTouchEnd(e) {
    if (dragStartX.current === null) return
    const dx = e.changedTouches[0].clientX - dragStartX.current
    const dy = e.changedTouches[0].clientY - dragStartY.current
    dragStartX.current = null
    dragStartY.current = null
    if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.5) return
    if (dx < 0 && chapter < book.chapters) goToChapter(chapter + 1, 1)
    else if (dx > 0 && chapter > 1) goToChapter(chapter - 1, -1)
  }

  useEffect(() => {
    if (preview) return
    if (book && chapter) {
      setLastRead(book.slug, book.name, chapter)
      setLastReadState({ bookSlug: book.slug, bookName: book.name, chapter })
    }
  }, [book, chapter])

  const slideVariants = {
    enter: (dir) => dir === 0
      ? { x: 0, opacity: 1, transition: { duration: 0 } }
      : { x: dir > 0 ? 200 : -200, opacity: 0 },
    center: { x: 0, opacity: 1 },
    exit: (dir) => dir === 0
      ? { x: 0, opacity: 1, transition: { duration: 0 } }
      : { x: dir > 0 ? -200 : 200, opacity: 0 },
  }

  // Chapter reading view
  if (chapter !== null && book !== null) {
    const alreadyRead = readChapters[book.slug]?.includes(chapter)
    const L = (en, es) => (lang === 'es' ? es : en)
    // The action toggles the exact group, while the stars show coverage by any bookmark.
    const selectedIsSaved = selectionIsSaved(savedVerses, book.slug, chapter,
      verses.filter(v => !isNoticeBlock(v) && sharedOf(v).some(n => selectedVerses.includes(n))))
    const selRef = `${bookLabel(book, lang)} ${chapter}:${formatVerseList(selectedVerses)}`

    // Consecutive verses read as prose; a scattered selection keeps its
    // numbers, otherwise the quote silently joins unrelated lines.
    function selectedScripture() {
      const chosen = verses
        .filter(v => !isNoticeBlock(v) &&
          sharedOf(v).some(n => selectedVerses.includes(n)))
        .sort((a, b) => a.verse - b.verse)
      // Consecutive by shared address, which is what the citation is in: a
      // block that answers for 11 and 12 runs on into 13.
      const runs = chosen.every((v, i) => {
        if (i === 0) return true
        const prev = sharedOf(chosen[i - 1])
        return sharedOf(v)[0] === prev[prev.length - 1] + 1 ||
          sharedOf(v)[0] === prev[prev.length - 1]
      })
      const body = runs
        ? chosen.map(v => v.text).join(' ')
        // The printed number, so a Spanish quote can be found in a Spanish
        // Bible. The citation at the end stays in shared addresses, which
        // is what every other citation in the app is in.
        : chosen.map(v => `${verseLabel(v)} ${v.text}`).join(' ')
      return `\u201C${body}\u201D \u2014 ${selRef}`
    }

    function flash(msg) {
      setToast(msg)
      setTimeout(() => setToast(''), 1800)
    }

    async function copyScripture() {
      await copyText(selectedScripture())
      flash(L('Copied', 'Copiado'))
    }

    async function shareScripture() {
      // Falls through to the clipboard where there is no share sheet,
      // and says so, which is what the reader has always done.
      if (await shareText(selectedScripture()) === 'copied') {
        flash(L('Copied', 'Copiado'))
      }
    }

    return (
      <div className="page">
        <div className="page-header">
          <BackButton
            onClick={() => {
              if (returnTo) { navigate(returnTo); return }
              setDirection(0)
              if (preview?.saved) {
                navigate('/bible'+SAVED_SHELF_HASH,{replace:true})
                return
              }
              if (fromHome.current) {
                fromHome.current = false
                setChapter(null)
                setBook(null)
                setTestament(null)
                return
              }
              setChapter(null)
              setVerses([])
            }}
          />
          <p className="readings-eyebrow">{bookLabel(book, lang)}</p>
          <div className="bible-chapter-title-row">
            <h1 className="bible-chapter-title">{t('bible.chapterN', { n: chapter })}</h1>
            <button
              className={`bible-read-toggle ${alreadyRead ? 'read' : ''}`}
              onClick={handleToggleRead}
              aria-label={alreadyRead ? t('bible.markChapterUnread') : t('bible.markChapterRead')}
            >
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none"
                   stroke="currentColor" strokeWidth="2"
                   strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="9" />
                {/* Always rendered so the tick can fade rather than appear. */}
                <polyline points="8.5 12.2 11 14.7 15.7 9.7" />
              </svg>
              <span className="bible-read-toggle-label">
                {alreadyRead ? L('Completed', 'Completado') : L('Mark as read', 'Marcar leído')}
              </span>
            </button>
          </div>
        </div>
        <div key="reader" ref={scrollRef} className={`page-content ${selectedVerses.length ? 'has-action-bar' : ''}`}>
          <AnimatePresence initial={false} mode="wait" custom={direction}>
            <motion.div
              key={`${book.slug}:${chapter}`}
              custom={direction}
              variants={slideVariants}
              initial={direction === 0 ? false : "enter"}
              animate="center"
              exit="exit"
              transition={{ duration: 0.18, ease: 'easeOut' }}
            >
              {loading && <p className="readings-loading">{t('common.loading')}</p>}
              {error && <p className="auth-error">{error}</p>}
              {/* Spanish, and only when the backend declined to serve this
                  chapter: the dataset in the database is not the one its
                  resolver maps, or the chapter is not in our copy. It says
                  so in Spanish instead of quietly showing the English. */}
              {!loading && !error && notice && verses.length === 0 && (
                <div className="bible-chapter-notice">
                  <p className="bible-search-empty">{notice}</p>
                  {/* Nothing was cached, so this refetches rather than
                      re-reading the failure, and the reader does not have
                      to reload the app to get the chapter once the import
                      has run. Navigating away and back works too, for the
                      same reason. */}
                  <button
                    type="button"
                    className="bible-retry-btn"
                    onClick={() => loadChapter(book.slug, chapter)}
                  >
                    {L('Try again', 'Reintentar')}
                  </button>
                </div>
              )}
              {/* Six chapters of the Spanish edition are numbered
                  differently from the addresses the rest of the app
                  navigates by, so the margin here is not the number a
                  citation would use. Said in one sentence, in the reader's
                  language. The backend also sends the editorial note that
                  records which verses differ and why; that is for the
                  audit trail and the migration previews, not for a reader,
                  so it is not printed. */}
              {!loading && editionNote && verses.length > 0 && (
                <p className="bible-edition-note">
                  {L('This chapter is numbered as the 1884 edition prints it, '
                     + 'which differs from the verse numbers used elsewhere in '
                     + 'Commune.',
                     'Este capítulo lleva la numeración de la edición de 1884, '
                     + 'distinta de la que se usa en el resto de Commune.')}
                </p>
              )}
              {!loading && verses.length > 0 && (
                <div className="bible-verses">
                  {verses.map((v, vi) => {
                    const headings = lang === 'es' ? PERICOPES_ES : PERICOPES
                    const mine = sharedOf(v)
                    const first = mine[0]
                    const last = mine[mine.length - 1]
                    const at = headings[book.slug]?.[chapter]
                    // Keyed by shared address, so a heading at our 4:12
                    // still appears where the edition prints 4:12 inside
                    // its 4:11. First match wins: a block answering for two
                    // addresses cannot carry two headings.
                    const heading = at && mine.map(n => at[n]).find(Boolean)
                    const saved = blockIsSaved(savedVerses, book.slug, chapter, v)
                    const isSelected = mine.some(n => selectedVerses.includes(n))
                    // A section heading breaks the landed band: the verse under
                    // it starts a fresh block instead of being pulled up into the
                    // heading, and the verse above it closes off.
                    const nextShared = sharedOf(verses[vi + 1] || {})
                    const nextHeading = at &&
                      nextShared.map(n => at[n]).find(Boolean)
                    const landedTo = landedEnd || landedVerse
                    const inLanded = landedVerse != null &&
                      mine.some(n => n >= landedVerse && n <= landedTo)
                    const bandStart = inLanded &&
                      (mine.includes(landedVerse) || !!heading)
                    const bandEnd = inLanded &&
                      (mine.includes(landedTo) || !!nextHeading)
                    // The run is measured from the block's own ends, so a
                    // merged block does not read as a one-verse island.
                    const selStart = isSelected &&
                      (!selectedVerses.includes(first - 1) || !!heading)
                    const selEnd = isSelected &&
                      (!selectedVerses.includes(last + 1) || !!nextHeading)
                    if (isNoticeBlock(v)) {
                      // A verse this edition does not contain. The notice
                      // stands in its place rather than a neighbour's
                      // words, and it is not tappable, saveable or
                      // shareable.
                      //
                      // One notice per run, not per verse: Sirach 29 is
                      // missing two in a row, and printing the same
                      // sentence twice reads as a fault in the app rather
                      // than a gap in the book. The run still ends exactly
                      // where the edition picks up again, so a partly
                      // available passage still shows which part is there.
                      const sameAsPrev = isNoticeBlock(verses[vi - 1]) &&
                        !!verses[vi - 1].unavailable === !!v.unavailable
                      if (sameAsPrev) return null
                      // Every address in the run, so navigating to any of
                      // them finds this element. Dropping the repeated
                      // sentences must not drop the addresses with them.
                      const run = noticeRun(verses, vi)
                      return (
                        <div key={`gap-${first}-${vi}`}>
                          {heading && <p className="bible-section-heading">{heading}</p>}
                          <div className="bible-verse is-unavailable"
                               data-verse={run[0]}
                               data-verses={run.join(' ')}>
                            {/* No number. There is no printed verse here,
                                and our own number would read as this
                                edition's, which in this chapter it is
                                not: our 18 is printed as its 16. */}
                            <span className="bible-verse-num" aria-hidden="true" />
                            <span className="bible-verse-text">{v.text}</span>
                          </div>
                        </div>
                      )
                    }
                    return (
                      <div key={`${first}-${vi}`}>
                        {heading && <p className="bible-section-heading">{heading}</p>}
                        <div
                          data-verse={first}
                          data-verses={mine.join(' ')}
                          className={`bible-verse ${isSelected ? 'selected' : ''} ${selStart ? 'selected-start' : ''} ${selEnd ? 'selected-end' : ''} ${saved ? 'saved' : ''} ${inLanded ? 'landed' : ''} ${bandStart ? 'landed-start' : ''} ${bandEnd ? 'landed-end' : ''} ${heading ? 'has-heading' : ''}`}
                          onClick={() => handleVerseTap(v)}
                        >
                          <span className="bible-verse-num">{verseLabel(v)}</span>
                          <span className="bible-verse-text">{v.text}</span>
                          {saved && <span className="bible-verse-saved-mark">★</span>}
                          {isSelected && (
                            <svg className="bible-verse-check" viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                              <polyline points="4 12.5 9.5 18 20 6" />
                            </svg>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
              {!loading && !error && verses.length > 0 && (
                <div className="bible-nav-row">
                  {chapter > 1 && (
                    <button className="bible-nav-btn is-prev" onClick={() => goToChapter(chapter - 1, -1)}>
                      <svg className="bible-nav-chev" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="M15 18l-6-6 6-6" />
                      </svg>
                      <span className="bible-nav-text">
                        <span className="bible-nav-label">{L('Previous', 'Anterior')}</span>
                        <span className="bible-nav-chapter">{t('bible.chapterN', { n: chapter - 1 })}</span>
                      </span>
                    </button>
                  )}
                  {chapter < book.chapters && (
                    <button className="bible-nav-btn is-next" onClick={() => goToChapter(chapter + 1, 1)}>
                      <span className="bible-nav-text">
                        <span className="bible-nav-label">{L('Next', 'Siguiente')}</span>
                        <span className="bible-nav-chapter">{t('bible.chapterN', { n: chapter + 1 })}</span>
                      </span>
                      <svg className="bible-nav-chev" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="M9 18l6-6-6-6" />
                      </svg>
                    </button>
                  )}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>

        {selectedVerses.length > 0 && (
          <div className="bible-action-bar">
            <div className="bible-action-head">
              <span className="bible-action-ref">{selRef}</span>
              <span className="bible-action-count">
                {selectedVerses.length} {selectedVerses.length === 1 ? L('verse', 'versículo') : L('verses', 'versículos')}
              </span>
              <button
                className="bible-action-close"
                onClick={() => setSelectedVerses([])}
                aria-label={L('Clear selection', 'Quitar la selección')}
              >
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                  <path d="M18 6L6 18" />
                  <path d="M6 6l12 12" />
                </svg>
              </button>
            </div>
            <div className="bible-action-row">
              <button className={`bible-action-btn ${selectedIsSaved ? 'on' : ''}`} onClick={() => { handleSaveVerse(); flash(selectedIsSaved ? L('Removed', 'Quitado') : L('Saved', 'Guardado')) }}>
                <svg viewBox="0 0 24 24" width="17" height="17" fill={selectedIsSaved ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M6 3h12a1 1 0 011 1v17l-7-4-7 4V4a1 1 0 011-1z" />
                </svg>
                <span>{selectedIsSaved ? L('Saved', 'Guardado') : L('Save', 'Guardar')}</span>
              </button>
              <button className="bible-action-btn" onClick={copyScripture}>
                <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <rect x="9" y="9" width="12" height="12" rx="2" />
                  <path d="M5 15V5a2 2 0 012-2h10" />
                </svg>
                <span>{L('Copy', 'Copiar')}</span>
              </button>
              <button className="bible-action-btn" onClick={shareScripture}>
                <svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M12 16V4" />
                  <path d="M8 8l4-4 4 4" />
                  <path d="M5 14v5a1 1 0 001 1h12a1 1 0 001-1v-5" />
                </svg>
                <span>{L('Share', 'Compartir')}</span>
              </button>
            </div>
          </div>
        )}
        {toast && <div className="bible-toast">{toast}</div>}
      </div>
    )
  }

  // Book list view
  if (testament !== null) {
    const books = BIBLE_BOOKS[testament]

    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={() => { setBook(null); setTestament(null) }} />
          <p className="readings-eyebrow">{t('bible.edition')}</p>
          <h1 className="bible-testament-title">
            {testament === 'OT' ? t('bible.old') : t('bible.new')}
          </h1>
        </div>
        <div key={'books:' + testament} ref={scrollRef} className="page-content">
          <div className="bible-book-list">
            {books.reduce((groups, b) => {
              // The canon is already in order, so a new divider starts wherever
              // the section changes. Nothing to sort and nothing to keep in sync.
              const last = groups[groups.length - 1]
              if (last && last.key === b.section) last.books.push(b)
              else groups.push({ key: b.section, books: [b] })
              return groups
            }, []).map(g => (
              <div className="bible-book-group" key={g.key}>
                <div className="bible-book-divider">
                  <p className="bible-book-divider-name">
                    {BOOK_SECTIONS[g.key] ? BOOK_SECTIONS[g.key][lang] || BOOK_SECTIONS[g.key].en : g.key}
                  </p>
                  <span className="section-heading-rule" aria-hidden="true" />
                  <p className="bible-book-divider-count">{t('bible.booksCount', { n: g.books.length })}</p>
                </div>
                {g.books.map(b => {
                  const bookRead = readChapters[b.slug] || []
                  const open = book?.slug === b.slug
                  return (
                    <div className={`bible-book-item ${open ? 'is-open' : ''} ${bookRead.length ? 'has-progress' : ''}`} data-book={b.slug} key={b.slug}>
                      <button
                        className="bible-book-btn"
                        aria-expanded={open}
                        onClick={() => setBook(prev => (prev?.slug === b.slug ? null : b))}
                      >
                        <span className="bible-book-row">
                          <span className="bible-book-name">{bookLabel(b, lang)}</span>
                          <span className="bible-book-end">
                            <span className="bible-book-chapters">
                              {bookRead.length > 0 ? `${bookRead.length}/${b.chapters}` : t('bible.chaptersShort', { n: b.chapters })}
                            </span>
                            <svg className="bible-book-chev" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                              <path d="M6 9l6 6 6-6" />
                            </svg>
                          </span>
                        </span>
                        {bookRead.length > 0 && (
                          <span className="bible-book-bar" aria-hidden="true">
                            <span className="bible-book-bar-fill" style={{ width: Math.round((bookRead.length / b.chapters) * 100) + '%' }} />
                          </span>
                        )}
                      </button>
                      {open && (
                        <div className="bible-chapter-grid bible-chapter-inline">
                          {Array.from({ length: b.chapters }, (_, i) => i + 1).map(num => (
                            <button
                              key={num}
                              className={`bible-chapter-btn ${bookRead.includes(num) ? 'read' : ''}`}
                              onClick={() => {
                                openChapter(b, num)
                              }}
                            >
                              {num}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            ))}
          </div>
        </div>
      </div>
    )
  }

  // ---------- Saved verses, reading history ----------
  // Both read state this page already keeps, so neither is a shortcut to
  // something that does not exist: saved verses are the same list Profile
  // shows, and the history is built out of the chapters marked read.
  if (shelf) {
    const L = (en, es) => (lang === 'es' ? es : en)
    const leave = () => {
      if (savedRoute) { navigate('/bible',{replace:true,state:{bibleHome:true}}); return }
      setSavedEntryError(false)
      setShelf(null); setBook(null); setTestament(null)
    }
    // Everything below is derived from readChapters, the same store the
    // chapter grid and the reader's completion toggle write to. Nothing is
    // hardcoded: the totals come from the book list itself.
    const allBooks = [...BIBLE_BOOKS.OT, ...BIBLE_BOOKS.NT]
    const doneIn = b => Math.min((readChapters[b.slug] || []).length, b.chapters)
    const tally = list => list.reduce((acc, b) => {
      const d = doneIn(b)
      acc.read += d
      acc.total += b.chapters
      if (d >= b.chapters) acc.done += 1
      return acc
    }, { read: 0, total: 0, done: 0 })
    const all = tally(allBooks)
    const ot = tally(BIBLE_BOOKS.OT)
    const nt = tally(BIBLE_BOOKS.NT)
    const pct = (r, t) => (t ? (r / t) * 100 : 0)
    // Three chapters out of 1334 is 0.2%, not 0. A real but tiny fraction
    // says so rather than rounding itself away.
    const fmtPct = v => (v === 0 ? '0%' : v < 0.1 ? '<0.1%' : v < 10 ? v.toFixed(1) + '%' : Math.round(v) + '%')
    const inProgress = allBooks
      .filter(b => doneIn(b) > 0 && doneIn(b) < b.chapters)
      .sort((a, b) => pct(doneIn(b), b.chapters) - pct(doneIn(a), a.chapters))
    const finished = allBooks.filter(b => doneIn(b) >= b.chapters)
    const C = 2 * Math.PI * 52
    const openBook = b => {
      setShelf(null)
      setTestament(BIBLE_BOOKS.OT.some(x => x.slug === b.slug) ? 'OT' : 'NT')
      setBook(b)
    }
    const progRow = (b, extra) => {
      const isOpen = progOpen === b.slug
      const done = readChapters[b.slug] || []
      return (
        <div className={`bible-prog-item ${isOpen ? 'is-open' : ''}`} key={b.slug}>
          <button
            className="bible-prog-row"
            aria-expanded={isOpen}
            onClick={() => setProgOpen(prev => (prev === b.slug ? null : b.slug))}
          >
            <span className="bible-prog-head">
              <span className="bible-prog-name">{bookLabel(b, lang)}</span>
              {extra || <span className="bible-prog-pct">{fmtPct(pct(doneIn(b), b.chapters))}</span>}
            </span>
            <span className="bible-prog-bar">
              <span className="bible-prog-bar-fill" style={{ width: Math.max(pct(doneIn(b), b.chapters), doneIn(b) ? 2 : 0) + '%' }} />
            </span>
            <span className="bible-prog-foot">
              <span className="bible-prog-note">
                {doneIn(b)} {L('of', 'de')} {b.chapters} {L('chapters completed', 'capítulos completados')}
              </span>
              <svg className="bible-prog-chev" viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M6 9l6 6 6-6" />
              </svg>
            </span>
          </button>
          {isOpen && (
            <div className="bible-prog-panel">
              <div className="bible-chapter-grid">
                {Array.from({ length: b.chapters }, (_, i) => i + 1).map(num => (
                  <button
                    key={num}
                    className={`bible-chapter-btn ${done.includes(num) ? 'read' : ''}`}
                    onClick={() => {
                      // Left deliberately without a testament: closing the
                      // reader then lands back here instead of on a book list.
                      const el = scrollRef.current
                      progScroll.current = el ? el.scrollTop : 0
                      setBook(b)
                      openChapter(b, num)
                    }}
                  >
                    {num}
                  </button>
                ))}
              </div>
              <p className="bible-prog-legend">
                <span><i className="bible-legend-dot is-done" />{L('Completed', 'Completado')}</span>
                <span><i className="bible-legend-dot" />{L('Unread', 'Sin leer')}</span>
              </p>
            </div>
          )}
        </div>
      )
    }
    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={leave} />
          <p className="readings-eyebrow">{t('bible.title')}</p>
          <h1 className="bible-testament-title">
            {shelf === 'saved' ? L('Saved verses', 'Versículos guardados') : L('Reading progress', 'Progreso de lectura')}
          </h1>
        </div>
        <div key={'shelf:' + shelf} ref={scrollRef} className="page-content">
          {shelf === 'saved' && savedEntryError && (
            <p className="bible-search-empty" role="alert">{L('This saved reference could not be opened.', 'No se pudo abrir esta referencia guardada.')}</p>
          )}
          {shelf === 'saved' ? (
            savedVerses.length === 0 ? (
              <p className="bible-search-empty">{L('Nothing saved yet. Tap a verse while reading to keep it.', 'Nada guardado todavía. Toca un versículo mientras lees para guardarlo.')}</p>
            ) : (
              <div className="bible-search-results">
                {savedVerses.map(v => (
                  <Link
                    key={v.id || savedBibleHash(v)}
                    to={'/bible'+savedBibleHash(v)}
                    className="bible-search-result bible-saved-link"
                  >
                    <span className="bible-saved-link-head">
                      <span className="bible-search-ref">{bookLabel(v.bookSlug, lang) || v.bookName} {v.chapter}:{savedVerseNumbers(v)}</span>
                      <svg className="bible-saved-chevron" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <path d="M9 6l6 6-6 6" />
                      </svg>
                    </span>
                    <span className="bible-search-text">{v.text}</span>
                  </Link>
                ))}
              </div>
            )
          ) : (
            <>
              <div className="bible-progress-card">
                <div className="bible-ring-wrap">
                  <svg className="bible-ring" viewBox="0 0 120 120" aria-hidden="true">
                    <circle className="bible-ring-track" cx="60" cy="60" r="52" />
                    <circle
                      className="bible-ring-fill"
                      cx="60"
                      cy="60"
                      r="52"
                      style={{ strokeDasharray: C, strokeDashoffset: C * (1 - Math.min(pct(all.read, all.total), 100) / 100) }}
                    />
                  </svg>
                  <span className="bible-ring-center">
                    <span className="bible-ring-pct">{fmtPct(pct(all.read, all.total))}</span>
                    <span className="bible-ring-label">{L('Bible completed', 'Biblia completada')}</span>
                  </span>
                </div>
                <div className="bible-progress-stats">
                  <span className="bible-progress-stat">
                    <span className="bible-progress-figure">{all.read}</span>
                    <span className="bible-progress-caption">{L('Chapters read', 'Capítulos leídos')}</span>
                  </span>
                  <span className="bible-progress-stat">
                    <span className="bible-progress-figure">{all.done} / {allBooks.length}</span>
                    <span className="bible-progress-caption">{L('Books completed', 'Libros completados')}</span>
                  </span>
                </div>
              </div>

              <h2 className="bible-rule-head"><span>{L('By testament', 'Por testamento')}</span><span className="bible-rule" aria-hidden="true" /></h2>
              <div className="bible-prog-list">
                {[[t('bible.old'), ot], [t('bible.new'), nt]].map(([name, s]) => (
                  <div className="bible-prog-row is-static" key={name}>
                    <span className="bible-prog-head">
                      <span className="bible-prog-name">{name}</span>
                      <span className="bible-prog-pct">{fmtPct(pct(s.read, s.total))}</span>
                    </span>
                    <span className="bible-prog-bar">
                      <span className="bible-prog-bar-fill" style={{ width: Math.max(pct(s.read, s.total), s.read ? 2 : 0) + '%' }} />
                    </span>
                    <span className="bible-prog-foot">
                      <span className="bible-prog-note">
                        {s.read} {L('of', 'de')} {s.total} {L('chapters read', 'capítulos leídos')}
                      </span>
                    </span>
                  </div>
                ))}
              </div>

              {inProgress.length > 0 && (
                <>
                  <h2 className="bible-rule-head"><span>{L('Books in progress', 'Libros en curso')}</span><span className="bible-rule" aria-hidden="true" /></h2>
                  <div className="bible-prog-list">{inProgress.map(b => progRow(b))}</div>
                </>
              )}

              {finished.length > 0 && (
                <>
                  <h2 className="bible-rule-head"><span>{L('Completed books', 'Libros terminados')}</span><span className="bible-rule" aria-hidden="true" /></h2>
                  <div className="bible-prog-list">
                    {finished.map(b => progRow(b, (
                      <svg className="bible-prog-done" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <polyline points="4 12.5 9.5 18 20 6" />
                      </svg>
                    )))}
                  </div>
                </>
              )}

              {all.read === 0 && (
                <p className="bible-search-empty">
                  {L('Nothing marked as read yet. Mark a chapter complete in the reader and it will show here.',
                     'Aún no has marcado ningún capítulo. Marca uno como leído y aparecerá aquí.')}
                </p>
              )}
            </>
          )}
        </div>
      </div>
    )
  }

  // ---------- Home ----------

  const L = (en, es) => (lang === 'es' ? es : en)
  const q = find.trim()
  // Reference matching only: "Genesis", "John 3", "John 3:16". A word or
  // phrase hands off to Seek, which already runs the full text search
  // against the database rather than against the book list.
  const refParts = /^\s*(\d?\s*[^\d:.]+?)\s*(?:(\d+)\s*(?:[:.]\s*(\d+))?)?\s*$/.exec(q)
  const namePart = (refParts ? refParts[1] : q).trim().toLowerCase()
  const chapPart = refParts && refParts[2] ? parseInt(refParts[2], 10) : null
  const versePart = refParts && refParts[3] ? parseInt(refParts[3], 10) : null
  const matches = q
    ? [...BIBLE_BOOKS.OT, ...BIBLE_BOOKS.NT].filter(b => {
        const n = (bookLabel(b, lang) || b.name).toLowerCase()
        return n.startsWith(namePart) || n.includes(namePart) || b.slug.startsWith(namePart.replace(/\s+/g, '-'))
      }).slice(0, 8)
    : []

  function openRef(b, chapter, verse) {
    setTestament(BIBLE_BOOKS.OT.some(x => x.slug === b.slug) ? 'OT' : 'NT')
    setBook(b)
    if (!chapter) return
    const ch = Math.min(Math.max(1, chapter), b.chapters)
    fromHome.current = true
    openChapter(b, ch)
    if (verse) {
      setLandedVerse(verse)
      setLandedEnd(verse)
      landedAt.current = b.slug + ':' + ch
    }
  }

  const lastBook = lastRead ? getBookBySlug(lastRead.bookSlug) : null
  const lastDone = lastBook ? (readChapters[lastBook.slug] || []).length : 0
  const lastSection = lastBook && BOOK_SECTIONS[lastBook.section]
    ? (BOOK_SECTIONS[lastBook.section][lang] || BOOK_SECTIONS[lastBook.section].en)
    : ''

  return (
    <div className="page">
      <div className="page-header bible-home-header">
        <p className="readings-eyebrow">{t('bible.edition')}</p>
        <h1 className="bible-testament-title">{t('bible.title')}</h1>
        {dailyVerse && (
          <div className="home-header-verse bible-header-verse">
            <p className="verse-text">“{dailyVerse.text}”</p>
            <p className="verse-ref">{dailyVerse.ref}</p>
          </div>
        )}
      </div>
      <div key="bible-home" ref={scrollRef} className="page-content">
        <div className="bible-find">
          <svg className="bible-find-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <line x1="16.2" y1="16.2" x2="21" y2="21" />
          </svg>
          <input
            className="bible-search-input"
            type="search"
            value={find}
            onChange={e => setFind(e.target.value)}
            placeholder={L('Find a book, chapter or verse', 'Busca un libro, capítulo o versículo')}
            aria-label={L('Find a book, chapter or verse', 'Busca un libro, capítulo o versículo')}
            autoComplete="off"
            autoCorrect="off"
            spellCheck={false}
          />
          {find && (
            <button type="button" className="bible-search-clear" onClick={() => setFind('')} aria-label={L('Clear', 'Borrar')}>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                <path d="M18 6L6 18" />
                <path d="M6 6l12 12" />
              </svg>
            </button>
          )}
        </div>

        {q ? (
          <div className="bible-search-results">
            {matches.map(b => (
              <button key={b.slug} className="bible-book-btn" onClick={() => openRef(b, chapPart, versePart)}>
                <span className="bible-book-name">
                  {bookLabel(b, lang)}{chapPart ? ' ' + Math.min(chapPart, b.chapters) : ''}{chapPart && versePart ? ':' + versePart : ''}
                </span>
                <span className="bible-book-chapters">{t('bible.chaptersShort', { n: b.chapters })}</span>
              </button>
            ))}
            <button className="bible-find-all" onClick={() => navigate('/struggle?q=' + encodeURIComponent(q))}>
              {L('Search all of Scripture for', 'Buscar en toda la Escritura')} “{q}”
            </button>
          </div>
        ) : (
          <>
            {lastRead && lastBook && (
              <button
                className="bible-continue-card"
                onClick={() => {
                  setTestament(BIBLE_BOOKS.OT.some(x => x.slug === lastBook.slug) ? 'OT' : 'NT')
                  setBook(lastBook)
                  fromHome.current = true
                  openChapter(lastBook, lastRead.chapter)
                }}
              >
                <div className="bible-continue-text">
                  <p className="bible-continue-label">{t('bible.continueReading')}</p>
                  <p className="bible-continue-value">{bookLabel(lastBook, lang)} {lastRead.chapter}</p>
                  <span className="bible-continue-bar" aria-hidden="true">
                    <span className="bible-continue-bar-fill" style={{ width: Math.round((lastDone / lastBook.chapters) * 100) + '%' }} />
                  </span>
                  <p className="bible-continue-meta">
                    {lastSection && <span>{lastSection}</span>}
                    <span>{L('Chapter', 'Capítulo')} {lastRead.chapter} {L('of', 'de')} {lastBook.chapters}</span>
                  </p>
                </div>
                <svg className="bible-continue-chevron" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M4 12h15" />
                  <path d="M13 6l6 6-6 6" />
                </svg>
              </button>
            )}

            <h2 className="bible-rule-head">
              <span>{L('Sacred Scripture', 'Sagrada Escritura')}</span>
              <span className="bible-rule" aria-hidden="true" />
            </h2>

            <div className="bible-testament-grid">
              <button className="bible-testament-tile" onClick={() => setTestament('OT')}>
                <svg className="bible-tile-icon" viewBox="0 0 466 466" width="46" height="46" fill="currentColor" aria-hidden="true">
                  <path d="M301.475,106h62c4.418,0,8-3.582,8-8s-3.582-8-8-8h-62c-4.418,0-8,3.582-8,8S297.057,106,301.475,106z"/>
                  <path d="M301.475,176h62c4.418,0,8-3.582,8-8s-3.582-8-8-8h-62c-4.418,0-8,3.582-8,8S297.057,176,301.475,176z"/>
                  <path d="M301.475,246h62c4.418,0,8-3.582,8-8s-3.582-8-8-8h-62c-4.418,0-8,3.582-8,8S297.057,246,301.475,246z"/>
                  <path d="M301.475,316h62c4.418,0,8-3.582,8-8s-3.582-8-8-8h-62c-4.418,0-8,3.582-8,8S297.057,316,301.475,316z"/>
                  <path d="M301.475,386h62c4.418,0,8-3.582,8-8s-3.582-8-8-8h-62c-4.418,0-8,3.582-8,8S297.057,386,301.475,386z"/>
                  <path d="M332.475,0c-31.743,0-62.505,11.331-86.621,31.906c-3.361,2.867-3.761,7.917-0.894,11.278c2.868,3.36,7.917,3.761,11.278,0.894C277.461,25.972,304.536,16,332.475,16C397.278,16,450,68.722,450,133.524V450H285.05c-4.418,0-8,3.582-8,8s3.582,8,8,8H458c4.418,0,8-3.582,8-8V133.524C466,59.898,406.101,0,332.475,0z"/>
                  <path d="M164.525,90h-62c-4.418,0-8,3.582-8,8s3.582,8,8,8h62c4.418,0,8-3.582,8-8S168.943,90,164.525,90z"/>
                  <path d="M164.525,160h-62c-4.418,0-8,3.582-8,8s3.582,8,8,8h62c4.418,0,8-3.582,8-8S168.943,160,164.525,160z"/>
                  <path d="M164.525,230h-62c-4.418,0-8,3.582-8,8s3.582,8,8,8h62c4.418,0,8-3.582,8-8S168.943,230,164.525,230z"/>
                  <path d="M164.525,300h-62c-4.418,0-8,3.582-8,8s3.582,8,8,8h62c4.418,0,8-3.582,8-8S168.943,300,164.525,300z"/>
                  <path d="M164.525,370h-62c-4.418,0-8,3.582-8,8s3.582,8,8,8h62c4.418,0,8-3.582,8-8S168.943,370,164.525,370z"/>
                  <path d="M133.525,0C59.899,0,0,59.898,0,133.524V458c0,4.418,3.582,8,8,8h251.05c4.418,0,8-3.582,8-8V133.524C267.05,59.898,207.151,0,133.525,0z M251.05,450H16V133.524C16,68.722,68.722,16,133.525,16S251.05,68.722,251.05,133.524V450z"/>
                </svg>
                <p className="bible-tile-title">{t('bible.old')}</p>
                <span className="bible-tile-meta">
                  <span className="bible-tile-sub">{t('bible.booksCount', { n: 46 })}</span>
                  <svg className="bible-tile-chev" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M9 18l6-6-6-6" />
                  </svg>
                </span>
              </button>
              <button className="bible-testament-tile" onClick={() => setTestament('NT')}>
                <svg className="bible-tile-icon" viewBox="0 0 24 24" width="46" height="46" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
                  <line x1="12" y1="2" x2="12" y2="22" />
                  <line x1="6" y1="8" x2="18" y2="8" />
                </svg>
                <p className="bible-tile-title">{t('bible.new')}</p>
                <span className="bible-tile-meta">
                  <span className="bible-tile-sub">{t('bible.booksCount', { n: 27 })}</span>
                  <svg className="bible-tile-chev" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M9 18l6-6-6-6" />
                  </svg>
                </span>
              </button>
            </div>

            <div className="bible-shelf-grid">
              <button className="bible-shelf-btn" onClick={() => navigate('/bible'+SAVED_SHELF_HASH)}>
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M6 3h12a1 1 0 011 1v17l-7-4-7 4V4a1 1 0 011-1z" />
                </svg>
                <span>{L('Saved verses', 'Versículos guardados')}</span>
              </button>
              <button className="bible-shelf-btn" onClick={() => setShelf('progress')}>
                <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <line x1="5" y1="20" x2="5" y2="14" />
                  <line x1="12" y1="20" x2="12" y2="9" />
                  <line x1="19" y1="20" x2="19" y2="4" />
                </svg>
                <span>{L('Reading progress', 'Progreso de lectura')}</span>
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )

}

export default Bible

import { useState, useEffect, useRef, useCallback, useLayoutEffect } from 'react'
import { useLang } from '../i18n/LanguageContext'
import { motion, AnimatePresence } from 'framer-motion'
import { useNavigate, useSearchParams } from 'react-router-dom'
import BackButton from '../components/BackButton'
import { authFetch } from '../api'
import BIBLE_BOOKS, { getBookBySlug } from '../data/bible'
import { bookName, localizeRef } from '../data/bibleIndex'
import { seekLabel } from '../data/seekLabels'
import { getSavedVerses, savedVerseAddresses, sameSavedSelection, toggleSavedSelection } from '../utils/savedVerses'
import { isScriptureNotice } from '../utils/verseAddresses'
import { shareText } from '../utils/shareText'

// Each category carries its own identity: a line of purpose, a tint
// class and a line icon. The description says what the category is FOR,
// so the six can be told apart without opening any of them; the icons
// carry the same gold as every other accent in the app, since six
// different hues could not stay legible across seven themes.
const GROUPS = [
  {
    name: 'Growth',
    subtitle: { en: 'Growing closer to God', es: 'Acercarte más a Dios' },
    tint: 'cat-growth',
    topics: ['Discernment', 'Wisdom', 'Peace', 'Hope', 'Knowledge'],
  },
  {
    name: 'Virtues',
    subtitle: { en: 'Developing Christian virtues', es: 'Cultivar las virtudes cristianas' },
    tint: 'cat-virtues',
    topics: [
      'Humility', 'Charity', 'Patience', 'Courage', 'Gratitude',
      'Forgiveness', 'Faith', 'Fortitude', 'Prudence', 'Justice',
      'Temperance', 'Chastity', 'Generosity', 'Diligence',
      'Resilience', 'Discipline',
    ],
  },
  {
    name: 'Emotions',
    subtitle: { en: 'Understanding your feelings', es: 'Entender lo que sientes' },
    tint: 'cat-emotions',
    topics: ['Anxiety', 'Fear', 'Sadness', 'Loneliness', 'Grief', 'Anger', 'Shame'],
  },
  {
    name: 'Faith Struggles',
    subtitle: { en: 'Strengthening your faith', es: 'Fortalecer tu fe' },
    tint: 'cat-faith',
    topics: ['Doubt', 'Despair', 'Feeling distant from God', 'Temptation', 'Lukewarmness'],
  },
  {
    name: 'Sins & Vices',
    subtitle: { en: 'Overcoming sin and temptation', es: 'Vencer el pecado y la tentación' },
    tint: 'cat-vices',
    topics: ['Lust', 'Pride', 'Envy', 'Gluttony', 'Sloth', 'Greed', 'Wrath'],
  },
  {
    name: 'Life Situations',
    subtitle: { en: "Navigating life's challenges", es: 'Afrontar los retos de la vida' },
    tint: 'cat-life',
    topics: [
      'Family conflict', 'Work stress', 'Relationship trouble',
      'Financial worry', 'Illness', 'Loss', 'Death of a loved one',
    ],
  },
]

function GrowthIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor"
         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 21v-9" />
      <path d="M12 12c0-3.3 2.7-6 6-6 0 3.3-2.7 6-6 6z" />
      <path d="M12 14c0-2.8-2.2-5-5-5 0 2.8 2.2 5 5 5z" />
    </svg>
  )
}

function VirtuesIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor"
         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3l7 3v5.5c0 4.3-2.9 8.2-7 9.5-4.1-1.3-7-5.2-7-9.5V6l7-3z" />
      <path d="M9.5 12l1.8 1.8L15 10" />
    </svg>
  )
}

function EmotionsIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor"
         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 20.5C7 17 3.5 13.8 3.5 10.2 3.5 7.5 5.6 5.5 8.2 5.5c1.6 0 3 .8 3.8 2 .8-1.2 2.2-2 3.8-2 2.6 0 4.7 2 4.7 4.7 0 3.6-3.5 6.8-8.5 10.3z" />
    </svg>
  )
}

function FaithIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor"
         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v18" />
      <path d="M7 8h10" />
    </svg>
  )
}

function VicesIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      width="26"
      height="26"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path d="M12 2.5C9.3 6.2 6 9.7 6 14.5a6 6 0 0 0 12 0c0-2.7-1.4-5.2-4-7.6.2 2-.5 3.4-1.5 4.5C13.3 8.8 12.4 5.8 12 2.5Z" />
      <path d="M12 12c-1.2 1.3-2.2 2.6-2.2 4.1a2.2 2.2 0 0 0 4.4 0c0-1.4-.9-2.8-2.2-4.1Z" />
    </svg>
  );
}

function LifeIcon() {
  return (
    <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor"
         strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3.5 11.5L12 4l8.5 7.5" />
      <path d="M6 10.5V20h12v-9.5" />
      <path d="M10 20v-5h4v5" />
    </svg>
  )
}

const GROUP_ICONS = {
  'Growth': GrowthIcon,
  'Virtues': VirtuesIcon,
  'Emotions': EmotionsIcon,
  'Faith Struggles': FaithIcon,
  'Sins & Vices': VicesIcon,
  'Life Situations': LifeIcon,
}

function getTestamentForSlug(slug) {
  return BIBLE_BOOKS.OT.some(b => b.slug === slug) ? 'OT' : 'NT'
}

function ShuffleIcon() {
  return (
    <svg viewBox="0 0 16 16" width="18" height="18" fill="currentColor"
         xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <path d="M13 12h-2c-1 0-1.7-1.2-2.4-2.7-0.3 0.7-0.6 1.5-1 2.3 0.8 1.4 1.8 2.4 3.4 2.4h2v2l3-3-3-3v2z" />
      <path d="M5.4 6.6c0.3-0.7 0.6-1.5 1-2.2-0.8-1.4-1.9-2.4-3.4-2.4h-3v2h3c1 0 1.7 1.2 2.4 2.6z" />
      <path d="M16 3l-3-3v2h-2c-2.7 0-3.9 3-5 5.7-0.8 2.1-1.7 4.3-3 4.3h-3v2h3c2.6 0 3.8-2.8 4.9-5.6 0.9-2.2 1.8-4.4 3.1-4.4h2v2l3-3z" />
    </svg>
  )
}

function BookmarkIcon({ filled }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill={filled ? 'currentColor' : 'none'}
         stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"
         aria-hidden="true">
      <path d="M6 3.5h12a1 1 0 011 1V21l-7-4-7 4V4.5a1 1 0 011-1z" />
    </svg>
  )
}

function ShareIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
         strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M12 15V3" />
      <path d="M8 7l4-4 4 4" />
      <path d="M5 13v6a2 2 0 002 2h10a2 2 0 002-2v-6" />
    </svg>
  )
}

function ChevronRight({ size = 14 }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor"
         strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9 18l6-6-6-6" />
    </svg>
  )
}

function BookIcon() {
  return (
    <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor"
         strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M3 5a2 2 0 012-2h5v18H5a2 2 0 01-2-2z" />
      <path d="M21 5a2 2 0 00-2-2h-5v18h5a2 2 0 002-2z" />
    </svg>
  )
}

// ts_headline returns the verse with matches wrapped in [[HL]]...[[/HL]].
// Splitting on the markers and building real elements keeps this clear of
// dangerouslySetInnerHTML; the delimiters are deliberately not HTML, so
// there is nothing to inject even if the text contained markup.
function Highlighted({ value }) {
  if (!value) return null
  const parts = String(value).split(/\[\[HL\]\]|\[\[\/HL\]\]/)
  return <>{parts.map((p, i) => (i % 2 ? <mark key={i}>{p}</mark> : p))}</>
}

// Seek is a tab, so leaving for Home or Readings unmounts it and every
// bit of state goes with it. The Bible keeps its place in localStorage;
// this does the same, so coming back lands on the passage you were
// reading. Tapping the Seek tab while already here still clears it.
const SEEK_STATE = 'seek_state'

function readSeekState() {
  try {
    const raw = localStorage.getItem(SEEK_STATE)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function Struggle() {
  const scrollRef = useRef(null)
  const returnScroll = useRef(null)
  const { t, lang } = useLang()
  const navigate = useNavigate()
  // Two levels: the directory, where a category opens in place to show its
  // topics, and the passage view. The topic list used to be a page of its
  // own; it only ever listed names, so it is gone.
  const saved = useRef(readSeekState()).current
  const [group, setGroup] = useState(() => (saved?.group ? GROUPS.find(g => g.name === saved.group) || null : null))
  const [result, setResult] = useState(saved?.result || null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(saved?.selected || '')
  const [verseIndex, setVerseIndex] = useState(saved?.verseIndex || 0)
  // True until the saved scroll has been put back, so the effect that
  // snaps a freshly opened passage to the top does not undo the restore.
  const restoring = useRef(!!saved)
  const lastScroll = useRef(saved?.scroll || 0)
  // Where the directory was scrolled to when a topic was opened.
  const directoryScroll = useRef(0)
  // Saving and sharing go through the same store and the same clipboard
  // fallbacks as the Bible reader, so a verse kept here is the same entry
  // the reader and the Saved Verses shelf already know about.
  const [savedVerses, setSavedVerses] = useState(getSavedVerses)
  const [toast, setToast] = useState('')

  // Bible keyword search. Lives inline on this screen: once the query is
  // long enough the category cards are swapped for results, so there is no
  // second page and no second header to measure.
  // The query lives in the URL rather than in component state, so leaving
  // for the Bible reader and coming back restores the search instead of
  // dropping it. replace: true keeps every keystroke from becoming its own
  // history entry.
  const [searchParams, setSearchParams] = useSearchParams()
  const query = searchParams.get('q') || ''
  const setQuery = v => setSearchParams(v ? { q: v } : {}, { replace: true })
  const [results, setResults] = useState(null)
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')
  // Monotonic request id. Responses that come back after a newer keystroke
  // has already fired are discarded, so slow replies can never overwrite
  // fresher ones. Cheaper than AbortController and makes no assumptions
  // about what options authFetch forwards to fetch.
  const searchSeq = useRef(0)
  const searchInputRef = useRef(null)
  const [loadingMore, setLoadingMore] = useState(false)

  // The scrolling element is .page-content, and it is a different node in
  // the directory and the passage view, so the listener is rebound when
  // the view changes.
  useEffect(() => {
    const el = scrollRef.current
    if (!el) return
    const onScroll = () => { lastScroll.current = el.scrollTop }
    el.addEventListener('scroll', onScroll, { passive: true })
    return () => el.removeEventListener('scroll', onScroll)
  }, [result, loading])

  // Put back where you were. Retried once because the list below the fold
  // may not have laid out on the first frame.
  useLayoutEffect(() => {
    if (!saved) return
    if (!query && saved.q) setQuery(saved.q)
    const scroller = scrollRef.current
    const top = saved.scroll || 0
    const put = () => {
      if (restoring.current && scroller?.isConnected && scrollRef.current === scroller) scroller.scrollTop = top
    }
    put()
    const frame = requestAnimationFrame(put)
    const t = setTimeout(put, 140)
    const done = setTimeout(() => { restoring.current = false }, 220)
    return () => { cancelAnimationFrame(frame); clearTimeout(t); clearTimeout(done) }
  }, [])

  useEffect(() => {
    try {
      if (!result && !group && !query) {
        localStorage.removeItem(SEEK_STATE)
        return
      }
      localStorage.setItem(SEEK_STATE, JSON.stringify({
        group: group?.name || null,
        selected,
        result,
        verseIndex,
        q: query,
        scroll: lastScroll.current,
      }))
    } catch {}
  }, [group, selected, result, verseIndex, query])

  // The scroll position moves after the last state change, so it is
  // written again on the way out.
  useEffect(() => () => {
    try {
      const raw = localStorage.getItem(SEEK_STATE)
      if (!raw) return
      localStorage.setItem(SEEK_STATE, JSON.stringify({ ...JSON.parse(raw), scroll: lastScroll.current }))
    } catch {}
  }, [])

  // Fades on the verse card, one per edge, shown only while there is text
  // past it. Driven by scroll position rather than by whether the text
  // overflows at all, so the bottom fade clears once you reach the end
  // instead of permanently dimming the last line of every long verse, and
  // the top one appears only once you have scrolled away from the start.
  const [verseFade, setVerseFade] = useState({ up: false, down: false })

  const measureVerseScroll = useCallback(el => {
    if (!el) return
    const next = {
      up: el.scrollTop > 4,
      down: el.scrollHeight - el.scrollTop - el.clientHeight > 4,
    }
    // Scroll fires continuously; only a real change is worth a render.
    setVerseFade(prev => (prev.up === next.up && prev.down === next.down ? prev : next))
  }, [])

  // A callback ref rather than useRef: AnimatePresence keys the passage by
  // verseIndex, so the node is destroyed and recreated on every shuffle.
  // This fires exactly when a new one exists, and rAF lets it lay out first
  // so scrollHeight is real rather than zero. The new node starts at the
  // top, which is where a new passage should begin.
  const verseTextRef = useCallback(el => {
    if (!el) return
    el.scrollTop = 0
    requestAnimationFrame(() => measureVerseScroll(el))
  }, [measureVerseScroll])

  // Only the passage view opens at the top. `group` used to mean a page
  // change and reset the scroll with it; now it means a category opening in
  // place, so resetting on it threw you to the top of the directory when you
  // expanded anything below the fold. Returning to the directory is left
  // alone here too, because handleBackFromResult restores the saved
  // position and an effect firing first would undo it.
  const screenKey = loading ? 'loading' : result ? 'result:' + selected : 'directory'
  useLayoutEffect(() => {
    if (restoring.current) return
    const el = scrollRef.current
    if (!el) return
    el.scrollTop = screenKey === 'directory' && returnScroll.current !== null ? returnScroll.current : 0
    returnScroll.current = null
  }, [screenKey])

  async function handleSelect(category) {
    const el = scrollRef.current
    directoryScroll.current = el ? el.scrollTop : 0
    setSelected(category)
    setLoading(true)
    setError('')
    setResult(null)
    setVerseIndex(0)

    try {
      const response = await authFetch('/struggle/search', {
        method: 'POST',
        json: { category, lang }
      })
      if (!response.ok) throw new Error('Could not load scripture')
      setResult(await response.json())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    const q = query.trim()
    if (q.length < 2) {
      setResults(null)
      setSearchError('')
      setSearching(false)
      return
    }
    const id = ++searchSeq.current
    const timer = setTimeout(async () => {
      setSearching(true)
      try {
        const res = await authFetch(`/bible/search?q=${encodeURIComponent(q)}&limit=50&lang=${lang}`)
        if (id !== searchSeq.current) return
        if (!res.ok) throw new Error('Search failed')
        const data = await res.json()
        if (id !== searchSeq.current) return
        setResults(data)
        setSearchError('')
      } catch {
        if (id !== searchSeq.current) return
        setResults(null)
        setSearchError('Could not search right now.')
      } finally {
        if (id === searchSeq.current) setSearching(false)
      }
    }, 300)
    return () => clearTimeout(timer)
  }, [query])

  // Appends the next page. Captures the current request id without bumping
  // it, so if the query changes mid-flight the response is dropped instead
  // of being appended to a list it no longer belongs to.
  async function loadMore() {
    if (!results || loadingMore) return
    const id = searchSeq.current
    setLoadingMore(true)
    try {
      const res = await authFetch(
        `/bible/search?q=${encodeURIComponent(query.trim())}&limit=50&lang=${lang}&offset=${results.results.length}`
      )
      if (id !== searchSeq.current) return
      if (!res.ok) throw new Error('Search failed')
      const data = await res.json()
      if (id !== searchSeq.current) return
      setResults(prev =>
        prev ? { ...data, results: [...prev.results, ...data.results] } : data
      )
    } catch {
      if (id === searchSeq.current) setSearchError('Could not load more results.')
    } finally {
      if (id === searchSeq.current) setLoadingMore(false)
    }
  }

  function handleNewVerse() {
    if (!result?.passages?.length) return
    // Steps through the pool the server already shuffled, so the next tap
    // is never the passage you are looking at.
    setVerseIndex(i => (i + 1) % result.passages.length)
  }

  function flash(message) {
    setToast(message)
    setTimeout(() => setToast(''), 1800)
  }

  // The reference carries the location now, because it is translated and
  // a Spanish citation cannot be parsed back into a book.
  function passageLocation(p) {
    if (!p?.book_slug || !getBookBySlug(p.book_slug)) return null
    return {
      slug: p.book_slug,
      chapter: p.chapter,
      verse: p.verse_start,
      verseEnd: p.verse_end || p.verse_start,
      testament: getTestamentForSlug(p.book_slug),
    }
  }

  function passageIsSaved(p) {
    const loc = passageLocation(p)
    return !!loc && savedVerses.some(v => sameSavedSelection(v, loc.slug, loc.chapter,
      savedVerseAddresses({verse:loc.verse,verseEnd:loc.verseEnd})))
  }

  // Opens the passage in the reader. returnTo brings you back here, and
  // the topic, the passage on screen and the scroll position are all in
  // SEEK_STATE already, so nothing is refetched and nothing moves.
  function openPassage(p) {
    const loc = passageLocation(p)
    if (!loc) return
    navigate('/bible', {
      state: { preview: { ...loc, land: true }, returnTo: '/struggle' },
    })
  }

  function togglePassageSaved(p) {
    const loc = passageLocation(p)
    if (!loc) return
    const book = getBookBySlug(loc.slug)
    const wasSaved = passageIsSaved(p)
    setSavedVerses(toggleSavedSelection(savedVerses, {
      bookSlug: loc.slug,
      bookName: book ? book.name : loc.slug,
      chapter: loc.chapter,
      verse: loc.verse,
      // A curated passage is usually several verses. The shelf cites the
      // range rather than only its first verse.
      verseEnd: loc.verseEnd,
      text: p.text,
    }))
    flash(wasSaved ? t('seek.removed') : t('seek.saved'))
  }

  // Where this passage sits in the edition we are actually quoting, but
  // only when that is not where the citation says. The citations are
  // written in ordinary modern numbering and the text is the Douay, whose
  // psalms run a number behind and whose Matthew 5 runs a verse behind. So
  // "Psalm 23:1-3" is the citation people know while the words underneath
  // are printed at Psalm 22:1-3. Identical in most books, so this is empty
  // for most references.
  //
  // For sharePassage only. The card shows the citation by itself: the two
  // side by side read as clutter, and on a psalm they look like a mistake.
  // A shared quotation leaves the app, though, so it still says which
  // edition it came from and where the passage is printed there --
  // naming the edition beside the modern citation alone would claim the
  // numbering is the edition's when it is not. The alternative numbering a
  // reader can navigate by is in the Bible reader's margin, which is
  // untouched.
  function douayRef(p) {
    if (!p?.book_slug || !p.chapter) return ''
    const cited = /(\d+)\s*:\s*(\d+)/.exec(p.reference || '')
    if (cited && Number(cited[1]) === p.chapter && Number(cited[2]) === p.verse_start) return ''
    const name = bookName(p.book_slug, lang)
    if (!name) return ''
    const verses = p.verse_end && p.verse_end !== p.verse_start
      ? `${p.verse_start}-${p.verse_end}`
      : `${p.verse_start}`
    return `${name} ${p.chapter}:${verses}`
  }

  async function sharePassage(p) {
    // Text, citation, and which Bible it came from, because the two
    // languages are two different translations.
    const here = douayRef(p)
    const edition = here ? `${t('bible.edition')}, ${here}` : t('bible.edition')
    const body = `\u201C${p.text}\u201D\n\u2014 ${localizeRef(p.reference, lang)} (${edition})`
    if (await shareText(body) === 'copied') flash(t('seek.copied'))
  }

  // Back from a result returns to that category's topic list, not all the
  // way out — the group is still set, so the topic view renders.
  // Fired by NavBar when the Seek tab is tapped while already on /struggle:
  // back to the directory from a passage or a search.
  useEffect(() => {
    function reset() {
      try { localStorage.removeItem(SEEK_STATE) } catch {}
      restoring.current = false
      returnScroll.current = null
      if (scrollRef.current) scrollRef.current.scrollTop = 0
      lastScroll.current = 0
      setResult(null)
      setSelected('')
      setError('')
      setVerseIndex(0)
      setGroup(null)
      setQuery('')
    }
    window.addEventListener('seek:reset', reset)
    return () => window.removeEventListener('seek:reset', reset)
  }, [])

  function toggleGroup(g) {
    setGroup(prev => (prev?.name === g.name ? null : g))
    setError('')
  }

  function handleBackFromResult() {
    setResult(null)
    setSelected('')
    setError('')
    setVerseIndex(0)
    // Explicit return to the directory, not a fresh screen inheriting
    // the passage's scroll. The layout effect consumes this once.
    restoring.current = false
    returnScroll.current = directoryScroll.current
  }

  // Same reasoning as openVerse: jumping to a figure's story is a lookup,
  // not reading, so it goes through router state and leaves the saved
  // position alone. No returnTo here, because the view this returns to is
  // built from local state (the chosen topic and its loaded passage) rather
  // than from the URL, so there is nothing yet to navigate back to. Back
  // behaves as it does today, going up to the chapter picker.
  function handleFigureLink(figure) {
    if (!getBookBySlug(figure.book_slug)) return
    navigate('/bible', {
      state: {
        preview: {
          slug: figure.book_slug,
          chapter: figure.chapter,
          testament: getTestamentForSlug(figure.book_slug),
        },
      },
    })
  }

  // Display name comes from bible.js so book names have one source of
  // truth. The API deliberately returns only the slug, because book_title
  // in the database is the full upstream header and unusable in a row.
  function refFor(r) {
    const book = getBookBySlug(r.book_slug)
    return `${book ? bookName(book, lang) : r.book_slug} ${r.chapter_num}:${r.verse_num}`
  }

  // Hands the chapter to the reader through router state instead of
  // localStorage. Looking a verse up from search is not the same as reading
  // it, so it must not overwrite the saved position or the Continue Reading
  // card. returnTo carries the query, so the reader's back button lands on
  // these results rather than on its own chapter picker.
  function openVerse(r) {
    if (!getBookBySlug(r.book_slug)) return
    navigate('/bible', {
      state: {
        preview: {
          slug: r.book_slug,
          chapter: r.chapter_num,
          verse: r.verse_num,
          testament: getTestamentForSlug(r.book_slug),
        },
        returnTo: `/struggle?q=${encodeURIComponent(query.trim())}`,
      },
    })
  }

  // ---------- Loading ----------
  if (loading) {
    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={handleBackFromResult} />
          <p className="readings-eyebrow">{t('seek.title')}</p>
          <h1 className="struggle-category-title">{seekLabel(selected, lang)}</h1>
        </div>
        <div key={screenKey} ref={scrollRef} className="page-content">
          <p className="readings-loading">{t('seek.finding')}</p>
        </div>
      </div>
    )
  }

  // ---------- Result ----------
  if (result) {
    const passages = result.passages || []
    const current = passages[verseIndex]
    const hasMore = passages.length > 1

    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={handleBackFromResult} />
          <p className="readings-eyebrow">{t('seek.scriptureFor')}</p>
          <h1 className="struggle-category-title">{seekLabel(selected, lang)}</h1>
        </div>

        <div key={screenKey} ref={scrollRef} className="page-content">
          <div className="struggle-result-body">
            {result.crisis_note && (
              <div className="struggle-crisis">
                <p className="struggle-crisis-text">{t('seek.crisisNote')}</p>
              </div>
            )}

            <div className="struggle-section">
              <p className="struggle-section-label">
                <span>{t('seek.scripture')}</span>
                <span className="struggle-section-rule" aria-hidden="true" />
              </p>
              {/* The card is static. Only the words cross-fade, because fading
                  the box itself just blinked an empty frame of the same size. */}
              <div className="struggle-passage">
                <AnimatePresence mode="wait">
                  {current && (
                    <motion.div
                      key={verseIndex}
                      className="struggle-passage-inner"
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.22, ease: 'easeInOut' }}
                    >
                      {/* The scroller is its own box so the reference and
                          the actions below stay put while the passage moves
                          inside it, and so the card keeps one height whatever
                          the passage runs to. */}
                      <div
                        ref={verseTextRef}
                        className={`struggle-scroll${verseFade.up ? ' fade-up' : ''}${verseFade.down ? ' fade-down' : ''}`}
                        onScroll={e => measureVerseScroll(e.currentTarget)}
                      >
                        {isScriptureNotice(current.text) ? (
                          // Not Scripture: this edition does not contain
                          // the passage, or it could not be loaded. Not
                          // wrapped in quotation marks, because nothing is
                          // being quoted.
                          <p className="struggle-notice">{current.text}</p>
                        ) : (
                          <p className="struggle-text">“{current.text}”</p>
                        )}
                      </div>
                      {passageLocation(current) ? (
                        <button
                          className="struggle-ref struggle-ref-btn"
                          onClick={() => openPassage(current)}
                          aria-label={t('seek.openPassage', { ref: localizeRef(current.reference, lang) })}
                        >
                          <span>
                            {localizeRef(current.reference, lang)}
                            <ChevronRight size={13} />
                          </span>
                        </button>
                      ) : (
                        <p className="struggle-ref"><span>{localizeRef(current.reference, lang)}</span></p>
                      )}
                    </motion.div>
                  )}
                </AnimatePresence>

                {current && (
                  <div className="struggle-actions">
                    <button
                      className="struggle-action struggle-action-text"
                      onClick={handleNewVerse}
                      disabled={!hasMore}
                    >
                      <ShuffleIcon />
                      <span>{t('seek.anotherVerseShort')}</span>
                    </button>
                    <span className="struggle-actions-spacer" />
                    <button
                      className={`struggle-action ${passageIsSaved(current) ? 'is-on' : ''}`}
                      onClick={() => togglePassageSaved(current)}
                      disabled={!passageLocation(current)}
                      aria-pressed={passageIsSaved(current)}
                      aria-label={t(passageIsSaved(current) ? 'seek.removeSave' : 'seek.save')}
                      title={t(passageIsSaved(current) ? 'seek.removeSave' : 'seek.save')}
                    >
                      <BookmarkIcon filled={passageIsSaved(current)} />
                    </button>
                    <button
                      className="struggle-action"
                      onClick={() => sharePassage(current)}
                      aria-label={t('seek.share')}
                      title={t('seek.share')}
                    >
                      <ShareIcon />
                    </button>
                  </div>
                )}
              </div>
            </div>

            {result.prayer && (
              <div className="struggle-section">
                <p className="struggle-section-label">
                  <span>{t('seek.prayer')}</span>
                  <span className="struggle-section-rule" aria-hidden="true" />
                </p>
                <div className="struggle-prayer">
                  <div className="struggle-prayer-head">
                    <p className="struggle-prayer-name">{result.prayer.name}</p>
                    {result.prayer.attribution && (
                      <p className="struggle-prayer-attr">{result.prayer.attribution}</p>
                    )}
                  </div>
                  <p className="struggle-prayer-text">{result.prayer.text}</p>
                </div>
              </div>
            )}

            {result.saint && (
              <div className="struggle-section">
                <p className="struggle-section-label">
                  <span>{t('seek.saint')}</span>
                  <span className="struggle-section-rule" aria-hidden="true" />
                </p>
                <div className="struggle-saint">
                  <p className="struggle-saint-name">{result.saint.name}</p>
                  <p className="struggle-saint-desc">{result.saint.description}</p>
                </div>
              </div>
            )}

            {result.figure && (
              <div className="struggle-section">
                <p className="struggle-section-label">
                  <span>{t('seek.figure')}</span>
                  <span className="struggle-section-rule" aria-hidden="true" />
                </p>
                <div className="struggle-saint">
                  <p className="struggle-saint-name">{result.figure.name}</p>
                  <p className="struggle-saint-desc">{result.figure.description}</p>
                  {result.figure.book_slug && (
                    <button
                      className="struggle-figure-link"
                      onClick={() => handleFigureLink(result.figure)}
                    >
                      <BookIcon />
                      <span>{t('seek.readStory')}</span>
                      <ChevronRight size={13} />
                    </button>
                  )}
                </div>
              </div>
            )}

          </div>
          {toast && <div className="bible-toast" role="status">{toast}</div>}
        </div>
      </div>
    )
  }

  // ---------- Category cards (plus inline Bible search) ----------
  const searchMode = query.trim().length >= 2

  return (
    <div className="page">
      <div className="page-header">
        {/* No back arrow: Seek is a tab, and a tab root has nowhere to
            go back to. Search is a state of this same screen, and the
            clear button inside the field returns from it, so the header
            keeps one height in both states. */}
        <p className="readings-eyebrow">{t('seek.title')}</p>
        {/* Both states are a single line of similar length, so the header
            keeps its height when search becomes active. A header that grew
            or shrank here would shift .page-content underneath it, since
            its top padding is driven by the measured --header-h. */}
        <h1 className="struggle-category-title">
          {searchMode ? t('seek.searchTitle') : t('seek.heroTitle')}
        </h1>
        <p className="seek-group-subtitle">
          {searchMode ? t('seek.searchSub') : t('seek.heroSub')}
        </p>
      </div>

      <div key={screenKey} ref={scrollRef} className="page-content">
        {error && <p className="auth-error">{error}</p>}

        <div className="bible-find bible-search-field">
          <svg className="bible-find-icon" viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <line x1="16.2" y1="16.2" x2="21" y2="21" />
          </svg>
          <input
            ref={searchInputRef}
            className="bible-search-input"
            aria-label={t('seek.searchPlaceholder')}
            type="search"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder={t('seek.searchPlaceholder')}
            autoComplete="off"
            autoCorrect="off"
            spellCheck={false}
            enterKeyHint="search"
          />
          {query && (
            <button
              type="button"
              className="bible-search-clear"
              onClick={() => {
                setQuery('')
                searchInputRef.current?.focus()
              }}
              aria-label={t('seek.clearSearch')}
            >
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none"
                   stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                   strokeLinejoin="round" aria-hidden="true">
                <path d="M18 6L6 18" />
                <path d="M6 6l12 12" />
              </svg>
            </button>
          )}
        </div>

        {searchMode ? (
          <>
            {searching && <p className="readings-loading">{t('seek.searching')}</p>}
            {searchError && <p className="auth-error">{searchError}</p>}
            {!searching && !searchError && results && (
              results.count === 0 ? (
                <p className="bible-search-empty">
                  No verses found for “{query.trim()}”
                  {/* Surfaced here because a failed search is exactly when
                      someone needs to know quotes do something. */}
                  <span className="bible-search-hint">{t('seek.quoteHint')}</span>
                </p>
              ) : (
                <div className="bible-search-results">
                  <p className="bible-search-count">
                    {results.count.toLocaleString()} {results.count === 1 ? t('seek.verse') : t('seek.verses')}
                    {results.phrase && ` · ${t('seek.exactPhrase')}`}
                    {results.count > results.results.length &&
                      ` · ${t('seek.showing', { n: results.results.length })}`}
                  </p>
                  {results.results.map(r => (
                    <button
                      key={`${r.book_slug}-${r.chapter_num}-${r.verse_num}`}
                      className="bible-search-result"
                      onClick={() => openVerse(r)}
                    >
                      <span className="bible-search-ref">{refFor(r)}</span>
                      <span className="bible-search-text">
                        <Highlighted value={r.marked || r.text} />
                      </span>
                    </button>
                  ))}
                  {results.results.length < results.count && (
                    <button
                      className="auth-demo-btn bible-search-more"
                      onClick={loadMore}
                      disabled={loadingMore}
                    >
                      {loadingMore
                        ? t('seek.loading')
                        : t('seek.loadMore', { n: Math.min(50, results.count - results.results.length) })}
                    </button>
                  )}
                </div>
              )
            )}
          </>
        ) : (
          <>
            <p className="reading-label seek-browse-label">
              <span>{t('seek.browse')}</span>
              <span className="reading-rule" aria-hidden="true" />
            </p>
            <div className="seek-category-list">
              {GROUPS.map(g => {
                const Icon = GROUP_ICONS[g.name]
                const open = group?.name === g.name
                return (
                  <div
                    key={g.name}
                    className={`seek-category-group ${open ? 'is-open' : ''}`}
                  >
                    <button
                      className={`seek-category-card ${g.tint}`}
                      onClick={() => toggleGroup(g)}
                      aria-expanded={open}
                    >
                      <span className="seek-category-icon">
                        <Icon />
                      </span>
                      <span className="seek-category-text">
                        <span className="seek-category-name">{seekLabel(g.name, lang)}</span>
                        {g.subtitle && (
                          <span className="seek-category-sub">
                            {g.subtitle[lang] || g.subtitle.en}
                          </span>
                        )}
                      </span>
                      <span className="seek-category-arrow">›</span>
                    </button>
                    {open && (
                      <div className="seek-topic-list seek-topic-inline">
                        {g.topics.map(topic => (
                          <button
                            key={topic}
                            className={`seek-topic-row ${g.tint}`}
                            onClick={() => handleSelect(topic)}
                          >
                            <span className="seek-topic-name">{seekLabel(topic, lang)}</span>
                            <span className="seek-topic-arrow">›</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

export default Struggle

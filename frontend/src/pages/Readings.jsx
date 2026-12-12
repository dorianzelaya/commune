import { useState, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import { localizeRef, bookName } from '../data/bibleIndex'
import { bySharedAddress, isScriptureNotice } from '../utils/verseAddresses'
import BIBLE_BOOKS from '../data/bible'
import { liturgicalDay } from '../data/liturgicalWeek'
import { parsePsalmRef, vulgateFor } from '../data/psalmStanzas'
import { authFetch } from '../api'
import { getLocalDateKey } from '../utils/dateKey'
import { currentReadingSnapshot, resolvedReadingLocation, guadalupeJudithSelection } from '../utils/readingsSnapshot'

// Liturgical colours are the Church's, not the user's theme: they stay
// the same whichever palette the app is set to.
const VESTMENT = {
  violet: '#6b4a9e', purple: '#6b4a9e', white: '#f2ead8', gold: '#e8b45c',
  red: '#b4323c', green: '#3f7d52', rose: '#d98aa0', black: '#2b2b2b',
}

function shiftDay(key, delta) {
  const d = new Date(key + 'T12:00:00')
  d.setDate(d.getDate() + delta)
  return d.toISOString().slice(0, 10)
}

// "Isaiah 26:1-6" -> where that is in the app's own Bible. The references
// arrive already converted to Douay numbering by the backend, so the
// chapter and verse carry straight over.
function refLocation(ref) {
  if (!ref) return null
  const m = /^\s*((?:[123]\s+)?[A-Za-z][A-Za-z ]*?)\s+(\d+):(\d+)(?:-(\d+))?/.exec(ref)
  if (!m) return null
  const name = m[1].trim().toLowerCase()
  const book = [...BIBLE_BOOKS.OT, ...BIBLE_BOOKS.NT]
    .find(b => b.name.toLowerCase() === name || b.slug === name.replace(/\s+/g, '-'))
  if (!book) return null
  return {
    slug: book.slug,
    chapter: parseInt(m[2], 10),
    verse: parseInt(m[3], 10),
    verseEnd: m[4] ? parseInt(m[4], 10) : parseInt(m[3], 10),
    testament: BIBLE_BOOKS.OT.some(b => b.slug === book.slug) ? 'OT' : 'NT',
  }
}

function Readings() {
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const today = getLocalDateKey()
  const [day, setDay] = useState(params.get('date') || today)
  const [readings, setReadings] = useState(() => {
    try {
      const saved = JSON.parse(localStorage.getItem('cached_home_data') || 'null')
      return saved && saved.date === day && currentReadingSnapshot(saved) ? saved : null
    } catch {
      return null
    }
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const seq = useRef(0)
  const [active, setActive] = useState('')
  const [stuck, setStuck] = useState(false)
  const [stanzas, setStanzas] = useState(null)

  useEffect(() => {
    const id = ++seq.current
    async function load() {
      setError('')
      setLoading(true)
      try {
        const response = await authFetch(`/readings/today?date=${day}&lang=${lang}`, { cache: 'no-store' })
        if (!response.ok) throw new Error(t('readings.loadError'))
        const data = await response.json()
        if (id !== seq.current) return
        if (!currentReadingSnapshot(data)) throw new Error(t('readings.loadError'))
        setReadings(data)
        // Only today's goes in the shared cache: the home screen and the
        // theme read the same key and must not pick up another date.
        if (day === today) localStorage.setItem('cached_home_data', JSON.stringify(data))
      } catch (err) {
        if (id === seq.current) setError(err.message)
      } finally {
        if (id === seq.current) setLoading(false)
      }
    }
    load()
  }, [day, lang])

  function go(delta) {
    const next = shiftDay(day, delta)
    setDay(next)
    setParams(next === today ? {} : { date: next }, { replace: true })
  }

  function pick(value) {
    if (!value) return
    setDay(value)
    setParams(value === today ? {} : { date: value }, { replace: true })
  }

  function locationFor(block) {
    // The displayed citation uses lectionary numbering, not necessarily the
    // shared Bible addresses. Prefer the backend's resolved location.
    const resolved = resolvedReadingLocation(readings?.locations, block.id, block.ref, BIBLE_BOOKS)
    return resolved ?? (guadalupeJudithSelection(block.ref) ? null : refLocation(block.ref))
  }

  function openInBible(block) {
    const loc = locationFor(block)
    if (!loc) return
    navigate('/bible', {
      state: {
        preview: { ...loc, land: true },
        returnTo: '/readings' + (day === today ? '' : `?date=${day}`),
      },
    })
  }

  const L = (en, es) => (lang === 'es' ? es : en)
  const locale = lang === 'es' ? 'es-ES' : 'en-US'
  const dateOn = new Date(day + 'T12:00:00')
  const dateLabel = dateOn.toLocaleDateString(locale, { weekday: 'long', month: 'long', day: 'numeric' })
  // The control says "Today", or a date a person reads rather than an ISO
  // key: "Dec 5, 2026", "5 dic 2026".
  const pickLabel = day === today
    ? L('Today', 'Hoy')
    : dateOn.toLocaleDateString(locale, { month: 'short', day: 'numeric', year: 'numeric' })
  // USCCB files its daily readings under MMDDYY, with a separate Spanish
  // edition at its own path. Built from the day on screen, so the link
  // always points at the readings being read.
  const usccbKey = day.slice(5, 7) + day.slice(8, 10) + day.slice(2, 4)
  const officialUrl = lang === 'es'
    ? `https://bible.usccb.org/es/bible/lecturas/${usccbKey}.cfm`
    : `https://bible.usccb.org/bible/readings/${usccbKey}.cfm`
  // The Spanish scripture is Torres Amat, not the Douay, so the notice
  // has to name whichever text is actually on the screen.
  const disclosure = L(
    'Scripture passages are presented using the Douay-Rheims Bible. Wording, verse numbering, and passage boundaries may differ from the approved liturgical text.',
    'Los pasajes bíblicos provienen de la Biblia Torres Amat. La redacción, la numeración de los versículos y la extensión de las lecturas pueden diferir del texto litúrgico aprobado.'
  )
  // The season and its week, not the day's memorial: a saint's red
  // vestment does not tell you it is Advent.
  const litDay = liturgicalDay(day, lang)
  const observance = litDay.label
  const vestment = VESTMENT[litDay.color]

  const blocks = readings ? [
    { id: 'first', label: t('readings.first'), short: t('readings.first'), ref: readings.first_reading_ref, text: readings.first_reading_text },
    { id: 'psalm', label: L('Responsorial psalm', 'Salmo responsorial'), short: L('Psalm', 'Salmo'), ref: readings.psalm_ref, text: readings.psalm_text },
    { id: 'second', label: t('readings.second'), short: t('readings.second'), ref: readings.second_reading_ref, text: readings.second_reading_text },
    { id: 'gospel', label: t('readings.gospel'), short: t('readings.gospel'), ref: readings.gospel_ref, text: readings.gospel_text },
  ].filter(b => b.ref) : []

  // The psalm as stanzas, from our own Douay text rather than the flat
  // paragraph. The refrain is absent on purpose: it is a Lectionary text
  // and needs a licence. If one is obtained it slots in above the first
  // stanza and between the others, and nothing else moves.
  useEffect(() => {
    setStanzas(null)
    const parsed = parsePsalmRef(readings?.psalm_ref)
    if (!parsed) return
    const map = vulgateFor(parsed.nab, parsed.stanzas[0][0])
    if (!map) return
    let dropped = false
    authFetch(`/bible/chapter/psalms/${map.chapter}?lang=${lang}`)
      .then(r => (r.ok ? r.json() : null))
      .then(data => {
        if (dropped || !data || !data.verses) return
        // Looked up by shared address rather than read in order, because a
        // stanza names our verse numbers. In Spanish a chapter arrives as
        // one block per printed verse, so a verse the edition splits
        // contributes both halves to the one address and a verse it merges
        // answers for two addresses from one block. In English this is the
        // one-to-one mapping it always was.
        const { text: byNum, source: srcOf } = bySharedAddress(data.verses)
        const built = parsed.stanzas
          .map(group => group
            .map(n => {
              const vm = vulgateFor(parsed.nab, n)
              const at = vm && vm.chapter === map.chapter ? n + vm.offset : null
              return { n, text: at ? byNum[at] : null, src: at ? srcOf[at] : null }
            })
            .filter(x => x.text)
            // Two of our verses printed as one must not print twice: the
            // second address resolves to the same block as the first.
            .filter((x, i, a) => i === 0 || x.src !== a[i - 1].src))
          .filter(g => g.length)
        if (built.length) setStanzas(built)
      })
      .catch(() => {})
    return () => { dropped = true }
  }, [readings, lang])

  // The shortcuts stick below the header, so they cover the top of the
  // scroll area. Publish their height the way PageTransition publishes
  // the header's, and the headings land clear of both.
  useEffect(() => {
    const page = document.querySelector('.page')
    if (!page) return
    const nav = document.querySelector('.readings-jump')
    page.style.setProperty('--jump-h', `${nav ? Math.round(nav.getBoundingClientRect().height) : 0}px`)
  }, [readings, lang])

  // The underline follows the scroll: whichever reading has passed under
  // the header is the marked one.
  useEffect(() => {
    const el = document.querySelector('.page-content')
    if (!el) return
    const onScroll = () => {
      const page = document.querySelector('.page')
      const h = parseFloat(page ? getComputedStyle(page).getPropertyValue('--header-h') : '') || 120
      const nav = document.querySelector('.readings-jump')
      const navRect = nav ? nav.getBoundingClientRect() : null
      const navH = navRect ? navRect.height : 0
      // Pinned means its top has arrived at the header. Only then does it
      // become chrome; floating in the middle of the page it is just the
      // labels and their underline.
      setStuck(!!navRect && navRect.top <= h + 0.5)
      let cur = ''
      for (const b of blocks) {
        const node = document.getElementById('reading-' + b.id)
        if (node && node.getBoundingClientRect().top <= h + navH + 24) cur = b.id
      }
      setActive(cur || (blocks[0] ? blocks[0].id : ''))
    }
    onScroll()
    el.addEventListener('scroll', onScroll, { passive: true })
    return () => el.removeEventListener('scroll', onScroll)
  }, [readings, lang, stanzas])

  function jump(id) {
    const el = document.getElementById('reading-' + id)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <div className="page">
      {/* With the shortcuts stuck beneath it the header is no longer the
          bottom of the chrome, so it hands its edge and its shadow over
          to them and the two read as one surface. */}
      <div className={`page-header readings-head${stuck ? ' readings-chrome' : ''}`}>
        <p className="readings-eyebrow">{t('readings.eyebrow')}</p>
        <h1 className="readings-date">{dateLabel}</h1>
        {observance && (
          <p className="readings-observance">
            {vestment && <span className="readings-vestment" style={{ backgroundColor: vestment }} aria-hidden="true" />}
            {observance}
          </p>
        )}
      </div>

      <div className="page-content readings-scroll">
        <div className="readings-datebar">
          <button className="readings-step" onClick={() => go(-1)} aria-label={L('Previous day', 'Día anterior')}>
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M15 18l-6-6 6-6" />
            </svg>
          </button>
          <label className="readings-datepick">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <rect x="3" y="5" width="18" height="16" rx="2" />
              <path d="M8 3v4M16 3v4M3 10h18" />
            </svg>
            <span>{pickLabel}</span>
            <input type="date" value={day} onChange={e => pick(e.target.value)} aria-label={L('Choose a date', 'Elegir una fecha')} />
          </label>
          <button className="readings-step" onClick={() => go(1)} aria-label={L('Next day', 'Día siguiente')}>
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M9 18l6-6-6-6" />
            </svg>
          </button>
        </div>

        {day !== today && (
          <button className="readings-backtoday" onClick={() => pick(today)}>
            <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 4v4h4" />
            </svg>
            <span>{L('Back to today', 'Volver a hoy')}</span>
          </button>
        )}

        {error && <p className="auth-error">{error}</p>}
        {loading && !readings && <p className="readings-loading">{t('common.loading')}</p>}

        {blocks.length > 1 && (
          <div className={`readings-jump${stuck ? ' is-stuck' : ''}`}>
            {blocks.map(b => (
              <button
                key={b.id}
                className={`readings-jump-item ${active === b.id ? 'is-active' : ''}`}
                onClick={() => jump(b.id)}
              >
                {b.short}
              </button>
            ))}
          </div>
        )}

        {readings && blocks.length === 0 && !loading && (
          <p className="bible-search-empty">{L('No readings published for this date.', 'No hay lecturas publicadas para esta fecha.')}</p>
        )}

        <div className="readings-list">
          {blocks.map(b => (
            <div className="reading-block" id={'reading-' + b.id} key={b.id}>
              <p className="reading-label">
                <span>{b.label}</span>
                <span className="reading-rule" aria-hidden="true" />
              </p>
              <p className="reading-ref">{localizeRef(b.ref, lang)}</p>
              {b.id === 'psalm' && stanzas ? (
                <div className="psalm-stanzas">
                  {stanzas.map((group, i) => (
                    <p className="reading-text psalm-stanza" key={i}>
                      {group.map(v => <span className="psalm-line" key={v.n}>{v.text}</span>)}
                    </p>
                  ))}
                </div>
              ) : isScriptureNotice(b.text) ? (
                // Not Scripture: either this edition does not contain the
                // passage, or it could not be loaded. Rendering it in the
                // Scripture face would present the sentence as the reading.
                <p className="reading-notice">{b.text}</p>
              ) : (
                <p className="reading-text">{b.text}</p>
              )}
              {locationFor(b) && (
                <button className="reading-open" onClick={() => openInBible(b)}>
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M3 5a2 2 0 012-2h5v18H5a2 2 0 01-2-2z" />
                    <path d="M21 5a2 2 0 00-2-2h-5v18h5a2 2 0 002-2z" />
                  </svg>
                  <span>{L('Read in Bible', 'Leer en la Biblia')}</span>
                </button>
              )}
            </div>
          ))}
        </div>

        {blocks.length > 0 && (
          <div className="readings-disclosure">
            <p>{disclosure}</p>
            <a className="readings-official" href={officialUrl} target="_blank" rel="noopener noreferrer">
              <span>{L('View official Mass readings', 'Ver las lecturas oficiales de la Misa')}</span>
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M14 4h6v6" />
                <path d="M20 4l-9 9" />
                <path d="M19 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V6a1 1 0 011-1h5" />
              </svg>
            </a>
          </div>
        )}
      </div>
    </div>
  )
}

export default Readings

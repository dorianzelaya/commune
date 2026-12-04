import { useState, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import { localizeRef, bookName } from '../data/bibleIndex'
import BIBLE_BOOKS from '../data/bible'
import { seasonName } from '../data/seasons'
import { authFetch } from '../api'
import { getLocalDateKey } from '../utils/dateKey'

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
      return saved && saved.date === getLocalDateKey() ? saved : null
    } catch {
      return null
    }
  })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const seq = useRef(0)

  useEffect(() => {
    const id = ++seq.current
    async function load() {
      setError('')
      setLoading(true)
      try {
        const response = await authFetch(`/readings/today?date=${day}&lang=${lang}`)
        if (!response.ok) throw new Error(t('readings.loadError'))
        const data = await response.json()
        if (id !== seq.current) return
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

  function openInBible(ref) {
    const loc = refLocation(ref)
    if (!loc) return
    navigate('/bible', {
      state: {
        preview: { ...loc, land: true },
        returnTo: '/readings' + (day === today ? '' : `?date=${day}`),
      },
    })
  }

  const L = (en, es) => (lang === 'es' ? es : en)
  const dateLabel = new Date(day + 'T12:00:00').toLocaleDateString(
    lang === 'es' ? 'es-ES' : 'en-US',
    { weekday: 'long', month: 'long', day: 'numeric' }
  )
  const observance = readings?.saint_name || seasonName(readings?.liturgical_season, t)
  const vestment = VESTMENT[(readings?.liturgical_color || '').toLowerCase()]

  const blocks = readings ? [
    { id: 'first', label: t('readings.first'), ref: readings.first_reading_ref, text: readings.first_reading_text },
    { id: 'psalm', label: L('Responsorial psalm', 'Salmo responsorial'), ref: readings.psalm_ref, text: readings.psalm_text },
    { id: 'second', label: t('readings.second'), ref: readings.second_reading_ref, text: readings.second_reading_text },
    { id: 'gospel', label: t('readings.gospel'), ref: readings.gospel_ref, text: readings.gospel_text },
  ].filter(b => b.ref) : []

  function jump(id) {
    const el = document.getElementById('reading-' + id)
    if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <div className="page">
      <div className="page-header">
        <p className="readings-eyebrow">{t('readings.eyebrow')}</p>
        <h1 className="readings-date">{dateLabel}</h1>
        {observance && (
          <p className="readings-observance">
            {vestment && <span className="readings-vestment" style={{ backgroundColor: vestment }} aria-hidden="true" />}
            {observance}
          </p>
        )}
      </div>

      <div className="page-content">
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
            <span>{day === today ? L('Today', 'Hoy') : day}</span>
            <input type="date" value={day} onChange={e => pick(e.target.value)} aria-label={L('Choose a date', 'Elegir una fecha')} />
          </label>
          <button className="readings-step" onClick={() => go(1)} aria-label={L('Next day', 'Día siguiente')}>
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M9 18l6-6-6-6" />
            </svg>
          </button>
        </div>

        {day !== today && (
          <button className="readings-today" onClick={() => pick(today)}>
            {L('Back to today', 'Volver a hoy')}
          </button>
        )}

        {error && <p className="auth-error">{error}</p>}
        {loading && !readings && <p className="readings-loading">{t('common.loading')}</p>}

        {blocks.length > 1 && (
          <div className="readings-jump">
            {blocks.map(b => (
              <button key={b.id} className="readings-jump-chip" onClick={() => jump(b.id)}>
                {b.label}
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
              <p className="reading-text">{b.text}</p>
              {refLocation(b.ref) && (
                <button className="reading-open" onClick={() => openInBible(b.ref)}>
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
      </div>
    </div>
  )
}

export default Readings

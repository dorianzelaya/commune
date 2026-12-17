import { useNavigate } from 'react-router-dom'
import { savedVerseNumbers } from '../utils/savedVerses'
import { useLang } from '../i18n/LanguageContext'
import { bookName } from '../data/bibleIndex'
import { useState, useEffect } from 'react'
import BIBLE_BOOKS from '../data/bible'
import { authFetch } from '../api'
import { findPrayer, normalizeSavedList } from '../data/prayerIndex'

function getTodayStr() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function daysBetween(fromStr, toStr) {
  const [y1, m1, d1] = fromStr.split('-').map(Number)
  const [y2, m2, d2] = toStr.split('-').map(Number)
  const a = new Date(y1, m1 - 1, d1)
  const b = new Date(y2, m2 - 1, d2)
  return Math.round((b - a) / (1000 * 60 * 60 * 24))
}

const STREAK_VERSION = 2

function updateStreak() {
  const today = getTodayStr()
  const fresh = { v: STREAK_VERSION, count: 1, lastDate: today }
  try {
    const raw = localStorage.getItem('prayer_streak')
    if (!raw) {
      localStorage.setItem('prayer_streak', JSON.stringify(fresh))
      return fresh
    }
    const stored = JSON.parse(raw)
    if (stored.v !== STREAK_VERSION) {
      localStorage.setItem('prayer_streak', JSON.stringify(fresh))
      return fresh
    }
    const { count, lastDate } = stored
    if (lastDate === today) return stored
    const diff = daysBetween(lastDate, today)
    if (diff <= 0) {
      const resynced = { v: STREAK_VERSION, count, lastDate: today }
      localStorage.setItem('prayer_streak', JSON.stringify(resynced))
      return resynced
    }
    const newCount = diff === 1 ? count + 1 : 1
    const updated = { v: STREAK_VERSION, count: newCount, lastDate: today }
    localStorage.setItem('prayer_streak', JSON.stringify(updated))
    return updated
  } catch {
    localStorage.setItem('prayer_streak', JSON.stringify(fresh))
    return fresh
  }
}

function resetStreak() {
  const fresh = { v: STREAK_VERSION, count: 1, lastDate: getTodayStr() }
  localStorage.setItem('prayer_streak', JSON.stringify(fresh))
  return fresh
}

// Returns ids. Old installs hold full snapshots keyed on the English
// name; normalizeSavedList migrates those as it reads them, which is why
// nothing here has to know the old shape.
function getSavedIds() {
  try {
    return normalizeSavedList(JSON.parse(localStorage.getItem('saved_prayers') || '[]'))
      .map(p => p.id)
  } catch {
    return []
  }
}

function removeSavedPrayer(id) {
  const kept = getSavedIds().filter(savedId => savedId !== id)
  localStorage.setItem('saved_prayers', JSON.stringify(kept.map(i => ({ id: i }))))
  return kept
}

function getSavedVerses() {
  try {
    return JSON.parse(localStorage.getItem('saved_verses') || '[]')
  } catch {
    return []
  }
}

function removeSavedVerse(id) {
  const saved = getSavedVerses().filter(v => v.id !== id)
  localStorage.setItem('saved_verses', JSON.stringify(saved))
  return saved
}

function getReadChapters() {
  try {
    return JSON.parse(localStorage.getItem('bible_read_chapters') || '{}')
  } catch {
    return {}
  }
}

function formatJournalDate(dateStr, t, lang) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const date = new Date(y, m - 1, d)
  const today = new Date()
  const isToday =
    date.getFullYear() === today.getFullYear() &&
    date.getMonth() === today.getMonth() &&
    date.getDate() === today.getDate()
  if (isToday) return t('profile.today')
  return date.toLocaleDateString(lang === 'es' ? 'es-ES' : lang, {
    weekday: 'long', month: 'long', day: 'numeric', year: 'numeric',
  })
}

// Takes t as a prop rather than calling useLang: this is a module-level
// helper, not a component rendered inside the provider tree by itself.
function BackButton({ onClick, t }) {
  return (
    <button className="back-button" onClick={onClick} aria-label={t('common.back')}>
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
           strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <polyline points="15 18 9 12 15 6" />
      </svg>
    </button>
  )
}

// Title/eyebrow shown per view. All views have a back button. Centralized so the header is ONE piece of JSX instead of
// being duplicated (and re-mounted) inside every branch.
// Keys, not text: this object is module scope, so it cannot call t().
// The header resolves them at render, which is also what makes the
// titles change the moment the language does.
const VIEW_META = {
  main:          { eyebrow: 'walk.eyebrow', title: 'home.tile.dailyWalk' },
  journal:       { eyebrow: 'home.tile.dailyWalk',       title: 'profile.journal' },
  'reading-plan':{ eyebrow: 'home.tile.dailyWalk',       title: 'profile.readingPlan' },
  saved:         { eyebrow: 'home.tile.dailyWalk',       title: 'profile.myPrayers' },
  verses:        { eyebrow: 'home.tile.dailyWalk',       title: 'profile.myVerses' },
  'prayer-detail': { eyebrow: 'profile.myPrayers', title: null }, // title = prayer name
}

function WalkIcon({ name }) {
  const paths = {
    flame: 'M12 22c-4.4 0-7.5-3-7.5-7.2 0-3.3 2.1-6.1 4.8-8.3-.3 2.9.8 4.1 1.8 4.7C14 8.6 14.6 5.1 13.8 2c3.5 3 5.7 7.5 5.7 12.4C19.5 18.9 16.3 22 12 22ZM12 22c-2 0-3.5-1.4-3.5-3.3 0-1.7 1.1-3.3 3.5-5.3 2.4 2 3.5 3.6 3.5 5.3 0 1.9-1.5 3.3-3.5 3.3Z',
    journal: 'M4 3h15v18H4zM8 3v18M11 8h5M11 12h5M11 16h3',
    book: 'M12 5C9 3 5 3 2 4v15c4-1 7-1 10 1 3-2 6-2 10-1V4c-3-1-7-1-10 1ZM12 5v15',
    heart: 'M20.8 5.6a5.2 5.2 0 0 0-7.4 0L12 7l-1.4-1.4a5.2 5.2 0 0 0-7.4 7.4L12 21l8.8-8a5.2 5.2 0 0 0 0-7.4Z',
    bookmark: 'M6 3h12v18l-6-4-6 4V3Z',
    chevron: 'm9 6 6 6-6 6',
  }
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]} /></svg>
}

function DailyWalk() {
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const [streak, setStreak] = useState({ count: 0, lastDate: null })
  const [savedIds, setSavedIds] = useState([])
  const [savedVerses, setSavedVerses] = useState([])
  const [readChapters, setReadChapters] = useState({})
  const [view, setView] = useState('main')
  // The id, not the object: holding the object would pin it to the
  // language it was opened in.
  const [selectedPrayerId, setSelectedPrayerId] = useState(null)

  const [journal, setJournal] = useState([])
  const [journalText, setJournalText] = useState('')
  const [journalLoading, setJournalLoading] = useState(false)
  const [journalError, setJournalError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    setStreak(updateStreak())
    setSavedIds(getSavedIds())
    setSavedVerses(getSavedVerses())
    setReadChapters(getReadChapters())
  }, [])

  async function loadJournal() {
    setJournalLoading(true)
    setJournalError('')
    try {
      const res = await authFetch('/journal')
      if (res.status === 401) throw new Error(t('profile.sessionExpired'))
      if (!res.ok) throw new Error(t('profile.journalLoadError'))
      setJournal(await res.json())
    } catch (err) {
      setJournalError(err.message)
    } finally {
      setJournalLoading(false)
    }
  }

  async function handleSaveEntry() {
    const text = journalText.trim()
    if (!text || saving) return
    setSaving(true)
    setJournalError('')
    try {
      const res = await authFetch('/journal', {
        method: 'POST',
        json: { text, date: getTodayStr() },
      })
      if (res.status === 401) throw new Error(t('profile.sessionExpired'))
      if (!res.ok) throw new Error(t('profile.journalSaveError'))
      const created = await res.json()
      setJournal(prev => [created, ...prev])
      setJournalText('')
    } catch (err) {
      setJournalError(err.message)
    } finally {
      setSaving(false)
    }
  }

  async function handleDeleteEntry(id) {
    const previous = journal
    setJournal(prev => prev.filter(e => e.id !== id))
    try {
      const res = await authFetch(`/journal/${id}`, { method: 'DELETE' })
      if (!res.ok && res.status !== 204) throw new Error()
    } catch {
      setJournal(previous)
      setJournalError(t('profile.journalDeleteError'))
    }
  }

  useEffect(() => {
    if (view === 'journal') loadJournal()
  }, [view])

  useEffect(() => {
    const el = document.querySelector('.page-content')
    if (el) el.scrollTop = 0
  }, [view, selectedPrayerId])

  function handleResetStreak() {
    setStreak(resetStreak())
  }

  function handleUnsave(id) {
    setSavedIds(removeSavedPrayer(id))
    if (selectedPrayerId === id) setSelectedPrayerId(null)
  }

  function handleUnsaveVerse(id) {
    setSavedVerses(removeSavedVerse(id))
  }

  const allBooks = [...BIBLE_BOOKS.OT, ...BIBLE_BOOKS.NT]
  const totalChaptersRead = Object.values(readChapters).reduce((sum, chs) => sum + chs.length, 0)
  const totalChapters = allBooks.reduce((sum, book) => sum + book.chapters, 0)
  const hasStarted = totalChaptersRead > 0

  // Which view are we effectively on, for header purposes
  // Resolved per render, so switching language re-reads every prayer
  // from the new table instead of showing a stale snapshot.
  const selectedPrayer = findPrayer(selectedPrayerId, lang)
  const savedPrayers = savedIds
    .map(id => findPrayer(id, lang))
    .filter(Boolean)

  const activeView = selectedPrayer ? 'prayer-detail' : view
  const meta = VIEW_META[activeView] || VIEW_META.main
  const headerTitle = activeView === 'prayer-detail'
    ? selectedPrayer?.name
    : (meta.title ? t(meta.title) : null)

  function handleBack() {
    if (selectedPrayer) {
      setSelectedPrayerId(null)
    } else if (view !== 'main') {
      setView('main')
    } else {
      navigate('/home')
    }
  }

  return (
    <div className="page">
      <div className="page-header">
        <BackButton t={t} onClick={handleBack} />
        <p className="readings-eyebrow">{t(meta.eyebrow)}</p>
        {activeView === 'prayer-detail' ? (
          <div className="prayer-header-row">
            <h1 className="struggle-category-title">{headerTitle}</h1>
            <button
              className="prayer-bookmark-btn saved"
              onClick={() => handleUnsave(selectedPrayer.id)}
              aria-label={t('profile.removePrayer')}
            >
              ★
            </button>
          </div>
        ) : (
          <h1 className="profile-title">{headerTitle}</h1>
        )}
        {activeView === 'reading-plan' && hasStarted && (
          <p className="profile-reading-total">{t('walk.chaptersRead', { read: totalChaptersRead.toLocaleString(lang), total: totalChapters.toLocaleString(lang) })}</p>
        )}
      </div>

      <div className="page-content">

        {/* ---------- Prayer detail ---------- */}
        {activeView === 'prayer-detail' && (
          <>
            {selectedPrayer.image && (
              <div className="prayer-image-block">
                <img src={selectedPrayer.image} alt={selectedPrayer.name} className="prayer-image" />
                {selectedPrayer.caption && <p className="prayer-image-caption">{selectedPrayer.caption}</p>}
              </div>
            )}
            <div className="prayer-detail-card">
              <p className="prayer-detail-text">{selectedPrayer.text}</p>
            </div>
            {selectedPrayer.history && (
              <div className="prayer-history-card">
                <p className="prayer-history-label">{t('prayers.about')}</p>
                <p className="prayer-history-text">{selectedPrayer.history}</p>
              </div>
            )}
          </>
        )}

        {/* ---------- My Prayers ---------- */}
        {activeView === 'saved' && (
          savedPrayers.length === 0 ? (
            <div className="profile-empty">
              <p className="profile-empty-text">{t('profile.noPrayers')}</p>
            </div>
          ) : (
            <div className="prayers-items">
              {savedPrayers.map(prayer => (
                <div key={prayer.id} className="saved-prayer-row">
                  <button className="saved-prayer-name-btn" onClick={() => setSelectedPrayerId(prayer.id)}>
                    {prayer.name}
                  </button>
                  <button
                    className="saved-prayer-unsave-btn"
                    onClick={() => handleUnsave(prayer.id)}
                    aria-label={t('profile.removePrayer') + ': ' + prayer.name}
                  >
                    ★
                  </button>
                </div>
              ))}
            </div>
          )
        )}

        {/* ---------- My Verses ---------- */}
        {activeView === 'verses' && (
          savedVerses.length === 0 ? (
            <div className="profile-empty">
              <p className="profile-empty-text">{t('profile.noVerses')}</p>
            </div>
          ) : (
            <div className="prayers-items">
              {savedVerses.map(v => (
                <div key={v.id} className="saved-verse-row">
                  <div className="saved-verse-content">
                    <p className="saved-verse-text">"{v.text}"</p>
                    <p className="saved-verse-ref">{bookName(v.bookSlug, lang) || v.bookName} {v.chapter}:{savedVerseNumbers(v)}</p>
                  </div>
                  <button
                    className="saved-prayer-unsave-btn"
                    onClick={() => handleUnsaveVerse(v.id)}
                    aria-label={t('profile.removeSaved', { ref: `${bookName(v.bookSlug, lang) || v.bookName} ${v.chapter}:${savedVerseNumbers(v)}` })}
                  >
                    ★
                  </button>
                </div>
              ))}
            </div>
          )
        )}

        {/* ---------- Prayer journal ---------- */}
        {activeView === 'journal' && (
          <>
            <div className="journal-compose">
              <textarea
                className="journal-input"
                placeholder={t('profile.journalPlaceholder')}
                value={journalText}
                onChange={e => setJournalText(e.target.value)}
                rows={4}
                maxLength={5000}
              />
              <button
                className="journal-save-btn"
                onClick={handleSaveEntry}
                disabled={!journalText.trim() || saving}
              >
                {saving ? t('profile.saving') : t('profile.saveEntry')}
              </button>
            </div>

            {journalError && <p className="auth-error">{journalError}</p>}
            {journalLoading && <p className="readings-loading">{t('common.loading')}</p>}

            {!journalLoading && journal.length === 0 && !journalError && (
              <p className="profile-reading-prompt">{t('profile.emptyJournal')}</p>
            )}

            {(() => {
              const grouped = journal.reduce((acc, entry) => {
                (acc[entry.date] = acc[entry.date] || []).push(entry)
                return acc
              }, {})
              const dates = Object.keys(grouped).sort().reverse()
              return dates.map(date => (
                <div key={date} className="journal-day">
                  <p className="journal-date">{formatJournalDate(date, t, lang)}</p>
                  {grouped[date].map(entry => (
                    <div key={entry.id} className="journal-entry">
                      <p className="journal-entry-text">{entry.text}</p>
                      <button
                        className="journal-delete-btn"
                        onClick={() => handleDeleteEntry(entry.id)}
                        aria-label={t('profile.deleteEntry')}
                      >
                        ×
                      </button>
                    </div>
                  ))}
                </div>
              ))
            })()}
          </>
        )}

        {/* ---------- Reading plan ---------- */}
        {activeView === 'reading-plan' && (
          <>
            {!hasStarted && (
              <p className="profile-reading-prompt">{t('profile.noProgress')}</p>
            )}
            <div className="profile-reading-list">
              {allBooks.map(b => {
                const readCount = readChapters[b.slug]?.length || 0
                const pct = Math.round((readCount / b.chapters) * 100)
                const done = readCount === b.chapters
                return (
                  <div key={b.slug} className="profile-reading-item">
                    <div className="profile-reading-item-header">
                      <span className="profile-reading-book-name">{bookName(b, lang)}</span>
                      <span className={`profile-reading-book-count ${done ? 'done' : ''}`}>
                        {done ? `\u2713 ${t('common.complete')}` : `${readCount}/${b.chapters}`}
                      </span>
                    </div>
                    <div className="profile-reading-bar-bg">
                      <div className="profile-reading-bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                )
              })}
            </div>
          </>
        )}

        {activeView === 'main' && (
          <div className="daily-walk-main">
            <p className="profile-section-label">{t('profile.streak')}</p>
            <div className="profile-section">
              <div className="profile-streak-card">
                <span className="daily-walk-flame"><WalkIcon name="flame" /></span>
                <div className="profile-streak-info">
                  <p className="profile-streak-count">{streak.count} {streak.count === 1 ? t('profile.dayOne') : t('profile.dayMany')}</p>
                  <p className="profile-streak-sub">{t('walk.streakDescription')}</p>
                </div>
              </div>
              <button className="profile-streak-reset" onClick={handleResetStreak}>{t('profile.resetStreak')}</button>
            </div>
            <p className="profile-section-label">{t('walk.personalSpace')}</p>
            <div className="home-panel">
              {[
                { view: 'journal', icon: 'journal', title: 'profile.journal', subtitle: 'walk.journalDescription' },
                { view: 'reading-plan', icon: 'book', title: 'profile.readingPlan', subtitle: 'walk.readingDescription' },
                { view: 'saved', icon: 'heart', title: 'profile.myPrayers', subtitle: 'walk.prayersDescription', count: savedPrayers.length },
                { view: 'verses', icon: 'bookmark', title: 'profile.myVerses', subtitle: 'walk.versesDescription', count: savedVerses.length },
              ].map(item => (
                <button key={item.view} className="home-row" onClick={() => setView(item.view)}>
                  <span className="home-row-icon"><WalkIcon name={item.icon} /></span>
                  <span className="home-row-text">
                    <span className="home-row-name">{t(item.title)}</span>
                    <span className="home-row-value">{t(item.subtitle)}</span>
                  </span>
                  {item.count > 0 && <span className="daily-walk-count">{item.count}</span>}
                  <span className="home-row-chevron"><WalkIcon name="chevron" /></span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export default DailyWalk

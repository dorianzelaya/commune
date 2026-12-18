import { useEffect, useState } from 'react'
import { useLang } from '../i18n/LanguageContext'
import { getLocalDateKey } from '../utils/dateKey.js'
import { prayerStats } from '../utils/prayerHistory.js'
import { PRAYER_HISTORY_EVENT, readPrayerHistory, recordPrayerToday, syncPrayerHistory } from '../utils/prayerHistoryStore'
import AsciiFlame from './AsciiFlame'
import { SYNC_EVENT } from '../utils/syncedState'

function legacyCount() {
  try {
    const v = JSON.parse(localStorage.getItem('prayer_streak') || 'null')
    return v?.v === 2 && Number.isSafeInteger(v.count) && v.count > 0 ? v.count : 0
  } catch { return 0 }
}
export default function PrayerStreak() {
  const { t, lang } = useLang()
  const [history, setHistory] = useState(readPrayerHistory)
  const [today, setToday] = useState(getLocalDateKey)
  const [legacy, setLegacy] = useState(legacyCount)
  const [error, setError] = useState(false)
  useEffect(() => {
    function refresh() {
      setHistory(readPrayerHistory())
      setToday(getLocalDateKey())
      setLegacy(legacyCount())
    }
    refresh()
    void syncPrayerHistory()
    const timer = window.setInterval(refresh, 15000)
    window.addEventListener(PRAYER_HISTORY_EVENT, refresh)
    window.addEventListener('storage', refresh)
    window.addEventListener(SYNC_EVENT, refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener(PRAYER_HISTORY_EVENT, refresh)
      window.removeEventListener('storage', refresh)
      window.removeEventListener(SYNC_EVENT, refresh)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [])
  const stats = prayerStats(history.dates, today)
  const known = history.hasCache || history.dates.length > 0
  const format = (date, options) => new Date(date + 'T12:00:00Z').toLocaleDateString(lang, { ...options, timeZone: 'UTC' })
  function mark() {
    setError(!recordPrayerToday())
    setHistory(readPrayerHistory())
    setToday(getLocalDateKey())
  }
  const count = n => known ? n + ' ' + t(n === 1 ? 'profile.dayOne' : 'profile.dayMany') : '—'
  return (
    <>
      <h2 className="profile-section-label">{t('profile.streak')}</h2>
      <div className="profile-section walk-prayer-streak">
        <div className="profile-streak-card">
          <AsciiFlame />
          <div className="profile-streak-info">
            <p className="profile-streak-count">{count(stats.current)}</p>
            <p className="profile-streak-sub">{t('walk.streakDescription')}</p>
          </div>
        </div>
        <div className="walk-streak-week" role="group" aria-label={t('walk.lastSevenDays')}>
          {stats.week.map(day => (
            <div key={day.date} className={'walk-streak-day' + (day.today ? ' is-today' : '')}
              aria-label={format(day.date, { weekday: 'long', month: 'long', day: 'numeric' }) + ': ' + t(day.prayed ? 'walk.prayed' : history.hasCache ? 'walk.notRecorded' : 'walk.unknownPrayerDay')}>
              <span>{format(day.date, { weekday: 'short' })}</span>
              <span className={'walk-streak-dot' + (day.prayed ? ' is-prayed' : '')} aria-hidden="true">
                {day.prayed && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 4 4L19 6"/></svg>}
              </span>
            </div>
          ))}
        </div>
        <div className="walk-streak-longest"><span>{t('walk.longestStreak')}</span><strong>{count(stats.longest)}</strong></div>
        <div className="walk-streak-actions">
          <button type="button" className="walk-streak-mark" disabled={stats.prayedToday} onClick={mark}>{t(stats.prayedToday ? 'walk.prayedToday' : 'walk.markPrayed')}</button>
          {error && <p role="alert" className="walk-streak-note">{t('walk.prayerSaveError')}</p>}
          {history.pending.length > 0 && <p role="status" className="walk-streak-note">{t('walk.pendingPrayerSync')}</p>}
          {!history.hasCache && <p className="walk-streak-note">{t('walk.historyNotLoaded')}</p>}
          {legacy > 0 && <p className="walk-streak-note">{t('walk.legacyStreak', { n: legacy })}</p>}
        </div>
      </div>
    </>
  )
}

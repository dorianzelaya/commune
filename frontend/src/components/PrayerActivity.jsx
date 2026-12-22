import { useEffect, useState } from 'react'
import { useLang } from '../i18n/LanguageContext'
import { getLocalDateKey } from '../utils/dateKey.js'
import { PRAYER_HISTORY_EVENT, readPrayerHistory, syncPrayerHistory } from '../utils/prayerHistoryStore'
import { activityMonth, clampActivityMonth, monthKey, shiftMonth } from '../utils/prayerActivity.js'

function Arrow({ next }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={next ? 'm9 6 6 6-6 6' : 'm15 6-6 6 6 6'} /></svg>
}

export default function PrayerActivity() {
  const { t, lang } = useLang()
  const [history, setHistory] = useState(readPrayerHistory)
  const [today, setToday] = useState(getLocalDateKey)
  const [selection, setSelection] = useState(null)
  const [refreshing, setRefreshing] = useState(false)
  const [syncFailed, setSyncFailed] = useState(false)

  useEffect(() => {
    let active = true
    function refresh() {
      setHistory(readPrayerHistory())
      setToday(getLocalDateKey())
    }
    refresh()
    void syncPrayerHistory().then(ok => { if (active) setSyncFailed(!ok) })
    const timer = window.setInterval(refresh, 15000)
    window.addEventListener(PRAYER_HISTORY_EVENT, refresh)
    window.addEventListener('storage', refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      active = false
      window.clearInterval(timer)
      window.removeEventListener(PRAYER_HISTORY_EVENT, refresh)
      window.removeEventListener('storage', refresh)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [])

  const month = clampActivityMonth(selection ?? monthKey(today), history, today)
  const calendar = activityMonth(history, month, today)
  const format = (date, options) => new Date(date + 'T12:00:00Z').toLocaleDateString(lang, { ...options, timeZone: 'UTC' })
  const monthTitle = format(month + '-01', { month: 'long', year: 'numeric' })
  const weekday = i => format('2024-01-0' + (i + 1), { weekday: 'short' })
  function move(delta) {
    const next = shiftMonth(month, delta)
    setSelection(next === calendar.current ? null : next)
  }
  async function retry() {
    setRefreshing(true)
    try { setSyncFailed(!(await syncPrayerHistory())) }
    finally { setRefreshing(false) }
  }

  return (
    <section className="walk-activity">
      <p className="intentions-intro">{t('activity.intro')}</p>
      <div className="profile-section walk-activity-card">
        <div className="walk-activity-nav">
          <button type="button" disabled={!calendar.canPrevious} onClick={() => move(-1)} aria-label={t('activity.previousMonth')}><Arrow /></button>
          <h2 aria-live="polite">{monthTitle}</h2>
          <button type="button" disabled={!calendar.canNext} onClick={() => move(1)} aria-label={t('activity.nextMonth')}><Arrow next /></button>
        </div>
        <div className="walk-activity-summary" aria-live="polite">
          <strong>{history.hasCache || calendar.recorded ? calendar.recorded.toLocaleString(lang) : '—'}</strong>
          <span>{t(calendar.recorded === 1 ? 'activity.oneDay' : 'activity.manyDays')}</span>
        </div>
        <div className="walk-activity-grid" role="group" aria-label={monthTitle}>
          {Array.from({length:7}, (_, i) => <span key={'weekday-' + i} className="walk-activity-weekday" aria-hidden="true">{weekday(i)}</span>)}
          {calendar.cells.map((cell, i) => cell ? (
            <div key={cell.date} className={'walk-activity-day is-' + cell.status + (cell.today ? ' is-today' : '') + (cell.pending ? ' is-pending' : '')}
              role="img" aria-label={format(cell.date, { weekday:'long', month:'long', day:'numeric', year:'numeric' }) + ': ' + t(cell.status === 'recorded' ? 'walk.prayed' : cell.status === 'future' ? 'activity.future' : cell.status === 'unknown' ? 'walk.unknownPrayerDay' : 'walk.notRecorded') + (cell.pending ? ', ' + t('activity.pending') : '') + (cell.today ? ', ' + t('profile.today') : '')}>
              <span aria-hidden="true">{cell.day}</span>
              {cell.status === 'recorded' && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12 4 4L19 6"/></svg>}
            </div>
          ) : <span key={'empty-' + i} aria-hidden="true" />)}
        </div>
        <div className="walk-activity-legend"><span className="walk-activity-key" aria-hidden="true">✓</span>{t('walk.prayed')}<span className="walk-activity-key is-today" aria-hidden="true" />{t('profile.today')}</div>
        {!history.hasCache && <p className="walk-activity-note">{t('walk.historyNotLoaded')}</p>}
        {calendar.pending > 0 && <p className="walk-activity-note" role="status">{t('walk.pendingPrayerSync')}</p>}
        {history.hasCache && !calendar.recorded && <p className="walk-activity-note">{t('activity.emptyMonth')}</p>}
        {syncFailed && <div className="walk-activity-note"><p>{t('activity.syncUnavailable')}</p><button type="button" className="routine-link" disabled={refreshing} onClick={retry}>{t('activity.refresh')}</button></div>}
      </div>
      {month !== calendar.current && <button type="button" className="routine-link walk-activity-current" onClick={() => setSelection(null)}>{t('activity.currentMonth')}</button>}
      <p className="walk-activity-footnote">{t('activity.note')}</p>
    </section>
  )
}

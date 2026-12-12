import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useLang } from '../../i18n/LanguageContext'
import { rankName } from '../../data/ranks'
import { SUNDAY, THURSDAY, formatCivilDate, shiftCivilDay, shiftCivilMonth } from '../../saintsFeasts'

const ROLES = ['primary', 'optional', 'restricted', 'remembered']
const DATE_LABEL = { weekday: 'long', month: 'long', day: 'numeric' }

export function calendarRank(rank, t) {
  if (['weekday', 'commemoration', 'unspecified'].includes(rank)) return t(`saints.${rank}`)
  return rankName(rank, t)
}

export function ProfileSelect({ profile, onChange }) {
  const { t } = useLang()
  return (
    <label className="sf-field">
      <span>{t('saints.profile')}</span>
      <select value={profile} onChange={event => onChange(event.target.value)}>
        <option value={SUNDAY}>{t('saints.sunday')}</option>
        <option value={THURSDAY}>{t('saints.thursday')}</option>
      </select>
    </label>
  )
}

export function DateControls({ day, today, month, onPick }) {
  const { lang, t } = useLang()
  const shift = month ? shiftCivilMonth : shiftCivilDay
  return (
    <div className="sf-date-controls">
      <div className="readings-datebar sf-datebar">
        <button type="button" className="readings-step"
                aria-label={t(month ? 'saints.previousMonth' : 'saints.previousDay')}
                onClick={() => onPick(shift(day, -1))}>
          <ChevronLeft size={20} aria-hidden="true" />
        </button>
        <h2 className="sf-date-title">{formatCivilDate(day, lang, month ? { month: 'long', year: 'numeric' } : DATE_LABEL)}</h2>
        <button type="button" className="readings-step"
                aria-label={t(month ? 'saints.nextMonth' : 'saints.nextDay')}
                onClick={() => onPick(shift(day, 1))}>
          <ChevronRight size={20} aria-hidden="true" />
        </button>
      </div>
      {!month && day !== today && (
        <button className="sf-text-button sf-jump-today" type="button" onClick={() => onPick(today)}>
          {t('saints.today')}
        </button>
      )}
    </div>
  )
}

export function CalendarGrid({ days, day, today, onPick }) {
  const { lang, t } = useLang()
  const first = `${day.slice(0, 7)}-01`
  const firstWeekday = new Date(`${first}T12:00:00Z`).getUTCDay()
  const weekdayNames = Array.from({ length: 7 }, (_, index) =>
    formatCivilDate(shiftCivilDay('2026-01-04', index), lang, { weekday: 'short' }),
  )
  return (
    <div className="sf-calendar-grid" aria-label={t('saints.calendar')} role="group">
      {weekdayNames.map((name, index) => <span key={index} className="sf-weekday">{name}</span>)}
      {Array.from({ length: firstWeekday }, (_, index) => <span key={`blank-${index}`} />)}
      {days.map(current => {
        const primary = current.occurrences.find(item => item.role === 'primary')
        const label = formatCivilDate(current.date, lang, DATE_LABEL)
        return (
          <button key={current.date} type="button" className="sf-calendar-day"
                  aria-pressed={current.date === day}
                  aria-current={current.date === today ? 'date' : undefined}
                  aria-label={primary ? `${label}, ${primary.name}` : label}
                  data-sf-focus={`day-${current.date}`}
                  onClick={() => onPick(current.date)}>
            {Number(current.date.slice(-2))}
          </button>
        )
      })}
    </div>
  )
}

function Observance({ item, href, primary }) {
  const { t } = useLang()
  const title = primary ? <strong className="sf-primary-name">{item.name}</strong> : <span>{item.name}</span>
  const rank = item.role === 'restricted' ? t('saints.limited') : calendarRank(item.rank, t)
  const content = <>{title}{rank && <small>{rank}</small>}</>
  return item.celebration_id
    ? <Link className="sf-record-link" to={href('celebrations', item.celebration_id)}
            state={{ saintsBack: true }} data-sf-focus={`observance-${item.role}-${item.position}`}>
        {content}<ChevronRight size={16} aria-hidden="true" />
      </Link>
    : <div className="sf-record-label">{content}</div>
}

export function DayObservances({ day, href }) {
  const { t } = useLang()
  return (
    <div className="sf-observances">
      <p className="readings-eyebrow">{day.season_label}</p>
      {['obligatory', 'dispensed'].includes(day.obligation) && (
        <p className="sf-obligation">{t(`saints.${day.obligation}`)}</p>
      )}
      {ROLES.map(role => {
        const items = day.occurrences.filter(item => item.role === role)
        if (!items.length) return null
        return (
          <section key={role} className={role === 'primary' ? 'sf-primary' : 'sf-section'}
                   aria-label={t(`saints.${role}`)}>
            <h3 className="sf-section-label">{t(`saints.${role}`)}</h3>
            <ul className="sf-records">
              {items.map(item => (
                <li key={item.position}><Observance item={item} href={href} primary={role === 'primary'} /></li>
              ))}
            </ul>
          </section>
        )
      })}
      {day.reading_options?.length > 0 && (
        <section className="sf-section">
          <h3>{t('saints.readingOptions')}</h3>
          <ul className="sf-text-list">
            {day.reading_options.map(item => <li key={`${item.rite}/${item.selection}`}>{item.label}</li>)}
          </ul>
        </section>
      )}
    </div>
  )
}

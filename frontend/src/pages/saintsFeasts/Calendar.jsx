import { useId, useState } from 'react'
import { BookOpen, ChevronLeft, ChevronRight, Church, Settings2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useLang } from '../../i18n/LanguageContext'
import { rankName } from '../../data/ranks'
import { SUNDAY, THURSDAY, formatCivilDate, shiftCivilDay, shiftCivilMonth } from '../../saintsFeasts'
import { EditorialLink } from './Directory'
import { calendarMonthSeasons, calendarDayColor, calendarLegendColors, calendarObligationKey } from '../../utils/saintsCalendar'

const ROLES = ['primary', 'optional', 'restricted', 'remembered']
const DATE_LABEL = { weekday: 'long', month: 'long', day: 'numeric' }


export function calendarRank(rank, t) {
  if (['weekday', 'commemoration', 'unspecified'].includes(rank)) return t(`saints.${rank}`)
  return rankName(rank, t)
}

// The reviewed December U.S. Missal confirms these ranks even though the
// sealed snapshot's optional occurrences omit their rank field.
const REVIEWED_OPTIONAL_MEMORIALS = { 'damasus-i': '12-11', 'juan-diego': '12-09' }

export function observanceRank(item, day, t) {
  if (item.role === 'restricted') return t('saints.limited')
  if (item.role === 'optional' && (item.rank === 'memorial' ||
      (!item.rank && day.slice(5) === REVIEWED_OPTIONAL_MEMORIALS[item.celebration_id]))) {
    return t('saints.optionalMemorial')
  }
  return calendarRank(item.rank, t)
}

export function ReadingsRow({ day }) {
  const { t } = useLang()
  return <EditorialLink icon={BookOpen} to={`/readings?date=${day}`} name={t('saints.massReadings')} />
}

function CalendarSettings({ profile, onProfile }) {
  const { t } = useLang()
  const [open, setOpen] = useState(false)
  const panel = useId()
  return (
    <div className="sf-settings">
      <button type="button" className="sf-icon-button" aria-label={t('saints.calendarSettings')}
              aria-expanded={open} aria-controls={panel} onClick={() => setOpen(value => !value)}>
        <Settings2 size={19} aria-hidden="true" />
      </button>
      <div id={panel} className="sf-settings-panel" hidden={!open}>
        <label className="sf-field">
          <span>{t('saints.profile')}</span>
          <select value={profile} onChange={event => onProfile(event.target.value)}>
            <option value={SUNDAY}>{t('saints.sunday')}</option>
            <option value={THURSDAY}>{t('saints.thursday')}</option>
          </select>
        </label>
        <p className="sf-muted">{t('saints.profileNote')}</p>
      </div>
    </div>
  )
}

function CalendarGrid({ days, today, day, onPick }) {
  const { t, lang } = useLang()
  const start = new Date(`${day.slice(0, 7)}-01T12:00:00Z`).getUTCDay()
  return (
    <div className="sf-calendar-grid" aria-label={t('saints.calendarTitle')} role="group">
      {Array.from({ length: 7 }, (_, index) => (
        <span className="sf-weekday" key={index}>
          {formatCivilDate(shiftCivilDay('2026-01-04', index), lang, { weekday: 'short' })}
        </span>
      ))}
      {Array.from({ length: start }, (_, index) => <span key={`blank-${index}`} />)}
      {days.map(current => {
        const primary = current.occurrences.find(item => item.role === 'primary')
        const label = formatCivilDate(current.date, lang, DATE_LABEL)
        const color = calendarDayColor(current)
        return (
          <button key={current.date} type="button" className="sf-calendar-day"
                  aria-pressed={current.date === day} aria-current={current.date === today ? 'date' : undefined}
                  aria-label={[label, primary?.name, color && t(`saints.color.${color}`)].filter(Boolean).join(', ')}
                  data-sf-focus={`day-${current.date}`} onClick={() => onPick(current.date)}>
            <span>{Number(current.date.slice(-2))}</span>
            {color && <span className={`sf-color-dot sf-color-${color}`} aria-hidden="true" />}
          </button>
        )
      })}
    </div>
  )
}

function ColorLegend({ days }) {
  const { t } = useLang()
  const used = calendarLegendColors(days)
  if (!used.length) return null
  return (
    <ul className="sf-color-legend" aria-label={t('saints.colorLegend')}>
      {used.map(color => (
        <li key={color}>
          <span className={`sf-color-dot sf-color-${color}`} aria-hidden="true" />
          <span className="sf-color-use"><span className="sf-visually-hidden">{t(`saints.color.${color}`)}: </span>{t(`saints.colorUse.${color}`)}</span>
        </li>
      ))}
    </ul>
  )
}

function Observance({ item, day, href, omitRank = false }) {
  const { t } = useLang()
  const rank = observanceRank(item, day, t)
  const title = item.role === 'primary' ? <strong className="sf-primary-name">{item.name}</strong> : <span>{item.name}</span>
  const content = <>{title}{rank && !omitRank && <small>{rank}</small>}</>
  return item.celebration_id ? (
    <Link className="sf-record-link" to={href('celebrations', item.celebration_id)} state={{ saintsBack: true }}
          data-sf-focus={`observance-${item.role}-${item.position}`}>
      {content}<ChevronRight size={16} aria-hidden="true" />
    </Link>
  ) : <div className="sf-record-label">{content}</div>
}

export function DayObservances({ day, href, featured, landing = false, showSeason = true, selected = false }) {
  const { t } = useLang()
  const obligationKey = calendarObligationKey(day)
  const obligation = obligationKey ? (
    selected ? (
      <aside className="sf-obligation-panel">
        <Church size={20} strokeWidth={1.6} aria-hidden="true" />
        <div>
          <p className="sf-obligation-title">{t(obligationKey)}</p>
          {day.obligation === 'obligatory' && <p className="sf-obligation-note">{t('saints.massObligationNote')}</p>}
        </div>
      </aside>
    ) : <p className="sf-obligation">{t(obligationKey)}</p>
  ) : null

  function renderRole(role) {
    const items = day.occurrences.filter(item => item.role === role &&
      !(role === 'optional' && featured && item.celebration_id === featured))
    if (!items.length) return null
    const singleMemorial = selected && role === 'optional' && items.length === 1 &&
      observanceRank(items[0], day.date, t) === t('saints.optionalMemorial')
    const label = t(singleMemorial ? 'saints.optionalMemorial' : `saints.${role}`)
    return (
      <section key={role} className={`sf-observance-section sf-observance-${role}`} aria-label={label}>
        {(!landing || role !== 'primary') && <h3 className="sf-section-label">{label}</h3>}
        <ul className="sf-records">
          {items.map(item => <li key={item.position}><Observance item={item} day={day.date} href={href} omitRank={singleMemorial} /></li>)}
        </ul>
      </section>
    )
  }

  return (
    <div className="sf-observances">
      {showSeason && <p className="sf-muted">{day.season_label}</p>}
      {!selected && obligation}
      {selected ? <>{renderRole('primary')}{obligation}{ROLES.slice(1).map(renderRole)}</> : ROLES.map(renderRole)}
      {day.reading_options?.length > 0 && (
        <section className="sf-section">
          <h3 className="sf-section-label">{t('saints.readingOptions')}</h3>
          <ul className="sf-text-list">
            {day.reading_options.map(item => <li key={`${item.rite}/${item.selection}`}>{item.label}</li>)}
          </ul>
        </section>
      )}
    </div>
  )
}

function SelectedDay({ day, href }) {
  const { lang } = useLang()
  return (
    <section className="sf-day-selection" aria-labelledby="sf-selected-day">
      <div className="sf-day-context">
        <h2 id="sf-selected-day" className="sf-date-label">
          <time dateTime={day.date}>{formatCivilDate(day.date, lang, DATE_LABEL)}</time>
        </h2>
        {day.season_label && <span className="sf-day-season">{day.season_label}</span>}
      </div>
      <DayObservances day={day} href={href} showSeason={false} selected />
      <ReadingsRow day={day.date} />
    </section>
  )
}

export function CalendarView({ data, pending, today, day, profile, href, onPick, onProfile }) {
  const { t, lang } = useLang()
  const shown = data?.days.find(value => value.date === day)
  const seasons = calendarMonthSeasons(data?.days)
  // Never paint an empty calendar grid or a date with the wrong month data.
  if (pending && !data) return <p className="sf-landing-loading" role="status">{t('common.loading')}</p>
  return (
    <>
      <div className="sf-calendar-controls">
        <button type="button" className="sf-icon-button" aria-label={t('saints.previousMonth')}
                onClick={() => onPick(shiftCivilMonth(day, -1))}><ChevronLeft size={20} aria-hidden="true" /></button>
        <h2 className="sf-month-label">{formatCivilDate(day, lang, { month: 'long', year: 'numeric' })}</h2>
        <button type="button" className="sf-icon-button" aria-label={t('saints.nextMonth')}
                onClick={() => onPick(shiftCivilMonth(day, 1))}><ChevronRight size={20} aria-hidden="true" /></button>
      </div>
      <div className="sf-calendar-tools">
        <span className="sf-month-seasons">{seasons.join(' · ')}</span>
        <button className="sf-today-control" type="button" disabled={day === today}
                onClick={() => onPick(today)}>{t('saints.todayControl')}</button>
        <CalendarSettings profile={profile} onProfile={onProfile} />
      </div>
      {data && <>
        <CalendarGrid days={data.days} today={today} day={day} onPick={onPick} />
        <ColorLegend days={data.days} />
      </>}
      {shown && <SelectedDay day={shown} href={href} />}
    </>
  )
}

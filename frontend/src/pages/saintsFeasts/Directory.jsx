import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { useLang } from '../../i18n/LanguageContext'
import { calendarRank, ProfileSelect } from './Calendar'

export const KINDS = {
  identity: ['angel', 'angel_collective', 'blessed', 'divine_mystery', 'divine_person', 'saint', 'saint_group'],
  celebration: ['angel_celebration', 'blessed', 'christ_or_mystery', 'civic_or_prayer_day', 'individual_saint',
    'liturgical_day', 'marian_celebration', 'other_observance', 'saint_group', 'saint_related_celebration'],
}
export const RANKS = ['solemnity', 'feast', 'memorial', 'commemoration', 'sunday', 'weekday', 'unspecified']
export const ROLES = ['primary', 'optional', 'restricted', 'remembered']

export function DirectoryFilters({ filters, profile, change, clear }) {
  const { t } = useLang()
  const { q, scope, kind, date, rank, role, patronage } = filters
  return (
    <div className="sf-panel sf-filters">
      <label className="sf-field">
        <span>{t('saints.search')}</span>
        <span className="sf-search-input">
          <Search size={17} aria-hidden="true" />
          <input type="search" value={q} maxLength={120} placeholder={t('saints.searchPlaceholder')}
                 onChange={event => change({ q: event.target.value })} />
        </span>
      </label>
      <fieldset className="sf-search-scope">
        <legend className="sf-field">{t('saints.scope')}</legend>
        <div className="sf-choices">
          {['all', 'identity', 'celebration'].map(value => (
            <button key={value} type="button" className="sf-choice" aria-pressed={scope === value}
                    onClick={() => {
                      if (value !== scope) change({ scope: value, kind: '', filterDate: '', rank: '', role: '', patronage: '' })
                    }}>
              {t(`saints.${value}`)}
            </button>
          ))}
        </div>
      </fieldset>
      {scope !== 'all' && (
        <details className="sf-filter-details" open={Boolean(kind || date || rank || role || patronage) || undefined}>
          <summary>{t('saints.filters')}</summary>
          <div className="sf-filter-grid">
            <label className="sf-field">
              <span>{t('saints.kind')}</span>
              <select value={kind} onChange={event => change({ kind: event.target.value })}>
                <option value="">{t('saints.anyKind')}</option>
                {KINDS[scope].map(value => <option key={value} value={value}>{t(`saints.kind.${value}`)}</option>)}
              </select>
            </label>
            {scope === 'identity' ? (
              <label className="sf-field">
                <span>{t('saints.patronage')}</span>
                <input type="search" value={patronage} maxLength={120}
                       onChange={event => change({ patronage: event.target.value })} />
              </label>
            ) : (
              <>
                <label className="sf-field">
                  <span>{t('saints.date')}</span>
                  <input type="date" value={date} onChange={event => change({ filterDate: event.target.value })} />
                </label>
                <label className="sf-field">
                  <span>{t('saints.rank')}</span>
                  <select value={rank} onChange={event => change({ rank: event.target.value })}>
                    <option value="">{t('saints.anyRank')}</option>
                    {RANKS.map(value => <option key={value} value={value}>{calendarRank(value, t)}</option>)}
                  </select>
                </label>
                <label className="sf-field">
                  <span>{t('saints.role')}</span>
                  <select value={role} onChange={event => change({ role: event.target.value })}>
                    <option value="">{t('saints.anyRole')}</option>
                    {ROLES.map(value => <option key={value} value={value}>{t(`saints.${value}`)}</option>)}
                  </select>
                </label>
                <ProfileSelect profile={profile} onChange={value => change({ profile: value })} />
              </>
            )}
            <button className="sf-text-button" type="button" onClick={clear}>{t('saints.clearFilters')}</button>
          </div>
        </details>
      )}
    </div>
  )
}

export function RecordList({ items, href }) {
  const { t } = useLang()
  return (
    <ul className="sf-records">
      {items.map((item, index) => {
        const kinds = KINDS[item.type]
        const label = kinds?.includes(item.kind) ? t(`saints.kind.${item.kind}`) : ''
        return (
          <li key={`${item.type}-${item.id}-${item.role ?? index}`}>
            <Link className="sf-record-link" to={href(
              item.type === 'identity' ? 'identities' : 'celebrations', item.id,
            )} state={{ saintsBack: true }} data-sf-focus={`record-${item.type}-${item.id}`}>
              <span>{item.name}</span>
              {label && <small>{label}</small>}
              <ChevronRight size={16} aria-hidden="true" />
            </Link>
          </li>
        )
      })}
    </ul>
  )
}

export function Results({ data, offset, token, limit, onPage, href }) {
  const { t } = useLang()
  if (data.items.length === 0 && offset === 0) return <p role="status">{t('saints.empty')}</p>
  return (
    <>
      {data.items.length > 0 && (
        <p className="sf-result-count" role="status" tabIndex={-1} data-sf-results>{t('saints.results', {
          first: offset + 1, last: offset + data.items.length, total: data.total,
        })}</p>
      )}
      <RecordList items={data.items} href={href} />
      {(offset > 0 || data.next_offset != null) && (
        <div className="sf-pagination">
          <button className="sf-icon-button" type="button" disabled={offset === 0}
                  aria-label={t('saints.previousPage')}
                  onClick={() => onPage(Math.max(0, offset - limit), token)}>
            <ChevronLeft size={20} aria-hidden="true" />
          </button>
          <button className="sf-icon-button" type="button" disabled={data.next_offset == null}
                  aria-label={t('saints.nextPage')}
                  onClick={() => onPage(data.next_offset, data.page_token)}>
            <ChevronRight size={20} aria-hidden="true" />
          </button>
        </div>
      )}
    </>
  )
}

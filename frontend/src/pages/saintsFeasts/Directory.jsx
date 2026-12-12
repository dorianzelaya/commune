import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Church, Cross, Flower2, Search, UsersRound } from 'lucide-react'
import { useLang } from '../../i18n/LanguageContext'

export const CATEGORIES = ['saints', 'lord', 'marian', 'other']
const ICONS = { saints: UsersRound, lord: Cross, marian: Flower2, other: Church }
const HONORIFICS = /^(?:(?:saint|st\.?|san|santa|santo|blessed|beato|beata)\s+)+/i

export function EditorialLink({ to, name, note, icon: Icon, focus, id, state = { saintsBack: true }, external = false }) {
  const content = <>
    {Icon && <Icon size={20} className="sf-editorial-icon" aria-hidden="true" />}
    <span>
      <strong>{name}</strong>
      {note && <small>{note}</small>}
    </span>
    <ChevronRight size={16} className="sf-editorial-chevron" aria-hidden="true" />
  </>
  if (external) return <a className="sf-editorial-link" href={to}>{content}</a>
  return (
    <Link className="sf-editorial-link" id={id} to={to} state={state} data-sf-focus={focus}>{content}</Link>
  )
}

export function RecordList({ items, href }) {
  return (
    <ul className="sf-editorial-list">
      {items.map(item => {
        const path = item.type === 'identity' ? 'identities' : 'celebrations'
        const key = `${path}-${item.id}`
        return <li key={key}><EditorialLink to={href(path, item.id)} name={item.name} focus={key} /></li>
      })}
    </ul>
  )
}

function AlphabeticalIndex({ items, href }) {
  const { lang } = useLang()
  const collator = new Intl.Collator(lang, { sensitivity: 'base' })
  const name = item => item.name.replace(HONORIFICS, '')
  const sorted = [...items].sort((a, b) => collator.compare(name(a), name(b)))
  const groups = new Map()
  for (const item of sorted) {
    const initial = name(item).charAt(0).toLocaleUpperCase(lang)
    const letter = lang === 'es' && initial === 'Ñ' ? initial : initial.normalize('NFD').replace(/\p{Mark}/gu, '')
    if (!groups.has(letter)) groups.set(letter, [])
    groups.get(letter).push(item)
  }
  return [...groups].map(([letter, entries]) => (
    <section className="sf-index-group" key={letter}>
      <h2 className="learn-section-title">{letter}</h2>
      <RecordList items={entries} href={href} />
    </section>
  ))
}

export function Results({ data, offset, token, limit, onPage, href, alphabetical = false }) {
  const { t } = useLang()
  if (data.items.length === 0 && offset === 0) return <p role="status" className="sf-muted">{t('saints.empty')}</p>
  return (
    <>
      <div tabIndex={-1} data-sf-results>
        {alphabetical ? <AlphabeticalIndex items={data.items} href={href} /> : <RecordList items={data.items} href={href} />}
      </div>
      {(offset > 0 || data.next_offset != null) && (
        <div className="sf-pagination">
          <button className="sf-icon-button" type="button" disabled={offset === 0}
                  aria-label={t('saints.previousPage')} onClick={() => onPage(Math.max(0, offset - limit), token)}>
            <ChevronLeft size={20} aria-hidden="true" />
          </button>
          <button className="sf-icon-button" type="button" disabled={data.next_offset == null}
                  aria-label={t('saints.nextPage')} onClick={() => onPage(data.next_offset, data.page_token)}>
            <ChevronRight size={20} aria-hidden="true" />
          </button>
        </div>
      )}
    </>
  )
}

export function DirectoryView({ data, category, search, onSearch, href, paging }) {
  const { t } = useLang()
  return (
    <>
      {!category && (
        <label className="sf-search">
          <Search size={17} aria-hidden="true" />
          <input type="search" aria-label={t('saints.search')} placeholder={t('saints.search')}
                 value={search} maxLength={120} onChange={event => onSearch(event.target.value)} />
        </label>
      )}
      {!category && !search.trim() ? (
        <nav className="sf-destinations" aria-label={t('saints.directoryTitle')}>
          {CATEGORIES.map(key => (
            <EditorialLink key={key} to={href('directory', key)} name={t(`saints.category.${key}`)}
                           note={t(`saints.category.${key}.description`)} icon={ICONS[key]} focus={`category-${key}`} />
          ))}
        </nav>
      ) : data && <Results data={data} href={href} {...paging} alphabetical={Boolean(category)} />}
    </>
  )
}

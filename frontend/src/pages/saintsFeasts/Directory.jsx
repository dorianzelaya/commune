import { useRef } from 'react'
import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Church, Cross, Flower2, Search, UsersRound } from 'lucide-react'
import { useLang } from '../../i18n/LanguageContext'
import { directoryGroups } from '../../utils/saintsDirectory'

export const CATEGORIES = ['saints', 'lord', 'marian', 'other']
const ICONS = { saints: UsersRound, lord: Cross, marian: Flower2, other: Church }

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
        return <li key={key}><EditorialLink to={href(path, item.id)} name={item.name} note={item.subtitle} focus={key} /></li>
      })}
    </ul>
  )
}

function AlphabeticalIndex({ groups, href }) {
  return groups.map(([letter, entries]) => (
    <section className="sf-index-group" key={letter}>
      <h2 className="learn-section-title" id={`sf-letter-${letter}`} tabIndex={-1}
          data-sf-focus={`letter-${letter}`}>{letter}</h2>
      <RecordList items={entries} href={href} />
    </section>
  ))
}

export function Results({ data, offset, token, limit, onPage, href, alphabetical = false }) {
  const { t, lang } = useLang()
  if (data.items.length === 0 && offset === 0) return <p role="status" className="sf-muted">{t('saints.empty')}</p>
  return (
    <>
      <div tabIndex={-1} data-sf-results>
        {alphabetical ? <AlphabeticalIndex groups={directoryGroups(data.items, lang)} href={href} /> : <RecordList items={data.items} href={href} />}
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

export function DirectoryView({ data, category, search, onSearch, href }) {
  const { t, lang } = useLang()
  const controls = useRef(null)
  const groups = category && data ? directoryGroups(data.items, lang) : []
  const available = new Set(groups.map(([letter]) => letter))
  const letters = Array.from(lang === 'es' ? 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ' : 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')
  if (available.has('#')) letters.push('#')

  function jump(letter) {
    const heading = document.getElementById(`sf-letter-${letter}`)
    const scroller = controls.current?.closest('.sf-content')
    if (!heading || !scroller) return
    const top = scroller.scrollTop + heading.getBoundingClientRect().top -
      scroller.getBoundingClientRect().top - controls.current.getBoundingClientRect().height - 12
    scroller.scrollTo({ top: Math.max(0, top) })
    heading.focus({ preventScroll: true })
  }

  const searchLabel = category ? t(`saints.searchCategory.${category}`) : t('saints.search')
  const showCategories = !category && !search.trim()
  return (
    <>
      <div className={category ? 'sf-index-controls' : undefined} ref={controls}>
        <label className="sf-search">
          <Search size={17} aria-hidden="true" />
          <input type="search" aria-label={searchLabel} placeholder={searchLabel}
                 value={search} maxLength={120} onChange={event => onSearch(event.target.value)} />
        </label>
        {category && (
          <nav className="sf-letter-nav" aria-label={t('saints.jumpToLetter')}>
            {letters.map(letter => (
              <button type="button" key={letter} disabled={!available.has(letter)}
                      aria-label={`${t('saints.jumpToLetter')}: ${letter}`}
                      onClick={() => jump(letter)}>{letter}</button>
            ))}
          </nav>
        )}
      </div>
      {showCategories ? (
        <nav className="sf-destinations" aria-label={t('saints.directoryTitle')}>
          {CATEGORIES.map(key => (
            <EditorialLink key={key} to={href('directory', key)} name={t(`saints.category.${key}`)}
                           note={t(`saints.category.${key}.description`)} icon={ICONS[key]} focus={`category-${key}`} />
          ))}
        </nav>
      ) : data && (data.items.length ? (
        <div data-sf-results tabIndex={-1}>
          {category ? <AlphabeticalIndex groups={groups} href={href} /> : <RecordList items={data.items} href={href} />}
        </div>
      ) : <p role="status" className="sf-muted">{t('saints.empty')}</p>)}
    </>
  )
}

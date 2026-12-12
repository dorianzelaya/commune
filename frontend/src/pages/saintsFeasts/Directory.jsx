import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Church, Cross, Flower2, UsersRound } from 'lucide-react'
import { useLang } from '../../i18n/LanguageContext'
import { directoryGroups } from '../../utils/saintsDirectory'
import AlphabetRail from '../../components/AlphabetRail'
import ReferenceSearch from '../../components/ReferenceSearch'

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
  if (external) return <a className="sf-editorial-link" href={to} target="_blank" rel="noopener noreferrer">{content}</a>
  return (
    <Link className="sf-editorial-link" id={id} to={to} state={state} data-sf-focus={focus}>{content}</Link>
  )
}

export function RecordList({ items, href }) {
  const { t } = useLang()
  return (
    <ul className="sf-editorial-list">
      {items.map(item => {
        const path = item.type === 'identity' ? 'identities' : 'celebrations'
        const key = `${path}-${item.id}`
        const secondary = item.type === 'celebration' && (item.kind === 'saint_related_celebration' || item.primary_biographies?.length > 0)
        const note = secondary ? [t('saints.celebrationArticle'), item.subtitle].filter(Boolean).join(' · ') : item.subtitle
        return <li key={key}><EditorialLink to={href(path, item.id)} name={item.name} note={note} focus={key} /></li>
      })}
    </ul>
  )
}

function AlphabeticalIndex({ groups, href }) {
  return groups.map(([letter, entries]) => (
    <section className="sf-index-group glossary-letter-group" key={letter} data-index-letter={letter}>
      <h2 className="glossary-letter" id={`sf-letter-${letter}`} tabIndex={-1}
          data-sf-focus={`letter-${letter}`}>
        <span className="glossary-letter-mark">{letter}</span>
        <span className="glossary-letter-rule" aria-hidden="true" />
      </h2>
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

// The rail is rendered beside the scrollport, just like the Glossary.
export function DirectoryRail({ data, category, search }) {
  const { t, lang } = useLang()
  if (!category || search.trim() || !data?.items.length) return null
  const present = new Set(directoryGroups(data.items, lang).map(([letter]) => letter))
  const alphabet = Array.from(lang === 'es' ? 'ABCDEFGHIJKLMNÑOPQRSTUVWXYZ' : 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')
  if (present.has('#')) alphabet.push('#')
  return <AlphabetRail alphabet={alphabet} present={present} label={t('saints.jumpToLetter')} />
}

export function DirectoryView({ data, pending, category, search, onSearch, href }) {
  const { t, lang } = useLang()
  const groups = category && data ? directoryGroups(data.items, lang) : []
  const searchLabel = category ? t(`saints.searchCategory.${category}`) : t('saints.search')
  const showCategories = !category && !search.trim()
  return (
    <>
      <ReferenceSearch value={search} onChange={onSearch} label={searchLabel} maxLength={120} />
      {showCategories ? (
        <nav className="sf-destinations" aria-label={t('saints.directoryTitle')}>
          {CATEGORIES.map(key => (
            <EditorialLink key={key} to={href('directory', key)} name={t(`saints.category.${key}`)}
                           note={t(`saints.category.${key}.description`)} icon={ICONS[key]} focus={`category-${key}`} />
          ))}
        </nav>
      ) : pending ? <p role="status" className="sf-muted">{t('common.loading')}</p> : data && (data.items.length ? (
        <div data-sf-results tabIndex={-1}>
          {category && !search.trim() ? <AlphabeticalIndex groups={groups} href={href} /> : <RecordList items={data.items} href={href} />}
        </div>
      ) : <p role="status" className="sf-muted">{t('saints.empty')}</p>)}
    </>
  )
}

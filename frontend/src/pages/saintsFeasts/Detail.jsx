import { Link } from 'react-router-dom'
import { BIBLE_BOOKS, getBookBySlug } from '../../data/bible'
import { useLang } from '../../i18n/LanguageContext'
import { RecordList, Results } from './Directory'

function sourceUrl(value) {
  try {
    const parsed = new URL(value)
    return ['https:', 'http:'].includes(parsed.protocol) ? parsed.href : null
  } catch {
    return null
  }
}

function localAsset(value) {
  if (typeof value !== 'string' || !value.startsWith('/')) return null
  try {
    const parsed = new URL(value, window.location.origin)
    return parsed.origin === window.location.origin ? parsed.href : null
  } catch {
    return null
  }
}

function ListSection({ label, items, href }) {
  if (!items?.length) return null
  return (
    <section className="sf-section">
      <h2>{label}</h2>
      <RecordList items={items} href={href} />
    </section>
  )
}

function Artwork({ artwork }) {
  const { t } = useLang()
  const url = artwork?.state === 'approved_asset' ? localAsset(artwork.url) : null
  if (!url) return null
  const license = sourceUrl(artwork.license_url)
  const source = sourceUrl(artwork.source_url)
  return (
    <figure className="sf-artwork">
      <img src={url} alt={artwork.caption} loading="lazy"
           onError={event => { event.currentTarget.hidden = true }} />
      <figcaption>
        <span>{artwork.credit}</span>
        {license && <a href={license}>{t('saints.license')}</a>}
        {source && <a href={source}>{t('saints.artworkSource')}</a>}
      </figcaption>
    </figure>
  )
}

function Scripture({ links, returnTo }) {
  const { t } = useLang()
  if (!links.length) return null
  return (
    <section className="sf-section">
      <h2>{t('saints.scripture')}</h2>
      <ul className="sf-text-list">
        {links.map((item, index) => {
          const book = getBookBySlug(item.book)
          const [chapter, verse] = item.shared_addresses?.[0] ?? []
          const anchor = `scripture-${index}`
          const contiguous = item.shared_addresses?.every(([ch, v], i) => ch === chapter && v === verse + i)
          const preview = book && Number.isInteger(chapter) && Number.isInteger(verse) ? {
            slug: book.slug, chapter, verse, land: true,
            testament: BIBLE_BOOKS.OT.some(entry => entry.slug === book.slug) ? 'OT' : 'NT',
            verseEnd: contiguous ? item.shared_addresses.at(-1)[1] : verse,
          } : null
          return (
            <li key={anchor}>
              {preview ? <Link id={anchor} to="/bible"
                               state={{ preview, returnTo: `${returnTo}#${anchor}` }}>{item.reference}</Link>
                : item.reference}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

export function CelebrationDetail({ data, href, returnTo }) {
  const { t } = useLang()
  return (
    <article className="sf-detail">
      <h1>{data.name}</h1>
      <p className="sf-muted">{data.subtitle}</p>
      <Artwork artwork={data.artwork} />
      {['overview', 'significance', 'reflection'].map(field => (
        <section className="sf-section" key={field}>
          <h2>{t(`saints.${field}`)}</h2>
          <p className="sf-prose">{data[field]}</p>
        </section>
      ))}
      <ListSection label={t('saints.subjects')} items={data.subjects} href={href} />
      <Scripture links={data.scripture} returnTo={returnTo} />
      {data.sources.length > 0 && (
        <section className="sf-section">
          <h2>{t('saints.sources')}</h2>
          <ul className="sf-text-list">
            {data.sources.map(({ title, url }, index) => (
              <li key={`${title}-${index}`}>{sourceUrl(url) ? <a href={sourceUrl(url)}>{title}</a> : title}</li>
            ))}
          </ul>
        </section>
      )}
    </article>
  )
}

export function IdentityDetail({ data, href }) {
  const { t } = useLang()
  return (
    <article className="sf-detail">
      <h1>{data.name}</h1>
      {data.biography ? (
        <Link className="sf-text-button" to={href('celebrations', data.biography.id)}
              state={{ saintsBack: true }} data-sf-focus="biography">{t('saints.biography')}</Link>
      ) : <p className="sf-muted">{t('saints.identityOnly')}</p>}
      {data.group_member_count > 0 && (
        <section className="sf-section">
          <h2>{t('saints.members')}</h2>
          <Link to={href('identities', data.id, true)} state={{ saintsBack: true }}
                data-sf-focus="members">{t('saints.viewMembers')}</Link>
        </section>
      )}
      <ListSection label={t('saints.related')} items={data.celebrations} href={href} />
      <ListSection label={t('saints.groups')} items={data.member_of} href={href} />
      {data.patronages.length > 0 && (
        <section className="sf-section">
          <h2>{t('saints.patronage')}</h2>
          <ul className="sf-text-list">
            {data.patronages.map(({ name, source_celebration_id }, index) => (
              <li key={`${source_celebration_id}-${index}`}>
                <Link to={href('celebrations', source_celebration_id)} state={{ saintsBack: true }}>{name}</Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  )
}

export function Members({ data, paging, href }) {
  const { t } = useLang()
  return (
    <section className="sf-detail">
      <h1>{data.group.name}</h1>
      <h2>{t('saints.members')}</h2>
      <Results data={data} href={href} {...paging} />
    </section>
  )
}

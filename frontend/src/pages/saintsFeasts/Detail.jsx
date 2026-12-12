import { BookOpen, ChevronDown } from 'lucide-react'
import { BIBLE_BOOKS, getBookBySlug } from '../../data/bible'
import { POPES_TOPIC } from '../../data/popes'
import { findPrayer } from '../../data/prayerIndex'
import { useLang } from '../../i18n/LanguageContext'
import { formatCivilDate } from '../../saintsFeasts'
import { ReadingsRow, observanceRank } from './Calendar'
import { EditorialLink, RecordList, Results } from './Directory'

const JESUS = 'divine_person:jesus'
const PAPAL_KEYS = { 'damasus-i': 'Damasus I' }
const DECEMBER_RELEASE = 'f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d'

function sourceUrl(value) {
  try {
    const parsed = new URL(value)
    return ['https:', 'http:'].includes(parsed.protocol) ? parsed.href : null
  } catch {
    return null
  }
}

function localAsset(value) {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//')) return null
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
    <section className="sf-section sf-navigation-section">
      <h2 className="sf-section-label">{label}</h2>
      <RecordList items={items} href={href} />
    </section>
  )
}

export function Artwork({ artwork }) {
  const { t } = useLang()
  const url = artwork?.state === 'approved_asset' ? localAsset(artwork.url) : null
  if (!url) return null
  const license = sourceUrl(artwork.license_url)
  const source = sourceUrl(artwork.source_url)
  return (
    <figure className="sf-artwork">
      <img src={url} alt={artwork.caption} onError={event => { event.currentTarget.closest('figure').hidden = true }} />
      <figcaption>
        <span>{artwork.credit}</span>
        {license && <a href={license}>{t('saints.license')}</a>}
        {source && <a href={source}>{t('saints.artworkSource')}</a>}
      </figcaption>
    </figure>
  )
}

function biblePreviews(item) {
  const book = getBookBySlug(item.book)
  if (!book) return []
  const testament = BIBLE_BOOKS.OT.some(entry => entry.slug === book.slug) ? 'OT' : 'NT'
  const previews = []
  for (const [chapter, verse] of item.shared_addresses ?? []) {
    const previous = previews.at(-1)
    if (previous?.chapter === chapter && previous.verseEnd === verse - 1) previous.verseEnd = verse
    else previews.push({ slug: book.slug, chapter, verse, verseEnd: verse, land: true, testament })
  }
  return previews
}

function Scripture({ links, returnTo }) {
  const { t } = useLang()
  if (!links?.length) return null
  return (
    <section className="sf-section sf-navigation-section">
      <h2 className="sf-section-label">{t('saints.scripture')}</h2>
      <ul className="sf-text-list">
        {links.map((item, index) => {
          const previews = biblePreviews(item)
          return (
            <li key={index}>
              {previews.length !== 1 && <p>{item.reference}</p>}
              {previews.map((preview, part) => {
                const anchor = `scripture-${index}${part ? '-' + part : ''}`
                return <EditorialLink key={anchor} id={anchor} to="/bible" icon={BookOpen}
                                      state={{ preview, returnTo: `${returnTo}#${anchor}` }}
                                      name={previews.length === 1 ? item.reference : t('saints.scripturePart', { number: part + 1 })} />
              })}
            </li>
          )
        })}
      </ul>
    </section>
  )
}

function RelatedLearn({ papalKey, jesus }) {
  const { t } = useLang()
  const pope = papalKey && POPES_TOPIC.parables.flatMap(group => group.items).find(item => item.key === papalKey)
  if (!pope && !jesus) return null
  return (
    <section className="sf-section sf-navigation-section">
      <h2 className="sf-section-label">{t('saints.relatedLearn')}</h2>
      {pope && <EditorialLink to="/learn?topic=popes" name={t('saints.papacy')} state={{ openPope: pope.num }} />}
      {jesus && <EditorialLink to="/learn?topic=life-of-jesus" name={t('saints.jesusLife')} />}
    </section>
  )
}

export function CelebrationDetail({ data, day, href, returnTo }) {
  const { t, lang } = useLang()
  const observance = data.observances?.find(entry => entry.date === day) ?? data.observances?.[0]
  const rank = observance && (observanceRank({ ...observance, celebration_id: data.id }, observance.date, t) ||
    (observance.role === 'optional' ? t('saints.optionalSingle') : ''))
  const biography = ['individual_saint', 'blessed'].includes(data.kind)
  const papalKey = data.papacy_record_key ?? PAPAL_KEYS[data.id]
  // The published Damasus biography gives the year of death. The draft does
  // not supply a structured birth date for this record.
  const dates = data.life_dates ?? (data.meta.release_id === DECEMBER_RELEASE && data.id === 'damasus-i' ? { death: '384' } : null)
  const prayers = [...new Set(data.prayer_ids ?? [])].map(id => findPrayer(id, lang)).filter(prayer => prayer?.text)
  return (
    <article className="sf-detail">
      <Artwork artwork={data.artwork} />
      {data.subtitle && <p className="sf-designation">{data.subtitle}</p>}
      {dates && (dates.birth || dates.death) && <p className="sf-muted sf-profile-observance">
        {[dates.birth && t('saints.born', { date: dates.birth }), dates.death && t('saints.died', { date: dates.death })]
          .filter(Boolean).join(' · ')}
      </p>}
      {observance && (
        <p className="sf-muted sf-profile-observance">
          <time dateTime={observance.date}>{formatCivilDate(observance.date, lang, { month: 'long', day: 'numeric' })}</time>
          {rank && <> · {rank}</>}
        </p>
      )}
      {['overview', 'significance', 'reflection'].map(field => data[field] && (
        <section className={`sf-section${field === 'reflection' ? ' sf-reflection' : ''}`} key={field}>
          <h2 className="sf-section-label">{t(field === 'overview' && biography ? 'saints.life' : `saints.${field}`)}</h2>
          <p className="sf-prose">{data[field]}</p>
        </section>
      ))}
      <Scripture links={data.scripture} returnTo={returnTo} />
      {(data.patronages?.length > 0) && (
        <section className="sf-section">
          <h2 className="sf-section-label">{t('saints.patronages')}</h2>
          <ul className="sf-text-list">{data.patronages.map(item => <li key={item.name}>{item.name}</li>)}</ul>
        </section>
      )}
      {prayers.length > 0 && <section className="sf-section sf-navigation-section">
        <h2 className="sf-section-label">{t('saints.relatedPrayers')}</h2>
        {prayers.map(prayer => <EditorialLink key={prayer.id} to="/prayers" name={prayer.name}
                                             state={{ openPrayerId: prayer.id, returnTo }} />)}
      </section>}
      <ListSection label={t('saints.relatedPeople')} items={data.related_people} href={href} />
      <ListSection label={t('saints.related')} items={data.related_celebrations} href={href} />
      <RelatedLearn papalKey={papalKey} jesus={data.subjects.some(subject => subject.id === JESUS)} />
      {observance && (
        <section className="sf-section sf-navigation-section">
          <h2 className="sf-section-label">{t('saints.liturgy')}</h2>
          <ReadingsRow day={observance.date} />
        </section>
      )}
      {data.sources?.length > 0 && (
        <details className="sf-references">
          <summary>{t('saints.sources')}<ChevronDown size={16} aria-hidden="true" /></summary>
          <ul className="sf-editorial-list">
            {data.sources.map(({ title, url }, index) => {
              const link = sourceUrl(url)
              return <li key={index}>{link ? <EditorialLink to={link} name={title} external /> : <p className="sf-unlinked-source">{title}</p>}</li>
            })}
          </ul>
        </details>
      )}
    </article>
  )
}

export function IdentityDetail({ data, href }) {
  const { t } = useLang()
  const hasLinks = data.celebrations.length || data.member_of.length || data.group_member_count || data.patronages.length || data.id === JESUS
  return (
    <article className="sf-detail">
      {!hasLinks && (
        <div className="sf-feedback">
          <p>{t('saints.notFound')}</p>
          <EditorialLink to={href('directory')} name={t('saints.directoryTitle')} />
        </div>
      )}
      <ListSection label={t('saints.related')} items={data.celebrations} href={href} />
      <ListSection label={t('saints.groups')} items={data.member_of} href={href} />
      {data.group_member_count > 0 && (
        <EditorialLink to={href('identities', data.id, true)} name={t('saints.viewMembers')} focus="members" />
      )}
      {data.patronages.length > 0 && (
        <section className="sf-section">
          <h2 className="sf-section-label">{t('saints.patronages')}</h2>
          <ul className="sf-text-list">
            {data.patronages.map(({ name, source_celebration_id }, index) => (
              <li key={index}><EditorialLink to={href('celebrations', source_celebration_id)} name={name} /></li>
            ))}
          </ul>
        </section>
      )}
      <RelatedLearn papalKey={data.papacy_record_key} jesus={data.id === JESUS} />
    </article>
  )
}

export function Members({ data, paging, href }) {
  const { t } = useLang()
  return (
    <section className="sf-detail">
      <h2 className="sf-section-label">{t('saints.members')}</h2>
      <Results data={data} href={href} {...paging} />
    </section>
  )
}

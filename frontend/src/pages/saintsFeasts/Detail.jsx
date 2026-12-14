import { BookOpen, ChevronDown, ChevronRight, Cross } from 'lucide-react'
import { Link } from 'react-router-dom'
import { profileCalendarHref, profileObservance, profileIsSaint, profileParagraphs } from '../../utils/saintsProfile'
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
      <ProfileHeading>{label}</ProfileHeading>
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
      <img src={url} alt={artwork.caption} width={artwork.width} height={artwork.height} onError={event => { event.currentTarget.closest('figure').hidden = true }} />
      <figcaption>
        <details className="sf-artwork-attribution">
          <summary className="sf-artwork-credit">
            <span>{artwork.display_credit || (artwork.show_caption && artwork.caption) || t('saints.artworkDetails')}{artwork.contextual && <span className="sf-artwork-context"> · {t('saints.contextualArtwork')}</span>}</span>
            <ChevronDown size={12} aria-hidden="true" />
          </summary>
          <div className="sf-artwork-attribution-body">
            {artwork.show_caption && artwork.caption && <p className="sf-artwork-caption">{artwork.caption}</p>}
            {artwork.credit && <p>{artwork.credit}</p>}
            <div className="sf-artwork-links">
              {license && <a href={license} target="_blank" rel="noopener noreferrer">{t('saints.license')}</a>}
              {source && <a href={source} target="_blank" rel="noopener noreferrer">{t('saints.artworkSource')}</a>}
            </div>
          </div>
        </details>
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
      <ProfileHeading>{t('saints.scripture')}</ProfileHeading>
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
      <ProfileHeading>{t('saints.relatedLearn')}</ProfileHeading>
      {pope && <EditorialLink to="/learn?topic=popes" name={t('saints.papacy')} state={{ openPope: pope.num }} />}
      {jesus && <EditorialLink to="/learn?topic=life-of-jesus" name={t('saints.jesusLife')} />}
    </section>
  )
}

function ProfileHeading({ children }) {
  return (
    <h2 className="sf-profile-heading">
      <span className="learn-section-title">{children}</span>
      <span className="learn-section-rule" aria-hidden="true" />
    </h2>
  )
}

function ProfileFrontispiece({ data, dates, observance, rank, href }) {
  const { t, lang } = useLang()
  const dateLabel = t(profileIsSaint(data.kind) ? 'saints.feastDay' : 'saints.liturgicalDate')
  return (
    <>
      <div className="sf-profile-frontispiece">
        <h1 className="sf-profile-name">{data.name}</h1>
        {data.subtitle && <p className="sf-designation">{data.subtitle}</p>}
        <Cross className="sf-profile-cross" size={25} strokeWidth={1.35} aria-hidden="true" />
        <Artwork key={data.id} artwork={data.prepared_artwork} />
        <svg className="sf-feature-ornament" viewBox="0 0 144 12" aria-hidden="true">
          <path d="M2 6 H61 M83 6 H142" fill="none" stroke="currentColor" strokeWidth=".7" />
          <path d="M72 2 L76 6 L72 10 L68 6 Z" fill="currentColor" />
        </svg>
      </div>
      {(observance || dates?.birth || dates?.death) && (
        <div className="sf-profile-facts">
          {observance && (
            <Link to={profileCalendarHref(href('calendar'), observance.date)}
                  state={{ saintsBack: true }} data-sf-focus="profile-calendar"
                  className="sf-profile-fact sf-profile-date-link"
                  aria-label={`${dateLabel}, ${formatCivilDate(observance.date, lang, { month: 'long', day: 'numeric' })}, ${t('saints.calendarTitle')}`}>
              <span className="sf-section-label">{dateLabel}</span>
              <span className="sf-profile-fact-value">
                <time dateTime={observance.date}>{formatCivilDate(observance.date, lang, { month: 'long', day: 'numeric' })}</time>
                <ChevronRight size={14} aria-hidden="true" />
              </span>
              {rank && <small>{rank}</small>}
            </Link>
          )}
          {dates?.birth && <div className="sf-profile-fact">
            <span className="sf-section-label">{t('saints.birthLabel')}</span>
            <span className="sf-profile-fact-value">{dates.birth}</span>
          </div>}
          {dates?.death && <div className="sf-profile-fact">
            <span className="sf-section-label">{t('saints.deathLabel')}</span>
            <span className="sf-profile-fact-value">{dates.death}</span>
          </div>}
        </div>
      )}
    </>
  )
}

export function CelebrationDetail({ data, day, href, returnTo }) {
  const { t, lang } = useLang()
  const observance = profileObservance(data.observances, day)
  const rank = observance && (observanceRank({ ...observance, celebration_id: data.id }, observance.date, t) ||
    (observance.role === 'optional' ? t('saints.optionalSingle') : ''))
  const primaryBiographies = data.primary_biographies ?? []
  const secondaryCelebration = data.kind === 'saint_related_celebration' || primaryBiographies.length > 0
  const biography = ['individual_saint', 'blessed'].includes(data.kind) && !secondaryCelebration
  const papalKey = data.papacy_record_key ?? PAPAL_KEYS[data.id]
  // The published Damasus biography gives the year of death. The draft does
  // not supply a structured birth date for this record.
  const dates = data.life_dates ?? (data.meta.release_id === DECEMBER_RELEASE && data.id === 'damasus-i' ? { death: '384' } : null)
  const prayers = [...new Set(data.prayer_ids ?? [])].map(id => findPrayer(id, lang)).filter(prayer => prayer?.text)
  return (
    <article className="sf-detail sf-celebration-profile">
      <ProfileFrontispiece data={data} dates={dates} observance={observance} rank={rank} href={href} />
      {secondaryCelebration && (
        <section className="sf-profile-identity-note" aria-label={t('saints.celebrationArticle')}>
          <p className="sf-section-label">{t('saints.celebrationArticle')}</p>
          {primaryBiographies.map(link => <EditorialLink key={link.id} to={href('celebrations', link.id)}
            name={link.name} note={t('saints.readBiography')} focus={`biography-${link.id}`} />)}
        </section>
      )}
      {['overview', 'significance', 'reflection'].map(field => {
        const paragraphs = profileParagraphs(data[field])
        if (!paragraphs.length) return null
        const label = t(field === 'overview' && biography ? 'saints.life' : field === 'overview' && secondaryCelebration ? 'saints.celebrationHistory' : `saints.${field}`)
        return (
          <section className={`sf-section${field === 'reflection' ? ' sf-reflection' : ''}`} key={field}>
            {field === 'reflection' ? (
              <h2 className="sf-section-label sf-profile-reflection-label"><Cross size={14} aria-hidden="true" />{label}</h2>
            ) : <ProfileHeading>{label}</ProfileHeading>}
            {paragraphs.map((paragraph, index) => <p className="sf-prose" key={index}>{paragraph}</p>)}
          </section>
        )
      })}
      <Scripture links={data.scripture} returnTo={returnTo} />
      {(data.patronages?.length > 0) && (
        <section className="sf-section">
          <ProfileHeading>{t('saints.patronages')}</ProfileHeading>
          <ul className="sf-text-list">{data.patronages.map(item => <li key={item.name}>{item.name}</li>)}</ul>
        </section>
      )}
      {prayers.length > 0 && <section className="sf-section sf-navigation-section">
        <ProfileHeading>{t('saints.relatedPrayers')}</ProfileHeading>
        {prayers.map(prayer => <EditorialLink key={prayer.id} to="/prayers" name={prayer.name}
                                             state={{ openPrayerId: prayer.id, returnTo }} />)}
      </section>}
      <ListSection label={t('saints.relatedPeople')} items={data.related_people} href={href} />
      <ListSection label={t('saints.related')} items={data.related_celebrations?.filter(link => !primaryBiographies.some(bio => bio.id === link.id))} href={href} />
      <RelatedLearn papalKey={papalKey} jesus={data.subjects.some(subject => subject.id === JESUS)} />
      {observance && !profileIsSaint(data.kind) && ['solemnity', 'feast', 'triduum', 'holy_week', 'sunday'].includes(observance.rank) && (
        <section className="sf-section sf-navigation-section">
          <ProfileHeading>{t('saints.liturgy')}</ProfileHeading>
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
          <ProfileHeading>{t('saints.patronages')}</ProfileHeading>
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

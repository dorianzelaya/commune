import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, Navigate, matchPath, useLocation, useNavigate, useNavigationType } from 'react-router-dom'
import { ArrowRight, CalendarDays, Cross, Library } from 'lucide-react'
import { landingObservances, landingIntroduction } from '../utils/saintsLanding'
import { seasonalLandingFeature, seasonalLandingAdditional } from '../utils/saintsSeasonalFeature'
import { calendarObligationKey } from '../utils/saintsCalendar'
import BackButton from '../components/BackButton'
import { useLang } from '../i18n/LanguageContext'
import { getLocalDateKey } from '../utils/dateKey'
import {
  SAINTS_PATH, SUNDAY, THURSDAY, saintsDayPath, saintsQuery, validCivilDate, formatCivilDate, useSaintsResource,
  celebrationEndpoint, directoryEndpoint, calendarMonthEndpoint, observeSaintsLinks, prefetchSaintsMonth, shiftCivilMonth,
} from '../saintsFeasts'
import { CalendarView, DayObservances, observanceRank } from './saintsFeasts/Calendar'
import { CATEGORIES, DirectoryView, DirectoryRail, EditorialLink } from './saintsFeasts/Directory'
import { Artwork, CelebrationDetail, IdentityDetail, Members } from './saintsFeasts/Detail'

const LIMIT = 20
const restore = new Map()

function parseOffset(params, key) {
  const value = Number(params.get(key))
  return Number.isSafeInteger(value) && value > 0 ? value : 0
}

function decodeRecordId(value) {
  try {
    const id = decodeURIComponent(value)
    return /^[a-z][a-z0-9_-]*(?::[a-z][a-z0-9_-]*)?$/.test(id) && id.length <= 120 ? id : null
  } catch {
    return null
  }
}

function useDebounced(value) {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), 260)
    return () => clearTimeout(timer)
  }, [value])
  return debounced
}

function useScrollRestore(location, view, pending) {
  const content = useRef(null)
  const restored = useRef(null)
  const navigation = useNavigationType()
  const key = location.key

  useLayoutEffect(() => {
    const element = content.current
    if (!element || restored.current?.key === key) return
    const saved = restore.get(key)
    const previous = restored.current

    // The landing page always opens at the beginning, including browser
    // Back from Calendar, Directory or a featured celebration. Reset before
    // loading finishes, and again when the complete landing snapshot arrives.
    // Other views still restore their saved scroll position and focused item.
    if (view === 'landing' && !location.hash) {
      restore.delete(key)
      if (!pending) {
        restored.current = { key, path: location.pathname, view }
        if (previous || saved) element.focus({ preventScroll: true })
      }
      element.scrollTop = 0
      return
    }

    if (pending) {
      // A different destination must never display the previous offset,
      // even while its approved content is still being fetched.
      if (!previous || previous.path !== location.pathname || previous.view !== view) element.scrollTop = 0
      return
    }
    restored.current = { key, path: location.pathname, view }
    if (location.hash) {
      const anchor = document.getElementById(location.hash.slice(1))
      if (anchor && element.contains(anchor)) {
        anchor.scrollIntoView({ block: 'center' })
        anchor.focus({ preventScroll: true })
        return
      }
    }
    if (navigation === 'POP' && saved) {
      element.scrollTop = saved.top
      const target = [...element.querySelectorAll('[data-sf-focus]')]
        .find(item => item.dataset.sfFocus === saved.focus)
      target?.focus({ preventScroll: true })
    } else if (navigation === 'PUSH' && location.state?.saintsPage) {
      const results = element.querySelector('[data-sf-results]')
      results?.scrollIntoView({ block: 'center' })
      results?.focus({ preventScroll: true })
    } else if (!previous || previous.path !== location.pathname || previous.view !== view) {
      element.scrollTop = 0
      element.focus({ preventScroll: true })
    }
  }, [key, location.hash, location.pathname, location.state, navigation, pending, view])

  function remember(patch) {
    if (restored.current?.key !== key) return
    if (!restore.has(key) && restore.size >= 50) restore.delete(restore.keys().next().value)
    restore.set(key, { ...restore.get(key), ...patch })
  }

  return {
    ref: content,
    tabIndex: -1,
    onScroll: event => remember({ top: event.currentTarget.scrollTop }),
    onFocusCapture: event => remember({ top: event.currentTarget.scrollTop, focus: event.target.dataset.sfFocus }),
    onClickCapture: event => {
      const target = event.target.closest('[data-sf-focus]')
      if (target) remember({ top: event.currentTarget.scrollTop, focus: target.dataset.sfFocus })
    },
  }
}

function ScreenFeedback({ response, calendar }) {
  const { t } = useLang()
  if (response.phase !== 'error') return null
  const absent = response.status === 404
  const message = absent ? (calendar ? 'saints.dateUnavailable' : 'saints.notFound')
    : response.status === 503 ? 'saints.unavailable' : 'saints.loadError'
  return (
    <div className="sf-feedback" role="status">
      <p>{t(message)}</p>
      {!absent && <button className="sf-text-button" type="button" onClick={response.retry}>{t('saints.retry')}</button>}
    </div>
  )
}

function Landing({ today, data, href, response }) {
  const { t, lang } = useLang()
  const { featured, additional: observances } = landingObservances(data)
  const seasonal = seasonalLandingFeature(data, lang)
  const additional = seasonal ? seasonalLandingAdditional(data, seasonal) : observances
  const obligation = seasonal ? calendarObligationKey(data) : null
  const publishedArticle = data?.featured_article ?? null
  const introduction = landingIntroduction(publishedArticle, lang)
  const dateLabel = formatCivilDate(today, lang, { weekday: 'long', month: 'long', day: 'numeric' })

  // A genuinely cold visit gets one stable loading state, not a date and
  // Explore menu that jump down as the featured section arrives.
  if (response.phase === 'loading') {
    return <div className="sf-landing"><p className="sf-landing-loading" role="status">{t('common.loading')}</p></div>
  }

  return (
    <div className="sf-landing">
      <div className="sf-landing-date">
        <time dateTime={today}>{dateLabel}</time>
        {data?.season_label && <span className="sf-landing-season">{data.season_label}</span>}
      </div>
      {featured && publishedArticle && (
        <section className="sf-feature" key={featured.celebration_id}>
          <Cross className="sf-feature-cross" size={25} strokeWidth={1.35} aria-hidden="true" />
          <p className="readings-eyebrow">
            {observanceRank(featured, today, t) || t(featured.role === 'optional' ? 'saints.optionalSingle' : 'saints.featured')}
          </p>
          <h2>{publishedArticle.name}</h2>
          {publishedArticle?.subtitle && <p className="sf-feature-subtitle">{publishedArticle.subtitle}</p>}
          <svg className="sf-feature-ornament" viewBox="0 0 144 12" aria-hidden="true">
            <path d="M2 6 H61 M83 6 H142" fill="none" stroke="currentColor" strokeWidth=".7" />
            <path d="M72 2 L76 6 L72 10 L68 6 Z" fill="currentColor" />
          </svg>
          {introduction && <p className="sf-prose">{introduction}</p>}
          <Artwork artwork={data.featured_artwork} />
          <Link className="sf-feature-link" to={href('celebrations', featured.celebration_id)}
                state={{ saintsBack: true }} data-sf-focus="featured-profile">
            {t('saints.fullProfile')}<ArrowRight size={16} aria-hidden="true" />
          </Link>
        </section>
      )}
      {seasonal && (
        <section className="sf-feature sf-feature-seasonal" key={today + ':' + seasonal.artworkKey}>
          <Cross className="sf-feature-cross" size={25} strokeWidth={1.35} aria-hidden="true" />
          <p className="readings-eyebrow">{t('saints.todaysCelebration')}</p>
          <h2>{seasonal.title}</h2>
          {seasonal.subtitle && <p className="sf-feature-subtitle">{seasonal.subtitle}</p>}
          <Artwork artwork={data.seasonal_artwork} />
          <p className="sf-prose sf-seasonal-description">{seasonal.description}</p>
          {obligation && <p className="sf-seasonal-obligation">{t(obligation)}</p>}
        </section>
      )}
      {additional && (
        <section className="sf-landing-liturgy">
          <DayObservances day={additional} href={href} showSeason={false} landing />
        </section>
      )}
      <nav className="sf-destinations sf-landing-explore" aria-label={t('saints.explore')}>
        <h2 className="sf-section-label">{t('saints.explore')}</h2>
        <EditorialLink icon={CalendarDays} to={href('calendar')} name={t('saints.calendarTitle')}
                       note={t('saints.calendarDescription')} focus="landing-calendar" />
        <EditorialLink icon={Library} to={href('directory')} name={t('saints.directoryTitle')}
                       note={t('saints.directoryDescription')} focus="landing-directory" />
      </nav>
    </div>
  )
}

function storedProfile() {
  try {
    return localStorage.getItem('saints_calendar_profile') === THURSDAY ? THURSDAY : SUNDAY
  } catch {
    return SUNDAY
  }
}

function SaintsScreen() {
  const { t, lang } = useLang()
  const location = useLocation()
  const navigate = useNavigate()
  const params = new URLSearchParams(location.search)
  const [preference, setPreference] = useState(storedProfile)
  const profile = [THURSDAY, SUNDAY].includes(params.get('profile')) ? params.get('profile') : preference
  const today = getLocalDateKey()
  const day = validCivilDate(params.get('date')) ? params.get('date') : today
  const path = location.pathname.replace(/\/$/, '').slice(SAINTS_PATH.length)
  const category = matchPath('/directory/:category', path)?.params.category
  const members = matchPath('/identities/:id/members', path)
  const record = members ?? matchPath('/:kind/:id', path)
  const recordId = record && (members || ['celebrations', 'identities'].includes(record.params.kind))
    ? decodeRecordId(record.params.id) : null
  const detail = Boolean(recordId)
  const screen = detail ? 'detail' : path === '/calendar' ? 'calendar'
    : path === '/directory' || CATEGORIES.includes(category) ? 'directory' : 'landing'

  const search = (params.get('q') ?? '').slice(0, 120)
  const settled = useDebounced(search) === search
  const offsetKey = members ? 'memberOffset' : 'offset'
  const tokenKey = members ? 'memberPage' : 'pageToken'
  const offset = parseOffset(params, offsetKey)
  const token = params.get(tokenKey)
  const pagingQuery = { limit: LIMIT, offset, page_token: offset ? token : null }
  let endpoint = null
  if (screen === 'detail') {
    const kind = members ? 'identities' : record.params.kind
    endpoint = kind === 'celebrations' && !members ? celebrationEndpoint(recordId, lang, profile)
      : saintsQuery(`/${kind}/${encodeURIComponent(recordId)}${members ? '/members' : ''}`, {
        lang, ...(members ? pagingQuery : {}),
      })
  } else if (screen === 'calendar') {
    endpoint = calendarMonthEndpoint(day, lang, profile)
  } else if (screen === 'directory') {
    if (settled && (category || search.trim())) {
      endpoint = directoryEndpoint(category, search, lang)
    }
  } else {
    endpoint = saintsDayPath(today, lang, profile)
  }

  const response = useSaintsResource(endpoint, lang, screen === 'directory', screen === 'landing')
  const restart = screen !== 'directory' && response.phase === 'error' && response.status === 409 && offset > 0
  const busy = Boolean(endpoint && response.phase === 'loading') || restart
  const scroll = useScrollRestore(location, screen, busy)
  const scrollRef = scroll.ref
  useEffect(() => observeSaintsLinks(scrollRef.current, lang, profile, today),
    [scrollRef, lang, profile, location.key, response.data, search, today])

  const monthStart = day.slice(0, 7) + '-01'
  useEffect(() => {
    if (screen === 'landing') {
      prefetchSaintsMonth(today, lang, profile)
    } else if (screen === 'calendar' && response.phase === 'ready') {
      // Only adjacent months, after the requested month is ready.
      prefetchSaintsMonth(shiftCivilMonth(monthStart, -1), lang, profile)
      prefetchSaintsMonth(shiftCivilMonth(monthStart, 1), lang, profile)
    }
  }, [screen, monthStart, today, lang, profile, response.phase])

  function href(section, id, memberPage = false) {
    const target = new URLSearchParams()
    if (profile !== SUNDAY || params.has('profile')) target.set('profile', profile)
    if (section === 'celebrations') target.set('date', screen === 'landing' ? today : day)
    return `${SAINTS_PATH}/${section}${id ? '/' + encodeURIComponent(id) : ''}${memberPage ? '/members' : ''}${target.size ? '?' + target : ''}`
  }

  function onBack() {
    if (location.state?.saintsBack) navigate(-1)
    else if (screen === 'landing') navigate('/home')
    else if (members) navigate(href('identities', recordId))
    else if (category || screen === 'detail') navigate(href('directory'))
    else navigate(SAINTS_PATH)
  }

  function update(changes, options) {
    const next = new URLSearchParams(location.search)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    navigate({ pathname: location.pathname, search: next.toString() }, options)
  }

  useEffect(() => {
    if (!restart) return
    const next = new URLSearchParams(location.search)
    next.delete(offsetKey)
    next.delete(tokenKey)
    navigate({ pathname: location.pathname, search: next.toString() }, { replace: true, state: location.state })
  }, [restart, offsetKey, tokenKey, location, navigate])

  function changeProfile(next) {
    setPreference(next)
    try { localStorage.setItem('saints_calendar_profile', next) } catch { /* Storage may be unavailable. */ }
    update({ profile: next }, { replace: true, state: location.state })
  }

  function onPage(nextOffset, nextToken) {
    update({ [offsetKey]: nextOffset, [tokenKey]: nextOffset ? nextToken : '' },
      { state: { ...location.state, saintsPage: true } })
  }

  const data = response.data
  if (data?.biography && screen === 'detail') {
    return <Navigate to={href('celebrations', data.biography.id)} state={location.state} replace />
  }
  const detailTitle = detail ? (members ? data?.group.name : data?.name) : null
  const titleKey = screen === 'calendar' ? 'saints.calendarTitle' : screen === 'directory'
    ? category ? `saints.category.${category}` : 'saints.directory' : 'saints.title'
  const paging = { offset, limit: LIMIT, token, onPage }
  const celebrationProfile = screen === 'detail' && !members && record?.params.kind === 'celebrations'

  return (
    <div className="page sf-page">
      <header className="page-header sf-header">
        <BackButton onClick={onBack} />
        <p className="readings-eyebrow">{t(screen === 'landing' ? 'saints.liturgicalYear' : 'saints.title')}</p>
        {!celebrationProfile && <h1 className="struggle-category-title">{detailTitle ?? t(titleKey)}</h1>}
      </header>
      <div key={location.pathname} className={'page-content sf-content' + (screen === 'directory' && category && !search.trim() ? ' glossary-page sf-directory-index' : '')}
           aria-busy={busy} {...scroll}>
        {screen === 'landing' && <Landing today={today} data={data} href={href} response={response} />}
        {screen === 'calendar' && (
          <CalendarView data={data} pending={busy} today={today} day={day} profile={profile} href={href}
                        onPick={date => update({ date }, { replace: true, state: location.state })} onProfile={changeProfile} />
        )}
        {screen === 'directory' && (
          <DirectoryView data={data} pending={busy || !settled} category={category} search={search} href={href}
                         onSearch={q => {
                           scroll.ref.current?.scrollTo({ top: 0 })
                           update({ q, offset: '', pageToken: '' }, { replace: true, state: location.state })
                         }} />
        )}
        {screen === 'detail' && busy && <p className="sf-landing-loading" role="status">{t('common.loading')}</p>}
        {screen === 'detail' && !busy && data && (members ? <Members data={data} paging={paging} href={href} />
          : record.params.kind === 'identities' ? <IdentityDetail data={data} href={href} />
            : <CelebrationDetail data={data} day={day} href={href} returnTo={location.pathname + location.search} />)}
        {!restart && <ScreenFeedback response={response} calendar={screen === 'calendar' || screen === 'landing'} />}
      </div>
      {screen === 'directory' && <DirectoryRail data={data} category={category} search={search} />}
    </div>
  )
}

export default function SaintsFeasts() {
  const { pathname, search, state } = useLocation()
  const params = new URLSearchParams(search)
  const legacy = params.get('view')
  if ([SAINTS_PATH, SAINTS_PATH + '/'].includes(pathname) && ['calendar', 'directory', 'today'].includes(legacy)) {
    params.delete('view')
    const date = params.get('date')
    const section = legacy === 'today' ? (validCivilDate(date) && date !== getLocalDateKey() ? 'calendar' : '') : legacy
    const path = section ? `${SAINTS_PATH}/${section}` : SAINTS_PATH
    return <Navigate to={{ pathname: path, search: params.toString() }} state={state} replace />
  }
  return <SaintsScreen />
}

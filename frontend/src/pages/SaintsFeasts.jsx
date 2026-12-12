import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Link, Navigate, matchPath, useLocation, useNavigate, useNavigationType } from 'react-router-dom'
import BackButton from '../components/BackButton'
import { useLang } from '../i18n/LanguageContext'
import { getLocalDateKey } from '../utils/dateKey'
import {
  SAINTS_PATH, SUNDAY, THURSDAY, saintsQuery, validCivilDate, formatCivilDate, useSaintsRelease, useSaintsResource,
} from '../saintsFeasts'
import { CalendarGrid, DateControls, DayObservances, ProfileSelect } from './saintsFeasts/Calendar'
import { DirectoryFilters, KINDS, RANKS, ROLES, Results } from './saintsFeasts/Directory'
import { CelebrationDetail, IdentityDetail, Members } from './saintsFeasts/Detail'

const VIEWS = ['today', 'calendar', 'directory']
const LIMIT = 20
const FILTER_KEYS = ['q', 'scope', 'kind', 'filterDate', 'rank', 'role', 'patronage', 'offset', 'pageToken']
const restore = new Map()

function parseFilters(params) {
  const input = Object.fromEntries(params)
  const scope = ['identity', 'celebration'].includes(input.scope) ? input.scope : 'all'
  return {
    scope,
    q: (input.q ?? '').slice(0, 120),
    kind: KINDS[scope]?.includes(input.kind) ? input.kind : '',
    date: scope === 'celebration' && validCivilDate(input.filterDate) ? input.filterDate : '',
    rank: scope === 'celebration' && RANKS.includes(input.rank) ? input.rank : '',
    role: scope === 'celebration' && ROLES.includes(input.role) ? input.role : '',
    patronage: scope === 'identity' ? (input.patronage ?? '').slice(0, 120) : '',
  }
}

function parseOffset(params, key) {
  const value = Number(params.get(key))
  return Number.isSafeInteger(value) && value > 0 ? value : 0
}

function decodeRecordId(pathId) {
  try {
    const id = decodeURIComponent(pathId)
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
    if (!element || pending || restored.current?.key === key) return
    const saved = restore.get(key)
    const previous = restored.current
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
    } else if (previous && (previous.path !== location.pathname || previous.view !== view)) {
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
  if (response.phase === 'loading') return <p className="readings-loading" role="status">{t('common.loading')}</p>
  if (response.phase !== 'error') return null
  const absent = response.status === 404
  return (
    <div className="sf-feedback" role="status">
      <p>{t(absent ? calendar ? 'saints.dateUnavailable' : 'saints.notFound' : 'saints.loadError')}</p>
      {!absent && <button className="sf-text-button" type="button" onClick={response.retry}>{t('saints.retry')}</button>}
      {calendar && <Link className="sf-text-button" to="/saint">{t('saints.legacy')}</Link>}
    </div>
  )
}

function SaintsContent({ release, refresh }) {
  const { t, lang } = useLang()
  const location = useLocation()
  const navigate = useNavigate()
  const params = new URLSearchParams(location.search)
  const memberMatch = matchPath(`${SAINTS_PATH}/identities/:id/members`, location.pathname)
  const isMembers = Boolean(memberMatch)
  const detail = memberMatch ? { kind: 'identities', id: memberMatch.params.id }
    : matchPath(`${SAINTS_PATH}/:kind/:id`, location.pathname)?.params
  const recordId = detail ? decodeRecordId(detail.id) : null
  const validDetail = recordId && ['celebrations', 'identities'].includes(detail.kind)
  const view = VIEWS.includes(params.get('view')) ? params.get('view') : 'today'
  const today = getLocalDateKey()
  const day = validCivilDate(params.get('date')) ? params.get('date') : today
  const profile = params.get('profile') === THURSDAY ? THURSDAY : SUNDAY
  const filters = parseFilters(params)
  const terms = JSON.stringify([filters.q, filters.patronage])
  const settled = useDebounced(terms) === terms
  const offsetKey = isMembers ? 'memberOffset' : 'offset'
  const tokenKey = isMembers ? 'memberPage' : 'pageToken'
  const offset = parseOffset(params, offsetKey)
  const token = params.get(tokenKey)
  const pagingQuery = { limit: LIMIT, offset, page_token: offset ? token : null }

  let endpoint = null
  if (validDetail) {
    endpoint = saintsQuery(`/${detail.kind}/${encodeURIComponent(recordId)}${isMembers ? '/members' : ''}`, {
      lang, ...(isMembers ? pagingQuery : {}),
    })
  } else if (location.pathname === SAINTS_PATH || location.pathname === `${SAINTS_PATH}/`) {
    if (view === 'directory') {
      if (settled) endpoint = saintsQuery('/search', { ...filters, ...pagingQuery, profile, lang })
    } else {
      const month = `/calendar/month/${day.slice(0, 4)}/${day.slice(5, 7)}`
      endpoint = saintsQuery(view === 'today' ? `/calendar/day/${day}` : month, { lang, profile })
    }
  }
  const response = useSaintsResource(endpoint, { lang, release })
  const scroll = useScrollRestore(location, view, response.phase === 'loading')
  const restart = response.phase === 'error' && response.status === 409

  function url(path, changes = {}) {
    const next = new URLSearchParams(location.search)
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value)
      else next.delete(key)
    }
    return next.size ? `${path}?${next}` : path
  }

  function changeFilters(changes) {
    navigate(url(SAINTS_PATH, { ...changes, offset: '', pageToken: '' }), { replace: true })
  }

  function href(kind, id, members = false) {
    return url(`${SAINTS_PATH}/${kind}/${encodeURIComponent(id)}${members ? '/members' : ''}`,
      { memberOffset: '', memberPage: '' })
  }

  function onPage(nextOffset, nextToken) {
    navigate(url(location.pathname, { [offsetKey]: nextOffset, [tokenKey]: nextOffset ? nextToken : '' }),
      { state: { ...location.state, saintsPage: true } })
  }

  useEffect(() => {
    if (!restart) return
    if (offset) {
      const next = new URLSearchParams(location.search)
      next.delete(offsetKey)
      next.delete(tokenKey)
      navigate({ pathname: location.pathname, search: next.toString() }, { replace: true, state: location.state })
    }
    refresh()
  }, [restart, offset, offsetKey, tokenKey, location, navigate, refresh])

  if (response.status === 503) return <Navigate to="/saint" replace />
  if (!validDetail && !endpoint && (view !== 'directory' || settled)) {
    return <Navigate to={SAINTS_PATH} replace />
  }

  const data = response.data
  const detailTitle = validDetail ? (isMembers ? data?.group.name : data?.name) : null
  const paging = { offset, limit: LIMIT, token, onPage }
  const shownDay = view === 'calendar' ? data?.days?.find(item => item.date === day) : data
  const onPick = next => navigate(url(SAINTS_PATH, { date: next }))
  const onBack = () => {
    if (!validDetail) navigate('/home')
    else if (location.state?.saintsBack) navigate(-1)
    else navigate(url(SAINTS_PATH, { memberOffset: '', memberPage: '' }))
  }

  return (
    <div className="page sf-page">
      <header className="page-header sf-header">
        <BackButton onClick={onBack} />
        <p className="readings-eyebrow">{t(detailTitle ? 'saints.title' : 'saints.liturgicalYear')}</p>
        <h1 className="struggle-category-title">{detailTitle ?? t('saints.title')}</h1>
      </header>
      {!validDetail && (
        <nav className="sf-tabs sf-choices" aria-label={t('saints.sections')}>
          {VIEWS.map(tab => (
            <Link key={tab} className="sf-choice" to={url(SAINTS_PATH, { view: tab === 'today' ? '' : tab })}
                  aria-current={tab === view ? 'page' : undefined}>
              {t(`saints.${tab}`)}
            </Link>
          ))}
        </nav>
      )}
      <div className="page-content sf-content" {...scroll}>
        {validDetail && data && (isMembers ? <Members data={data} paging={paging} href={href} />
          : detail.kind === 'identities' ? <IdentityDetail data={data} href={href} />
            : <CelebrationDetail data={data} href={href} returnTo={location.pathname + location.search} />)}
        {!validDetail && view === 'directory' && (
          <>
            <DirectoryFilters filters={filters} profile={profile} change={changeFilters}
                              clear={() => changeFilters(Object.fromEntries(FILTER_KEYS.map(key => [key, ''])))} />
            {data && <Results data={data} href={href} {...paging} />}
          </>
        )}
        {!validDetail && view !== 'directory' && (
          <>
            {view === 'calendar' ? (
              <>
                <div className="sf-panel sf-month">
                  <DateControls day={day} today={today} month onPick={onPick} />
                  {data && <CalendarGrid days={data.days} day={day} today={today} onPick={onPick} />}
                </div>
                {shownDay && (
                  <div className="sf-panel sf-day">
                    <h2 className="sf-selected-date">{formatCivilDate(day, lang, { month: 'long', day: 'numeric', weekday: 'long' })}</h2>
                    <DayObservances day={shownDay} href={href} />
                  </div>
                )}
              </>
            ) : (
              <div className="sf-panel sf-day">
                <DateControls day={day} today={today} onPick={onPick} />
                {shownDay && <DayObservances day={shownDay} href={href} />}
              </div>
            )}
            <div className="sf-calendar-profile">
              <ProfileSelect profile={profile} onChange={next => navigate(url(SAINTS_PATH, { profile: next }))} />
              <p className="sf-muted">{t('saints.profileNote')}</p>
            </div>
          </>
        )}
        <ScreenFeedback response={restart ? { phase: 'loading' } : response}
                        calendar={!validDetail && view !== 'directory'} />
      </div>
    </div>
  )
}

export default function SaintsFeasts() {
  const { lang, t } = useLang()
  const gate = useSaintsRelease(lang)
  if (gate.loading) return <main className="page"><p className="readings-loading" role="status">{t('common.loading')}</p></main>
  if (!gate.release) return <Navigate to="/saint" replace />
  return <SaintsContent release={gate.release} refresh={gate.refresh} />
}

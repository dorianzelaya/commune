import { useCallback, useEffect, useState } from 'react'
import API_URL from './config'
import { loadDirectoryPages } from './utils/saintsDirectory'
import { loadLandingSnapshot } from './utils/saintsLanding'
import { approvedCelebrationArtwork } from './utils/saintsArtwork'
import { seasonalLandingArtwork } from './utils/saintsSeasonalFeature'
import { createLandingCache, prepareLandingSnapshot, prepareLandingArtwork } from './utils/saintsLandingCache'
import { saintsQuery, celebrationEndpoint, calendarMonthEndpoint, prefetchTarget, createPrefetchQueue } from './utils/saintsNavigation'
export { saintsQuery, celebrationEndpoint, directoryEndpoint, calendarMonthEndpoint } from './utils/saintsNavigation'

export const SAINTS_PATH = '/saints-feasts'
export const SUNDAY = 'us_ascension_sunday'
export const THURSDAY = 'us_ascension_thursday'
const API_PATH = '/api/v1/saints-feasts'
const PENDING = { phase: 'loading' }
const landingCache = createLandingCache()
const profileCache = createLandingCache(Date.now, undefined, 40)
const directoryCache = createLandingCache(Date.now, undefined, 12)
const calendarCache = createLandingCache(Date.now, undefined, 8)

class SaintsRequestError extends Error {
  constructor(status) {
    super('Saints & Feasts request failed')
    this.status = status
  }
}

export function saintsDayPath(date, lang, profile = SUNDAY) {
  return saintsQuery(`/calendar/day/${date}`, { lang, profile })
}

async function saintsFetch(path, lang, signal) {
  const controller = new AbortController()
  const cancel = () => controller.abort()
  signal?.addEventListener('abort', cancel, { once: true })
  if (signal?.aborted) controller.abort()
  const timeout = setTimeout(cancel, 8000)
  try {
    // The release API is public and never needs the signed-in user's token.
    const response = await fetch(`${API_URL}${API_PATH}${path}`, {
      signal: controller.signal,
      cache: 'no-store',
    })
    if (!response.ok) throw new SaintsRequestError(response.status)
    const data = await response.json()
    if (data.meta?.lang !== lang || data.meta?.visibility !== 'approved') {
      throw new SaintsRequestError(502)
    }
    return data
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', cancel)
  }
}

function saintsLandingFetch(path, lang) {
  return landingCache.load(path, async () => {
    const profile = new URLSearchParams(path.split('?')[1]).get('profile') ?? SUNDAY
    const data = await loadLandingSnapshot(
      () => saintsFetch(path, lang),
      id => saintsFetch(celebrationEndpoint(id, lang, profile), lang),
    )
    const prepared = await prepareLandingSnapshot(data, article => approvedCelebrationArtwork(article, lang),
      prepareLandingArtwork, day => seasonalLandingArtwork(day, lang))
    if (data.featured_article) {
      const key = celebrationEndpoint(data.featured_article.id, lang, profile)
      // The already validated featured article and decoded painting are also
      // a complete profile; reuse them when the full-profile link is opened.
      profileCache.seed(key, { ...data.featured_article,
        prepared_artwork: prepared.featured_artwork, artwork_unavailable: prepared.artwork_unavailable })
    }
    return prepared
  })
}

function storedCalendarProfile() {
  let profile = SUNDAY
  try {
    if (localStorage.getItem('saints_calendar_profile') === THURSDAY) profile = THURSDAY
  } catch { /* Storage may be unavailable. */ }
  return profile
}

export function peekSaintsToday(date, lang) {
  return landingCache.peek(saintsDayPath(date, lang, storedCalendarProfile()))
}

export function prefetchSaintsToday(date, lang) {
  const profile = storedCalendarProfile()
  // Home and the route share one in-flight request, including image decoding.
  return saintsLandingFetch(saintsDayPath(date, lang, profile), lang).catch(() => null)
}

export function prefetchSaintsMonth(date, lang, profile = storedCalendarProfile()) {
  if (!validCivilDate(date)) return Promise.resolve(null)
  return loadSaintsPath(calendarMonthEndpoint(date, lang, profile), lang, false, false)
    .catch(error => {
      if (error.status === 503) clearCaches()
      return null
    })
}

function clearCaches() {
  landingCache.clear()
  profileCache.clear()
  directoryCache.clear()
  calendarCache.clear()
}

function cacheFor(path, allPages, landing) {
  if (!path) return null
  if (landing) return landingCache
  if (allPages) return directoryCache
  if (/^\/calendar\/month\/\d{4}\/\d{2}\?/.test(path)) return calendarCache
  if (/^\/(celebrations|identities)\/[^/?]+\?/.test(path)) return profileCache
  return null
}

function loadSaintsPath(path, lang, allPages, landing, signal) {
  if (landing) return saintsLandingFetch(path, lang)
  const cache = cacheFor(path, allPages, false)
  const load = async () => {
    if (allPages) return loadDirectoryPages((offset, token) => {
      const [route, query] = path.split('?')
      const fields = new URLSearchParams(query)
      fields.set('offset', String(offset))
      if (token) fields.set('page_token', token)
      else fields.delete('page_token')
      return saintsFetch(`${route}?${fields}`, lang)
    })
    const data = await saintsFetch(path, lang, cache ? undefined : signal)
    if (!path.startsWith('/celebrations/')) return data
    const artwork = approvedCelebrationArtwork(data, lang)
    const prepared = await prepareLandingArtwork(artwork)
    return { ...data, prepared_artwork: prepared,
      artwork_unavailable: artwork?.state === 'approved_asset' && !prepared }
  }
  return cache ? cache.load(path, load) : load()
}

export function prefetchSaintsLink(to, lang, profile, today) {
  const target = prefetchTarget(to, lang, profile, today)
  if (!target) return Promise.resolve(null)
  return loadSaintsPath(target.path, lang, target.allPages, false).then(async data => {
    if (data.biography?.id && target.path.startsWith('/identities/')) {
      await loadSaintsPath(celebrationEndpoint(data.biography.id, lang, target.profile), lang, false, false)
    }
    return data
  }).catch(error => {
    if (error.status === 503) clearCaches()
    return null
  })
}

// The scrollport is already shared by directory, calendar and profile
// links. Observe only visible/nearby anchors; focus/touch gets priority.
export function observeSaintsLinks(root, lang, profile, today) {
  if (!root) return () => {}
  const queue = createPrefetchQueue(to => prefetchSaintsLink(to, lang, profile, today))
  function target(anchor) {
    const to = anchor?.getAttribute('href')
    const entry = prefetchTarget(to, lang, profile, today)
    return entry ? { to, key: entry.path } : null
  }
  const observer = typeof IntersectionObserver === 'function'
    ? new IntersectionObserver(entries => {
      for (const entry of entries) {
        const item = target(entry.target)
        if (!item) continue
        if (entry.isIntersecting) queue.add(item.key, item.to)
        else queue.remove(item.key)
      }
    }, { root, rootMargin: '120px 0px' }) : null
  for (const anchor of root.querySelectorAll('a[href]')) {
    if (target(anchor)) observer?.observe(anchor)
  }
  function intent(event) {
    const item = target(event.target.closest?.('a[href]'))
    if (item) prefetchSaintsLink(item.to, lang, profile, today)
  }
  root.addEventListener('pointerdown', intent, { passive: true })
  root.addEventListener('focusin', intent)
  root.addEventListener('pointerover', intent, { passive: true })
  return () => {
    observer?.disconnect()
    queue.close()
    root.removeEventListener('pointerdown', intent)
    root.removeEventListener('focusin', intent)
    root.removeEventListener('pointerover', intent)
  }
}

export function useSaintsResource(path, lang, allPages = false, landing = false) {
  const [request, setRequest] = useState(PENDING)
  const [attempt, setAttempt] = useState(0)
  const retry = useCallback(() => {
    cacheFor(path, allPages, landing)?.forget(path)
    setAttempt(value => value + 1)
  }, [path, allPages, landing])

  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const pending = loadSaintsPath(path, lang, allPages, landing, controller.signal)
    pending.then(data => {
      if (controller.signal.aborted) return
      for (const cache of [landingCache, profileCache, directoryCache, calendarCache]) cache.invalidateRelease(data.meta.release_id)
      setRequest({ path, landing, phase: 'ready', data })
    }).catch(error => {
      if (!controller.signal.aborted) {
        if (error.status === 503) clearCaches()
        setRequest({ path, landing, phase: 'error', status: error.status ?? 0 })
      }
    })
    return () => controller.abort()
  }, [path, lang, attempt, allPages, landing])

  useEffect(() => {
    function refresh() { setAttempt(value => value + 1) }
    function onVisible() {
      if (document.visibilityState === 'visible') refresh()
    }
    window.addEventListener('online', refresh)
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.removeEventListener('online', refresh)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [])

  const cached = cacheFor(path, allPages, landing)?.peek(path)
  const warm = cached ? { phase: 'ready', data: cached } : PENDING
  // Read synchronously on first render; a completed prefetch must not flash
  // the loading view while an effect catches up.
  return { ...(cached ? warm : request.path === path && request.landing === landing ? request : warm), retry }
}

function civilValue(day) {
  return new Date(`${day}T12:00:00Z`)
}

export function validCivilDate(day) {
  return /^\d{4}-\d{2}-\d{2}$/.test(day ?? '') && !day.startsWith('0000-') &&
    !Number.isNaN(civilValue(day).getTime()) && civilValue(day).toISOString().slice(0, 10) === day
}

export function shiftCivilDay(day, delta) {
  const value = civilValue(day)
  value.setUTCDate(value.getUTCDate() + delta)
  return value.getUTCFullYear() < 1 || value.getUTCFullYear() > 9999
    ? day : value.toISOString().slice(0, 10)
}

export function shiftCivilMonth(day, delta) {
  const value = civilValue(day)
  const originalDay = value.getUTCDate()
  value.setUTCDate(1)
  value.setUTCMonth(value.getUTCMonth() + delta)
  if (value.getUTCFullYear() < 1 || value.getUTCFullYear() > 9999) return day
  const lastDay = new Date(value)
  lastDay.setUTCMonth(lastDay.getUTCMonth() + 1, 0)
  value.setUTCDate(Math.min(originalDay, lastDay.getUTCDate()))
  return value.toISOString().slice(0, 10)
}

export function formatCivilDate(day, lang, options) {
  return new Intl.DateTimeFormat(lang === 'es' ? 'es-US' : 'en-US', {
    ...options, timeZone: 'UTC',
  }).format(civilValue(day))
}

import { useCallback, useEffect, useState } from 'react'
import API_URL from './config'
import { loadDirectoryPages } from './utils/saintsDirectory'
import { loadLandingSnapshot } from './utils/saintsLanding'

export const SAINTS_PATH = '/saints-feasts'
export const SUNDAY = 'us_ascension_sunday'
export const THURSDAY = 'us_ascension_thursday'
const API_PATH = '/api/v1/saints-feasts'
const PENDING = { phase: 'loading' }
const PREFETCH_TTL = 15000
let prefetchedToday

class SaintsRequestError extends Error {
  constructor(status) {
    super('Saints & Feasts request failed')
    this.status = status
  }
}

export function saintsQuery(path, fields) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(fields)) {
    if (value != null && value !== '') params.set(key, value)
  }
  return `${path}?${params}`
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

function saintsLandingFetch(path, lang, signal) {
  const profile = new URLSearchParams(path.split('?')[1]).get('profile') ?? SUNDAY
  return loadLandingSnapshot(
    () => saintsFetch(path, lang, signal),
    id => saintsFetch(saintsQuery(`/celebrations/${encodeURIComponent(id)}`, { lang, profile }), lang, signal),
  )
}

export function prefetchSaintsToday(date, lang) {
  let profile = SUNDAY
  try {
    if (localStorage.getItem('saints_calendar_profile') === THURSDAY) profile = THURSDAY
  } catch { /* Storage may be unavailable. */ }
  const path = saintsDayPath(date, lang, profile)
  if (prefetchedToday?.path === path && (prefetchedToday.pending || prefetchedToday.expires > Date.now())) return

  const entry = { path, expires: 0 }
  prefetchedToday = entry
  entry.pending = saintsLandingFetch(path, lang).then(data => {
    entry.data = data
    entry.expires = Date.now() + PREFETCH_TTL
    return data
  }).finally(() => { entry.pending = null })
  // A speculative request can fail while the user is still on Home.
  entry.pending.catch(() => {})
}

export function useSaintsResource(path, lang, allPages = false, landing = false) {
  const [request, setRequest] = useState(PENDING)
  const [attempt, setAttempt] = useState(0)
  const retry = useCallback(() => setAttempt(value => value + 1), [])

  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    const entry = landing && prefetchedToday?.path === path ? prefetchedToday : null
    const pending = allPages ? loadDirectoryPages((offset, token) => {
      const [route, query] = path.split('?')
      const fields = new URLSearchParams(query)
      fields.set('offset', String(offset))
      if (token) fields.set('page_token', token)
      else fields.delete('page_token')
      return saintsFetch(`${route}?${fields}`, lang, controller.signal)
    }) : landing ? entry?.pending ?? saintsLandingFetch(path, lang, controller.signal) : saintsFetch(path, lang, controller.signal)
    pending.then(data => {
      if (controller.signal.aborted) return
      if (entry && prefetchedToday === entry) {
        entry.data = data
        entry.expires = Date.now() + PREFETCH_TTL
      } else if (prefetchedToday?.data && prefetchedToday.data.meta.release_id !== data.meta.release_id) {
        prefetchedToday = undefined
      }
      if (landing) prefetchedToday = { path, data, expires: Date.now() + PREFETCH_TTL }
      setRequest({ path, landing, phase: 'ready', data })
    }).catch(error => {
      if (!controller.signal.aborted) {
        if (error.status === 503 || (entry && prefetchedToday === entry)) prefetchedToday = undefined
        setRequest({ path, landing, phase: 'error', status: error.status ?? 0 })
      }
    })
    return () => controller.abort()
  }, [path, lang, attempt, allPages, landing])

  useEffect(() => {
    function onVisible() {
      if (document.visibilityState === 'visible') retry()
    }
    window.addEventListener('online', retry)
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.removeEventListener('online', retry)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [retry])

  const warm = landing && prefetchedToday?.path === path && prefetchedToday.expires > Date.now()
    ? { phase: 'ready', data: prefetchedToday.data }
    : PENDING
  return { ...(request.path === path && request.landing === landing ? request : warm), retry }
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

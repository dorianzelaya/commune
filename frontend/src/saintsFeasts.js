import { useCallback, useEffect, useState } from 'react'
import API_URL from './config'

export const SAINTS_PATH = '/saints-feasts'
export const SUNDAY = 'us_ascension_sunday'
export const THURSDAY = 'us_ascension_thursday'
const API_PATH = '/api/v1/saints-feasts'
const PENDING = { phase: 'loading' }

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

async function saintsFetch(path, signal) {
  const controller = new AbortController()
  const cancel = () => controller.abort()
  signal.addEventListener('abort', cancel, { once: true })
  const timeout = setTimeout(cancel, 8000)
  try {
    // The release API is public and never needs the signed-in user's token.
    const response = await fetch(`${API_URL}${API_PATH}${path}`, {
      signal: controller.signal,
      cache: 'no-store',
    })
    if (!response.ok) throw new SaintsRequestError(response.status)
    return await response.json()
  } finally {
    clearTimeout(timeout)
    signal.removeEventListener('abort', cancel)
  }
}

export function useSaintsResource(path, { lang, release } = {}) {
  const [request, setRequest] = useState({ key: '', phase: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const key = path ? JSON.stringify([path, lang, release, attempt]) : ''
  const retry = useCallback(() => setAttempt(value => value + 1), [])

  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    saintsFetch(path, controller.signal).then(data => {
      if (controller.signal.aborted) return
      if (release && (data.meta?.release_id !== release || data.meta?.lang !== lang)) {
        setRequest({ key, phase: 'error', status: 409 })
      } else {
        setRequest({ key, phase: 'ready', data })
      }
    }).catch(error => {
      if (!controller.signal.aborted) {
        setRequest({ key, phase: 'error', status: error.status ?? 0 })
      }
    })
    return () => controller.abort()
  }, [key, path, release, lang])

  return { ...(request.key === key ? request : PENDING), retry }
}

export function useSaintsRelease(lang, date) {
  const status = useSaintsResource(saintsQuery('/status', { lang, date }))
  const refresh = status.retry

  useEffect(() => {
    function onVisible() {
      if (document.visibilityState === 'visible') refresh()
    }
    window.addEventListener('online', refresh)
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      window.removeEventListener('online', refresh)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [refresh])

  const id = status.data?.active_release_id
  return {
    loading: status.phase === 'loading',
    release: status.data?.state === 'available' && /^[a-f0-9]{64}$/.test(id ?? '') ? id : null,
    refresh,
  }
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

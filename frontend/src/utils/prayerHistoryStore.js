import API_URL from '../config'
import { getLocalDateKey } from './dateKey.js'
import { createPrayerHistoryStore } from './prayerHistoryCore.js'
export const PRAYER_HISTORY_EVENT = 'prayer-history:changed'
const token = () => { try { return localStorage.getItem('token') } catch { return null } }
const store = createPrayerHistoryStore({
  storage: {
    get length() { return localStorage.length },
    key: i => localStorage.key(i),
    getItem: key => localStorage.getItem(key),
    setItem: (key, value) => localStorage.setItem(key, value),
    removeItem: key => localStorage.removeItem(key),
  },
  token, today: getLocalDateKey,
  online: () => navigator.onLine !== false,
  notify: () => window.dispatchEvent(new Event(PRAYER_HISTORY_EVENT)),
  async request(credential, id, dates) {
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), 8000)
    try {
      // Capture the credential; do not apply refresh headers from late responses.
      const res = await fetch(API_URL + '/auth/prayer-days', {
        method: dates.length ? 'POST' : 'GET',
        headers: { Authorization: 'Bearer ' + credential, ...(dates.length ? { 'Content-Type': 'application/json' } : {}) },
        ...(dates.length ? { body: JSON.stringify({ account_id: id, dates }) } : {}),
        cache: 'no-store', signal: controller.signal,
      })
      if (!res.ok) throw Error('Prayer history unavailable')
      return await res.json()
    } finally { clearTimeout(timeout) }
  },
})
export const readPrayerHistory = () => store.read()
export const syncPrayerHistory = () => store.sync()
export const clearPrayerHistoryCache = credential => store.clearCache(credential)
export function recordPrayerToday() {
  const saved = store.record()
  if (saved) void store.sync()
  return saved
}
export function startPrayerHistorySync() {
  const sync = () => { if (!document.hidden) void store.sync() }
  sync()
  const interval = window.setInterval(sync, 60000)
  window.addEventListener('online', sync)
  document.addEventListener('visibilitychange', sync)
  return () => {
    window.clearInterval(interval)
    window.removeEventListener('online', sync)
    document.removeEventListener('visibilitychange', sync)
  }
}

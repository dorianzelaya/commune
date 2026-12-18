import { mergePrayerDates, validPrayerDate } from './prayerHistory.js'

// Decode only for local storage partitioning. The API verifies the token.
export function prayerAccount(token) {
  try {
    const claims = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    const id = String(claims.user_id ?? claims.id ?? claims.sub ?? '')
    return /^[1-9]\d*$/.test(id) ? id : null
  } catch { return null }
}
const prefix = 'commune_prayer_days_v1:'
const cacheKey = id => prefix + id + ':confirmed'
const pendingPrefix = id => prefix + id + ':pending:'
const empty = () => ({ dates: [], pending: [], hasCache: false })

export function createPrayerHistoryStore({ storage, token, today, request, notify, online }) {
  const inFlight = new Map()
  const generations = new Map()
  function read(id = prayerAccount(token())) {
    if (!id) return empty()
    try {
      const pending = []
      for (let i = 0; i < storage.length; i++) {
        const key = storage.key(i)
        if (key?.startsWith(pendingPrefix(id))) pending.push(key.slice(pendingPrefix(id).length))
      }
      let confirmed = null
      try { confirmed = JSON.parse(storage.getItem(cacheKey(id)) || 'null') } catch { /* invalid cache */ }
      const hasCache = Array.isArray(confirmed) && confirmed.every(validPrayerDate)
      return { dates: mergePrayerDates(hasCache ? confirmed : [], pending),
        pending: mergePrayerDates(pending), hasCache }
    } catch { return empty() }
  }
  function record() {
    const id = prayerAccount(token())
    if (!id) return false
    try {
      const date = today()
      if (!validPrayerDate(date)) return false
      // Independent keys prevent tabs overwriting each other's pending dates.
      if (!read(id).dates.includes(date)) storage.setItem(pendingPrefix(id) + date, '1')
      notify()
      return true
    } catch { return false }
  }
  function sync() {
    const credential = token()
    const id = prayerAccount(credential)
    if (!id || !online()) return Promise.resolve(false)
    if (inFlight.has(id)) return inFlight.get(id)
    const generation = generations.get(id) ?? 0
    const active = () => prayerAccount(token()) === id && (generations.get(id) ?? 0) === generation
    const task = (async () => {
      try {
        while (active()) {
          const pending = read(id).pending.slice(0, 366)
          const result = await request(credential, id, pending)
          if (!active() || String(result?.account_id) !== id ||
              !Array.isArray(result.dates) || !result.dates.every(validPrayerDate)) return false
          const acknowledged = new Set(result.dates)
          const latest = read(id)
          const pendingSet = new Set(latest.pending)
          // Persist the acknowledged history before removing pending dates.
          storage.setItem(cacheKey(id), JSON.stringify(mergePrayerDates(
            result.dates, latest.dates.filter(d => !pendingSet.has(d)))))
          for (const date of pending) {
            if (acknowledged.has(date)) storage.removeItem(pendingPrefix(id) + date)
          }
          notify()
          if (!read(id).pending.length) return true
          if (pending.some(date => !acknowledged.has(date))) return false
        }
        return false
      } catch { return false }
    })()
    inFlight.set(id, task)
    task.finally(() => { if (inFlight.get(id) === task) inFlight.delete(id) })
    return task
  }
  function clearCache(credential) {
    const id = prayerAccount(credential)
    if (id) {
      generations.set(id, (generations.get(id) ?? 0) + 1)
      inFlight.delete(id)
      try { storage.removeItem(cacheKey(id)) } catch { /* blocked */ }
    }
    // Keep unacknowledged dates scoped to the original account.
  }
  return { read, record, sync, clearCache }
}

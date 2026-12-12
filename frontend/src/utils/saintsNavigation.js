// Canonical endpoint keys for the visible-link prefetch and route loader.
export function saintsQuery(path, fields) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(fields)) {
    if (value != null && value !== '') params.set(key, value)
  }
  return `${path}?${params}`
}

export function celebrationEndpoint(id, lang, profile) {
  return saintsQuery(`/celebrations/${encodeURIComponent(id)}`, { lang, profile })
}
export function directoryEndpoint(category, search, lang) {
  return saintsQuery('/search', { editorial: true, category, q: search.trim(), lang, limit: 100, offset: 0 })
}

export function prefetchTarget(href, lang, currentProfile) {
  if (typeof href !== 'string' || !href.startsWith('/saints-feasts/')) return null
  let url
  try { url = new URL(href, 'https://commune.invalid') } catch { return null }
  if (url.origin !== 'https://commune.invalid') return null
  const profileParam = url.searchParams.get('profile')
  const profile = ['us_ascension_sunday', 'us_ascension_thursday'].includes(profileParam) ? profileParam : currentProfile
  const match = url.pathname.match(/^\/saints-feasts\/(celebrations|identities)\/([^/]+)\/?$/)
  if (match) {
    let id
    try { id = decodeURIComponent(match[2]) } catch { return null }
    if (id.length > 120 || !/^[a-z][a-z0-9_-]*(?::[a-z][a-z0-9_-]*)?$/.test(id)) return null
    return { path: match[1] === 'celebrations' ? celebrationEndpoint(id, lang, profile) :
      saintsQuery(`/identities/${encodeURIComponent(id)}`, { lang }), allPages: false, profile }
  }
  const category = url.pathname.match(/^\/saints-feasts\/directory\/(saints|lord|marian|other)\/?$/)?.[1]
  if (category) return { path: directoryEndpoint(category, '', lang), allPages: true, profile }
  return null
}

// Only nearby links enter the queue. A change of screen cancels queued
// speculation, not requests already shared with an actual navigation.
export function createPrefetchQueue(run, concurrency = 2, maxQueued = 8) {
  const queued = new Map()
  const running = new Set()
  let closed = false
  function pump() {
    while (!closed && running.size < concurrency && queued.size) {
      const [key, value] = queued.entries().next().value
      queued.delete(key)
      running.add(key)
      Promise.resolve().then(() => run(value)).catch(() => {}).finally(() => {
        running.delete(key)
        pump()
      })
    }
  }
  return {
    add(key, value) {
      if (closed || queued.has(key) || running.has(key)) return
      if (queued.size >= maxQueued) queued.delete(queued.keys().next().value)
      queued.set(key, value)
      pump()
    },
    remove(key) { queued.delete(key) },
    close() { closed = true; queued.clear() },
  }
}

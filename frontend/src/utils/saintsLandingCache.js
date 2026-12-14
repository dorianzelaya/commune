// Only cache complete, approved daily snapshots. Keys include civil date,
// language and calendar preference. Nothing is persisted across app launches.
export const LANDING_TTL = 5 * 60 * 1000

export function createLandingCache(now = Date.now, ttl = LANDING_TTL, maxEntries = 4) {
  const entries = new Map()
  function peek(key) {
    const entry = entries.get(key)
    if (!entry?.data || entry.expires <= now()) return null
    // Retain recently visited entries when scrolling through long lists.
    entries.delete(key)
    entries.set(key, entry)
    return entry.data
  }
  function trim(protect) {
    while (entries.size > maxEntries) {
      const oldest = [...entries].find(([k, v]) => k !== protect && !v.pending)
      if (!oldest) break
      entries.delete(oldest[0])
    }
  }
  function seed(key, data) {
    if (entries.get(key)?.pending) return
    entries.delete(key)
    entries.set(key, { data, expires: now() + (data.artwork_unavailable ? Math.min(ttl, 15000) : ttl) })
    trim(key)
  }
  function load(key, fetchSnapshot) {
    const ready = peek(key)
    if (ready) return Promise.resolve(ready)
    const existing = entries.get(key)
    if (existing?.pending) return existing.pending
    const entry = {}
    entries.delete(key)
    entries.set(key, entry)
    trim(key)
    entry.pending = Promise.resolve().then(fetchSnapshot).then(data => {
      entry.data = data
      // Failed artwork stays a consistent cross fallback for this opening,
      // but retry sooner on a subsequent opening or foreground refresh.
      entry.expires = now() + (data.artwork_unavailable ? Math.min(ttl, 15000) : ttl)
      return data
    }).catch(error => {
      if (entries.get(key) === entry) entries.delete(key)
      throw error
    }).finally(() => { entry.pending = null; trim(key) })
    return entry.pending
  }
  function invalidateRelease(release) {
    for (const [key, entry] of entries) {
      if (entry.data && entry.data.meta.release_id !== release) entries.delete(key)
    }
  }
  return { peek, load, seed, invalidateRelease, forget: key => entries.delete(key), clear: () => entries.clear() }
}

// Prepare the same local asset that the figure renders, including intrinsic
// dimensions. A bounded failure returns the cross, never a half-loaded figure.
export function prepareLandingArtwork(artwork, {
  createImage = () => new Image(),
  origin = globalThis.location?.origin,
  timeoutMs = 3500,
} = {}) {
  if (artwork?.state !== 'approved_asset' || typeof artwork.url !== 'string' ||
      !artwork.url.startsWith('/') || artwork.url.startsWith('//')) return Promise.resolve(null)
  let url
  try {
    url = new URL(artwork.url, origin)
    if (url.origin !== origin) return Promise.resolve(null)
  } catch { return Promise.resolve(null) }
  return new Promise(resolve => {
    let img
    let timer
    let settled = false
    function finish(value) {
      if (settled) return
      settled = true
      clearTimeout(timer)
      if (img) { img.onload = null; img.onerror = null }
      resolve(value)
    }
    try {
      img = createImage()
      timer = setTimeout(() => finish(null), timeoutMs)
      img.onerror = () => finish(null)
      img.onload = async () => {
        try {
          if (typeof img.decode === 'function') await img.decode()
          if (!img.naturalWidth || !img.naturalHeight) return finish(null)
          finish({ ...artwork, width: img.naturalWidth, height: img.naturalHeight })
        } catch { finish(null) }
      }
      img.src = url.href
    } catch { finish(null) }
  })
}

export async function prepareLandingSnapshot(data, getArtwork, preload = prepareLandingArtwork, getSeasonalArtwork = () => null) {
  const artwork = data.featured_article ? getArtwork(data.featured_article) : getSeasonalArtwork(data)
  const prepared = await preload(artwork)
  return { ...data,
    featured_artwork: data.featured_article ? prepared : null,
    seasonal_artwork: data.featured_article ? null : prepared,
    artwork_unavailable: artwork?.state === 'approved_asset' && !prepared }
}

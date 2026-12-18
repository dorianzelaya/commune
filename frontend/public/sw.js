// Service worker: offline support that cannot pin users to an old build.
//
// WHAT WAS WRONG BEFORE
//
// 1. The fetch handler bailed on any URL containing "railway.app". The
//    backend is on railway.app, but so is the frontend, so the guard
//    matched every request and nothing was ever served from the cache.
//    The app shipped a service worker and had no offline support at all.
//
// 2. The handler was `cached || fetch(request)`, cache-first with no
//    revalidation, and index.html was precached. index.html is what names
//    the hashed JS bundle. So the moment caching actually worked, every
//    installed user would be pinned to the build they first installed and
//    would never see an update unless CACHE_NAME was bumped by hand on
//    every deploy. That is unfixable remotely once an app is on a store.
//
// THE STRATEGY
//
// Requests are split by what they are, because HTML and hashed assets
// have opposite correct answers:
//
//   navigations (HTML)  Give the network a short head start. On a slow
//                       connection, open the last complete shell and
//                       prepare any update for the next navigation.
//
//   /assets/*           cache-first. Vite fingerprints these filenames,
//                       so a given URL's contents never change. A new
//                       build means new filenames, which miss the cache
//                       and are fetched. Safe to keep forever.
//
//   other same-origin   stale-while-revalidate. Icons, images, manifest:
//                       serve instantly from cache, refresh in the
//                       background so a replaced icon lands next time.
//
//   cross-origin        not handled at all, so it goes straight to the
//                       network. That is the API and anything else off
//                       this origin. Comparing origins rather than
//                       matching on a domain substring is what fixes the
//                       original bug.
//
// Because HTML is network-first and assets are content-addressed,
// correctness no longer depends on remembering to bump the version below.
// It only controls when old caches are discarded.

const CACHE_NAME = 'catholic-companion-v22'
const SHELL_WAIT_MS = 800

// The shell. Enough to render offline; hashed assets join the cache as
// they are requested, which happens on the first online load.
const STATIC_ASSETS = [
  '/manifest.json',
  '/favicon.svg',
]

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_NAME).then(async cache => {
    const shell = await fetch('/index.html', { cache: 'reload' })
    await Promise.all([cache.addAll(STATIC_ASSETS.map(path => new Request(path, { cache: 'reload' }))), cacheShell(cache, shell)])
  }))
  self.skipWaiting()
})

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => Promise.all(
      keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))
    ))
  )
  self.clients.claim()
})

// Only store responses we can actually reuse. An opaque cross-origin
// response or an error page in the cache is worse than a cache miss.
function isCacheable(response) {
  return response && response.ok && response.type === 'basic'
}

async function putInCache(request, response) {
  const cache = await caches.open(CACHE_NAME)
  await cache.put(request, response)
}

// Store the HTML only after its fingerprinted entry files are ready.
// Otherwise the next offline open could have new HTML and missing JS.
async function cacheShell(cache, response) {
  if (!isCacheable(response) || !response.headers.get('Content-Type')?.includes('text/html')) return
  const html = await response.clone().text()
  const assets = [...new Set([...html.matchAll(/(?:src|href)="(\/assets\/[^" ]+)"/g)].map(match => match[1]))]
  if (!assets.length) return
  await Promise.all(assets.map(async asset => {
    if (!await cache.match(asset)) await cache.add(asset)
  }))
  await cache.put('/index.html', response)
}

function navigate(event) {
  const cache = caches.open(CACHE_NAME)
  const network = fetch(event.request, { cache: 'no-cache' }).catch(() => null)
  event.waitUntil(Promise.all([network, cache]).then(([response, store]) => {
    if (response) return cacheShell(store, response.clone())
  }).catch(() => {}))

  return cache.then(async store => {
    const shell = await store.match('/index.html')
    const online = network.then(response => {
      if (response?.ok) return response
      return shell || response || new Response('Offline', { status: 503 })
    })
    if (!shell) return online
    let timeout
    const deadline = new Promise(resolve => { timeout = setTimeout(() => resolve(shell), SHELL_WAIT_MS) })
    return Promise.race([online, deadline]).finally(() => clearTimeout(timeout))
  })
}

// Fingerprinted assets: the URL identifies the contents, so a hit is
// always correct and never needs revalidating.
async function cacheFirst(request) {
  const cached = await caches.match(request)
  if (cached) return cached

  const response = await fetch(request)
  if (isCacheable(response)) putInCache(request, response.clone())
  return response
}

// Everything else same-origin: answer from cache immediately if we can,
// and refresh in the background either way.
async function staleWhileRevalidate(request) {
  const cached = await caches.match(request)

  const network = fetch(request)
    .then(response => {
      if (isCacheable(response)) putInCache(request, response.clone())
      return response
    })
    .catch(() => null)

  if (cached) return cached

  const response = await network
  return response || new Response('Offline', { status: 503 })
}

self.addEventListener('fetch', event => {
  // Artwork never changes under a given name, so serve it from the cache
  // and do not revalidate: that background request is what makes the
  // timeline and the popes flicker every time they are opened.
  {
    const url = new URL(event.request.url)
    if (url.origin === self.location.origin &&
        (url.pathname.startsWith('/life/') ||
         url.pathname.startsWith('/timeline/') || url.pathname.startsWith('/popes/') ||
         url.pathname.startsWith('/doctrine/'))) {
      event.respondWith(
        caches.match(event.request).then(hit => hit || fetch(event.request).then(res => {
          const copy = res.clone()
          caches.open(CACHE_NAME).then(c => c.put(event.request, copy))
          return res
        }))
      )
      return
    }
  }

  const { request } = event

  if (request.method !== 'GET') return

  const url = new URL(request.url)

  // Cross-origin, the API included. Left entirely alone.
  if (url.origin !== self.location.origin) return

  // Never cache private account data, even with a same-origin API proxy.
  if (request.headers.has('Authorization') || url.pathname.startsWith('/auth/')) return

  // The release gate and its content must always reach the server. This
  // matters when a local or installed build uses a same-origin API proxy.
  if (url.pathname.startsWith('/api/v1/saints-feasts/')) return

  const isNavigation =
    request.mode === 'navigate' || request.destination === 'document'

  if (isNavigation) {
    event.respondWith(navigate(event))
    return
  }

  // Installed Android apps can cache manifest chrome colors. Prefer the
  // current manifest online; keep the previous one only for offline use.
  if (url.pathname === '/manifest.json') {
    event.respondWith((async () => {
      try {
        const response = await fetch(request, { cache: 'no-cache' })
        if (isCacheable(response)) {
          await putInCache(request, response.clone())
          return response
        }
      } catch { /* offline */ }
      return await caches.match(request) || new Response('Offline', { status: 503 })
    })())
    return
  }

  if (url.pathname.startsWith('/assets/')) {
    event.respondWith(cacheFirst(request))
    return
  }

  event.respondWith(staleWhileRevalidate(request))
})

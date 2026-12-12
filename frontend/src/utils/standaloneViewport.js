// WebKit #244264: opening an external site from a Home Screen app may
// leave viewport-relative block sizes reduced after dismissing the site.
// Only retain an actually measured pre-link height, never screen.height:
// the latter includes OS chrome outside the app's usable layout.
export function retainedShellHeight(saved, current) {
  if (!saved || !current || current.editing || saved.screenKey !== current.screenKey ||
      Math.abs(saved.width-current.width)>2) return null
  return saved.height > 0 ? saved.height : null
}

export function installStandaloneViewportGuard(win = window, doc = document) {
  const standalone = win.navigator.standalone === true || win.matchMedia('(display-mode: standalone)').matches
  if (!standalone || !/iPhone|iPod/.test(win.navigator.userAgent)) return () => {}
  const root = doc.documentElement
  const property = '--standalone-return-height'
  let saved = null
  let frame = 0
  const timers = new Set()

  function measure() {
    const shell = doc.querySelector('.app-shell')
    return {
      screenKey: `${win.screen.width}x${win.screen.height}:${win.screen.orientation?.type ?? win.orientation ?? ''}`,
      width: shell?.clientWidth ?? win.innerWidth,
      height: shell?.clientHeight ?? win.innerHeight,
      editing: Boolean(doc.activeElement?.closest('input, textarea, select, [contenteditable="true"]')),
    }
  }

  function sync() {
    const current = measure()
    if (saved && (saved.screenKey !== current.screenKey || Math.abs(saved.width-current.width)>2)) saved = null
    const height = retainedShellHeight(saved, current)
    if (height) root.style.setProperty(property, `${height}px`)
    else root.style.removeProperty(property)
  }

  function resync() {
    if (doc.visibilityState === 'hidden') return
    sync()
    if (frame) win.cancelAnimationFrame(frame)
    frame = win.requestAnimationFrame(() => { frame = 0; sync() })
    for (const timer of timers) win.clearTimeout(timer)
    timers.clear()
    for (const delay of [120, 350, 800]) {
      const timer = win.setTimeout(() => { timers.delete(timer); sync() }, delay)
      timers.add(timer)
    }
  }

  function captureExternalLink(event) {
    const link = event.target?.closest?.('a[href]')
    if (!link || event.defaultPrevented) return
    let url
    try { url = new URL(link.href, win.location.href) } catch { return }
    if (!['http:', 'https:'].includes(url.protocol) || url.origin === win.location.origin) return
    const current = measure()
    if (current.editing || current.height <= 0) return
    // Keep the last good measurement on this orientation even if another
    // external link is opened while WebKit is still reporting a short viewport.
    const previous = retainedShellHeight(saved, current)
    saved = { ...current, height: Math.max(previous ?? 0, current.height) }
    sync()
  }

  doc.addEventListener('click', captureExternalLink, true)
  doc.addEventListener('visibilitychange', resync)
  doc.addEventListener('focusin', resync)
  doc.addEventListener('focusout', resync)
  win.addEventListener('focus', resync)
  win.addEventListener('pageshow', resync)
  win.addEventListener('resize', resync)
  win.addEventListener('orientationchange', resync)
  win.visualViewport?.addEventListener('resize', resync)
  return () => {
    doc.removeEventListener('click', captureExternalLink, true)
    doc.removeEventListener('visibilitychange', resync)
    doc.removeEventListener('focusin', resync)
    doc.removeEventListener('focusout', resync)
    win.removeEventListener('focus', resync)
    win.removeEventListener('pageshow', resync)
    win.removeEventListener('resize', resync)
    win.removeEventListener('orientationchange', resync)
    win.visualViewport?.removeEventListener('resize', resync)
    if (frame) win.cancelAnimationFrame(frame)
    for (const timer of timers) win.clearTimeout(timer)
    root.style.removeProperty(property)
  }
}

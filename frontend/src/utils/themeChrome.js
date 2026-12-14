// Keep browser/PWA system chrome in the active theme, not the gold accent.
// Observe the root because theme changes can come from settings, account sync,
// or the liturgical calendar, and may occur without a route change.
export function installThemeChrome(win = window, doc = document) {
  const root = doc.documentElement
  const meta = doc.querySelector('meta[name="theme-color"]')
  if (!meta) return () => {}
  function sync() {
    const color = win.getComputedStyle(root).getPropertyValue('--page-deep').trim()
    if (/^#[0-9a-f]{6}$/i.test(color) && meta.getAttribute('content') !== color) {
      meta.setAttribute('content', color)
    }
  }
  const observer = new win.MutationObserver(sync)
  observer.observe(root, { attributes: true, attributeFilter: ['data-color'] })
  win.addEventListener('pageshow', sync)
  doc.addEventListener('visibilitychange', sync)
  sync()
  return () => {
    observer.disconnect()
    win.removeEventListener('pageshow', sync)
    doc.removeEventListener('visibilitychange', sync)
  }
}

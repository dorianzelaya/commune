import { useLayoutEffect, useRef } from 'react'

// Tabs swap instantly. This used to cross-fade through AnimatePresence
// with mode="wait", which runs the outgoing page's exit animation to
// completion before the incoming page starts: two 80ms fades with an
// empty frame of page background in between, which reads as a flicker
// rather than as a transition. Native tab bars do not animate this.
function PageTransition({ children }) {
  const ref = useRef(null)

  // The page header is overlaid on top of the scrolling content so that
  // content passes underneath its frosted glass. Header heights differ per
  // page (back button, eyebrow, title, subtitle), so measure rather than
  // hardcode, and publish the value as --header-h for the CSS to pad with.
  //
  // useLayoutEffect, not useEffect: on a fresh mount the first painted
  // frame would otherwise have no --header-h and the content would sit
  // under the header for a frame before jumping down.
  useLayoutEffect(() => {
    const root = ref.current
    if (!root) return

    const header = root.querySelector('.page-header, .home-header')
    const page = root.querySelector('.page')
    if (!header || !page) return

    // Floor, never round. offsetHeight rounds, and a header that really
    // measures 109.1875px reports 109 on one screen and 110 on the next.
    // --header-h is the line other elements park against, so a value a
    // fraction of a pixel TALLER than the header opens a hairline under
    // it with the scrolling content showing through. Flooring puts that
    // fraction inside the header, which paints over it.
    const apply = () => {
      const h = Math.floor(header.getBoundingClientRect().height)
      page.style.setProperty('--header-h', `${h}px`)
    }

    apply()

    // border-box, not the default content box. A header whose border or
    // padding changes keeps the same content box, so the default would
    // never fire and --header-h would sit a pixel wrong for the life of
    // the page.
    const observer = new ResizeObserver(apply)
    observer.observe(header, { box: 'border-box' })
    return () => observer.disconnect()
  })

  return (
    <div
      ref={ref}
      style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}
    >
      {children}
    </div>
  )
}

export default PageTransition

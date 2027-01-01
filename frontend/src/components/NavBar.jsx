import { useNavigate, useLocation } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { gestureIntent, indicatorAt, tabCenter, smoothDragCenter } from '../utils/navIndicatorDrag.js'

const ICONS = {
  Home: (
    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 9.5L12 3l9 6.5V20a1 1 0 01-1 1H5a1 1 0 01-1-1V9.5z"/>
      <path d="M9 21V12h6v9"/>
    </svg>
  ),
  Readings: (
    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 6s1.5-2 5-2 5 2 5 2v14s-1.5-1-5-1-5 1-5 1V6z"/>
      <path d="M12 6s1.5-2 5-2 5 2 5 2v14s-1.5-1-5-1-5 1-5 1V6z"/>
    </svg>
  ),
  Bible: (
    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 4.5A2.5 2.5 0 0 1 6.5 2H20v18H6.5A2.5 2.5 0 0 0 4 22.5V4.5z"/>
      <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>
      <line x1="12" y1="6.5" x2="12" y2="12"/>
      <line x1="9.5" y1="9.25" x2="14.5" y2="9.25"/>
    </svg>
  ),
  Seek: (
    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="11" cy="11" r="7"/>
      <line x1="16.2" y1="16.2" x2="21" y2="21"/>
    </svg>
  ),
  Profile: (
    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/>
      <circle cx="12" cy="7" r="4"/>
    </svg>
  ),
}

function NavBar() {
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const location = useLocation()
  const pathname = location.pathname === '/' ? '/home' : location.pathname
  const [indicatorStyle, setIndicatorStyle] = useState({ opacity: 0 })
  const [ready, setReady] = useState(false)
  const tabRefs = useRef([])
  const navRef = useRef(null)
  const gesture = useRef(null)
  const suppressedClick = useRef(null)
  const [dragPreview, setDragPreview] = useState(null)

  const tabs = [
    { label: 'Home',     path: '/home'     },
    { label: 'Readings', path: '/readings' },
    { label: 'Bible',    path: '/bible'    },
    { label: 'Seek',     path: '/struggle' },
    { label: 'Profile',  path: '/profile'  },
  ]

  const activeIndex = tabs.findIndex(tab => tab.path === pathname)

  function measureTabs() {
    return tabRefs.current.slice(0,tabs.length).map(el=>el && ({left:el.offsetLeft,width:el.offsetWidth}))
  }
  function styleFor(tab) {
    return {transform:'translateX('+tab.left+'px)',width:tab.width+'px',opacity:1}
  }
  function releaseGesture(cancelled=false) {
    const g=gesture.current
    if(!g) return
    gesture.current=null
    if(g.holdTimer!=null) window.clearTimeout(g.holdTimer)
    if(g.frame!=null) window.cancelAnimationFrame(g.frame)
    if(cancelled || g.mode!=='tap') suppressedClick.current={index:g.index,until:Date.now()+800}
    if(g.handle.hasPointerCapture?.(g.pointerId)) {
      try {g.handle.releasePointerCapture(g.pointerId)} catch { /* already released */ }
    }
    setDragPreview(null)
  }
  useLayoutEffect(()=>{
    releaseGesture(true)
    function align() {
      const tab=measureTabs()[activeIndex]
      if(tab) setIndicatorStyle(styleFor(tab))
      else setIndicatorStyle(prev=>({...prev,opacity:0}))
    }
    align()
    const frame=requestAnimationFrame(()=>setReady(true))
    const resize=()=>{releaseGesture(true);align()}
    window.addEventListener('resize',resize)
    const observer=typeof ResizeObserver==='function'?new ResizeObserver(()=>{
      const g=gesture.current, measured=measureTabs()
      if(g && measured.every(Boolean) && measured.some((tab,i)=>tab.left!==g.tabs[i]?.left || tab.width!==g.tabs[i]?.width)) releaseGesture(true)
      align()
    }):null
    if(navRef.current) observer?.observe(navRef.current)
    return ()=>{
      cancelAnimationFrame(frame)
      window.removeEventListener('resize',resize)
      observer?.disconnect()
    }
  },[activeIndex,location.pathname,lang])

  useEffect(()=>{
    const cancel=()=>releaseGesture(true)
    const hidden=()=>{if(document.hidden) cancel()}
    window.addEventListener('blur',cancel)
    document.addEventListener('visibilitychange',hidden)
    return ()=>{
      window.removeEventListener('blur',cancel)
      document.removeEventListener('visibilitychange',hidden)
      const g=gesture.current
      gesture.current=null
      if(g?.holdTimer!=null) window.clearTimeout(g.holdTimer)
      if(g?.frame!=null) window.cancelAnimationFrame(g.frame)
      if(g?.handle.hasPointerCapture?.(g.pointerId)) {
        try {g.handle.releasePointerCapture(g.pointerId)} catch { /* unmounted */ }
      }
    }
  },[])

  function beginDrag(event,index) {
    if(!event.isPrimary || event.button!==0 || gesture.current) return
    suppressedClick.current=null
    const measured=measureTabs()
    if(measured.length!==tabs.length || measured.some(tab=>!tab || !tab.width)) return
    const handle=event.currentTarget
    try {handle.setPointerCapture(event.pointerId)} catch {return}
    const g={pointerId:event.pointerId,handle,index,tabs:measured,startX:event.clientX,startY:event.clientY,mode:'tap',center:tabCenter(measured[index]),holdTimer:null,frame:null,lastTime:null}
    g.visualCenter=g.center
    g.targetCenter=g.center
    g.reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches
    gesture.current=g
    function lift() {
      g.holdTimer=null
      if(gesture.current!==g || g.mode!=='tap') return
      setDragPreview({...indicatorAt(g.tabs,g.center),moving:false})
    }
    // The selected glass lens lifts as soon as it is grabbed, even
    // before the finger moves. Brief taps on other tabs stay unchanged.
    if(index===activeIndex) lift()
    else g.holdTimer=window.setTimeout(lift,120)
  }
  function animateDrag(g,time) {
    if(gesture.current!==g || g.mode!=='drag') return
    const elapsed=g.lastTime===null?16.67:Math.min(64,time-g.lastTime)
    g.lastTime=time
    g.visualCenter=smoothDragCenter(g.visualCenter,g.targetCenter,elapsed)
    setDragPreview({...indicatorAt(g.tabs,g.visualCenter),moving:true})
    if(g.visualCenter===g.targetCenter) {g.frame=null;g.lastTime=null}
    else g.frame=window.requestAnimationFrame(next=>animateDrag(g,next))
  }
  function moveDrag(event) {
    const g=gesture.current
    if(!g || g.pointerId!==event.pointerId || g.mode==='cancel') return
    const dx=event.clientX-g.startX,dy=event.clientY-g.startY
    if(g.mode==='tap') g.mode=gestureIntent(dx,dy)
    if(g.mode==='cancel') {releaseGesture(true);return}
    if(g.mode!=='drag') return
    if(g.holdTimer!=null) {window.clearTimeout(g.holdTimer);g.holdTimer=null}
    // Clamp the target before damping, so dragging beyond an edge never
    // creates a long dead zone when the finger reverses direction.
    const target=indicatorAt(g.tabs,g.center+dx)
    g.targetCenter=tabCenter(target)
    if(g.reducedMotion) {
      g.visualCenter=g.targetCenter
      setDragPreview({...target,moving:true})
    } else if(g.frame===null) {
      g.frame=window.requestAnimationFrame(time=>animateDrag(g,time))
    }
  }
  function endDrag(event) {
    const g=gesture.current
    if(!g || g.pointerId!==event.pointerId) return
    if(g.mode==='tap') g.mode=gestureIntent(event.clientX-g.startX,event.clientY-g.startY)
    const target=g.mode==='drag'?indicatorAt(g.tabs,g.center+event.clientX-g.startX):null
    releaseGesture()
    if(!target) return
    setIndicatorStyle(styleFor(g.tabs[target.index]))
    const tab=tabs[target.index]
    // Returning to the original category must not reset its reader.
    if(tab.path!==pathname) navigate(tab.path)
  }
  function cancelDrag(event) {
    if(gesture.current?.pointerId===event.pointerId) releaseGesture(true)
  }
  function clickTab(event,tab,index) {
    const suppressed=suppressedClick.current
    suppressedClick.current=null
    if(suppressed?.index===index && Date.now()<=suppressed.until &&
       (event.detail!==0 || event.nativeEvent?.pointerType)) return
    handleTabClick(tab)
  }

  function handleTabClick(tab) {
    if (tab.path === '/bible' && location.pathname === '/bible') {
      // Same approach as Rosary and Profile: let the page reset itself. The
      // old version checked localStorage to decide whether to act, which
      // broke when the reader was opened from Seek, since preview mode never
      // writes those keys. Bible.jsx knows what view it is on; NavBar does
      // not, and should not have to guess.
      if (location.hash === '#saved' || location.hash.startsWith('#saved/')) {
        navigate('/bible',{replace:true,state:{bibleHome:true}})
      } else window.dispatchEvent(new CustomEvent('bible:reset'))
      return
    }

    if (tab.path === '/struggle' && location.pathname === '/struggle') {
      // Back to the directory from a passage or a search, the same way the
      // Bible and Profile tabs reset their own pages.
      window.dispatchEvent(new CustomEvent('seek:reset'))
      return
    }

    if (tab.path === '/profile' && location.pathname === '/profile') {
      // Already inside Profile — fire a custom event so Profile.jsx
      // can reset its view state without prop drilling or a remount
      window.dispatchEvent(new CustomEvent('profile:reset'))
      return
    }

    // Any other same-tab tap — do nothing
    if (tab.path === pathname) return

    navigate(tab.path)
  }

  return (
    <nav ref={navRef} className={'navbar'+(dragPreview?' is-held':'')+(dragPreview?.moving?' is-dragging':'')}>
      <div
        className={`nav-indicator ${ready ? 'animate' : ''}`}
        style={dragPreview ? styleFor(dragPreview) : indicatorStyle}
        aria-hidden="true"
      >
        <div className="nav-indicator-material" />
      </div>
      <div className="nav-sheen" aria-hidden="true" />
      {tabs.map((tab, i) => {
        const isActive = pathname === tab.path
        const isHighlighted = dragPreview ? dragPreview.index === i : isActive
        return (
          <button
            key={tab.path}
            ref={el => { tabRefs.current[i] = el }}
            type="button"
            className={'nav-item '+(isHighlighted?'active':'')}
            aria-current={isActive?'page':undefined}
            onPointerDown={event=>beginDrag(event,i)}
            onPointerMove={moveDrag}
            onPointerUp={endDrag}
            onPointerCancel={cancelDrag}
            onLostPointerCapture={cancelDrag}
            onKeyDown={()=>{suppressedClick.current=null}}
            onClick={event=>clickTab(event,tab,i)}
          >
            <span className="nav-icon">{ICONS[tab.label]}</span>
            {/* label stays English as the identifier for ICONS and the
                route logic; only what the user reads is translated. */}
            <span className="nav-label">{t(`nav.${tab.label.toLowerCase()}`)}</span>
          </button>
        )
      })}
    </nav>
  )
}

export default NavBar

import { useEffect,useRef,useState } from 'react'
import { dragLayout,rowDragOffset,edgeScrollSpeed } from './routineReorder.js'

// Keep DOM order unchanged until drop so pointer capture survives.
export function useRoutineReorder({disabled,onReorder}) {
  const listRef=useRef(null)
  const gesture=useRef(null)
  const suppressClick=useRef(false)
  const [preview,setPreview]=useState(null)

  function measure(g) {
    const list=listRef.current
    if(!list) return null
    const nodes=Array.from(list.children)
    const from=nodes.findIndex(node=>node.dataset.practiceId===g.id)
    if(from<0) return null
    const rows=nodes.map(node=>({top:node.offsetTop,height:node.offsetHeight}))
    return dragLayout(rows,from,g.y-list.getBoundingClientRect().top,g.grabOffset)
  }
  function update(g) {
    const layout=measure(g)
    if(!layout) return
    g.layout=layout
    setPreview({id:g.id,...layout})
  }
  function tick(g) {
    if(gesture.current!==g || !g.active) return
    const scroller=g.scroller
    if(scroller) {
      const rect=scroller.getBoundingClientRect()
      const speed=edgeScrollSpeed(g.y,Math.max(0,rect.top),Math.min(window.innerHeight,rect.bottom))
      if(speed) {
        const before=scroller.scrollTop
        scroller.scrollTop+=speed
        if(scroller.scrollTop!==before) update(g)
      }
    }
    g.raf=window.requestAnimationFrame(()=>tick(g))
  }
  function finish(commit=false,event) {
    const g=gesture.current
    if(!g || (event && event.pointerId!==g.pointerId)) return
    if(commit && g.active && event) {
      g.y=event.clientY
      g.layout=measure(g)
    }
    gesture.current=null
    if(g.raf!==null) window.cancelAnimationFrame(g.raf)
    if(g.active) suppressClick.current=true
    setPreview(null)
    if(g.handle.hasPointerCapture?.(g.pointerId)) {
      try {g.handle.releasePointerCapture(g.pointerId)} catch { /* already released */ }
    }
    if(commit && g.active && g.layout && g.layout.from!==g.layout.to) onReorder(g.id,g.layout.to)
  }
  useEffect(()=>{if(disabled) finish()},[disabled])
  useEffect(()=>{
    const cancel=()=>finish()
    const hidden=()=>{if(document.hidden) cancel()}
    window.addEventListener('blur',cancel)
    document.addEventListener('visibilitychange',hidden)
    return ()=>{
      window.removeEventListener('blur',cancel)
      document.removeEventListener('visibilitychange',hidden)
      const g=gesture.current
      gesture.current=null
      if(g?.raf!=null) window.cancelAnimationFrame(g.raf)
      if(g?.handle.hasPointerCapture?.(g.pointerId)) {
        try {g.handle.releasePointerCapture(g.pointerId)} catch { /* unmounted */ }
      }
    }
  },[])
  function gripProps(id,onTap) {
    return {
      onPointerDown(event) {
        if(disabled || gesture.current || !event.isPrimary || event.button!==0) return
        const handle=event.currentTarget
        const row=handle.closest('[data-practice-id]')
        if(!row || !listRef.current) return
        suppressClick.current=false
        try {handle.setPointerCapture(event.pointerId)} catch {return}
        gesture.current={id,handle,pointerId:event.pointerId,startY:event.clientY,y:event.clientY,
          grabOffset:event.clientY-row.getBoundingClientRect().top,active:false,raf:null,layout:null,
          scroller:listRef.current.closest('.page-content')}
      },
      onPointerMove(event) {
        const g=gesture.current
        if(!g || g.pointerId!==event.pointerId) return
        g.y=event.clientY
        if(!g.active && Math.abs(g.y-g.startY)>=5) {
          g.active=true
          g.raf=window.requestAnimationFrame(()=>tick(g))
        }
        if(g.active) update(g)
      },
      onPointerUp:event=>finish(true,event),
      onPointerCancel:event=>finish(false,event),
      onLostPointerCapture:event=>finish(false,event),
      onClick(event) {
        if(suppressClick.current && event.detail!==0) {suppressClick.current=false;return}
        suppressClick.current=false
        if(!disabled) onTap()
      },
      onKeyDown(event) {
        if(event.key==='Escape' && gesture.current) {event.preventDefault();finish()}
      },
    }
  }
  function rowProps(id,index) {
    return {
      'data-practice-id':id,
      className:'routine-order-item'+(preview?.id===id?' is-dragged':preview?' is-reordering':''),
      style:preview?{transform:'translateY('+rowDragOffset(index,preview)+'px)'}:undefined,
    }
  }
  return {listRef,gripProps,rowProps,dragging:!!preview}
}

// Coordinates are relative to the navbar's positioned padding box.
export const tabCenter = tab => tab.left + tab.width / 2
export function gestureIntent(dx,dy,threshold=6) {
  if(Math.max(Math.abs(dx),Math.abs(dy))<threshold) return 'tap'
  return Math.abs(dx)>Math.abs(dy)?'drag':'cancel'
}
export function indicatorAt(tabs,center) {
  if(!tabs.length || !Number.isFinite(center)) return null
  const x=Math.max(tabCenter(tabs[0]),Math.min(tabCenter(tabs[tabs.length-1]),center))
  let index=0
  for(let i=1;i<tabs.length;i++) {
    if(Math.abs(tabCenter(tabs[i])-x)<Math.abs(tabCenter(tabs[index])-x)) index=i
  }
  let width=tabs[index].width
  for(let i=0;i<tabs.length-1;i++) {
    const a=tabCenter(tabs[i]),b=tabCenter(tabs[i+1])
    if(x>=a && x<=b && b>a) {
      width=tabs[i].width+(tabs[i+1].width-tabs[i].width)*(x-a)/(b-a)
      break
    }
  }
  return {index,left:x-width/2,width}
}

// Time-based damping, independent of display refresh rate. No multiplier
// on finger distance: the destination remains exactly the intended tab.
export const DRAG_RESPONSE_MS = 95
export function smoothDragCenter(current,target,elapsed) {
  if(Math.abs(target-current)<0.25) return target
  const alpha=1-Math.exp(-Math.max(0,elapsed)/DRAG_RESPONSE_MS)
  return current+(target-current)*alpha
}

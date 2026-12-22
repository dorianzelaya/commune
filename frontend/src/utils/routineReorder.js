// Insertion, not a swap: intervening practices keep their relative order.
export function reorderPractice(items,id,to) {
  const from=items.findIndex(p=>p.id===id)
  if(from<0 || !Number.isInteger(to) || to<0 || to>=items.length || from===to) return items
  const next=[...items]
  const [item]=next.splice(from,1)
  next.splice(to,0,item)
  return next
}
// Use the moving edge rather than center of the dragged row, so even
// a tall expanded practice can reach either end of the list.
export function dragLayout(rows,from,pointerY,grabOffset) {
  const row=rows[from]
  if(!row) return null
  const last=rows[rows.length-1]
  const top=Math.max(rows[0].top,Math.min(last.top+last.height-row.height,pointerY-grabOffset))
  let to=from
  if(top>row.top) {
    while(to<rows.length-1 && top+row.height>rows[to+1].top+rows[to+1].height/2) to++
  } else if(top<row.top) {
    while(to>0 && top<rows[to-1].top+rows[to-1].height/2) to--
  }
  return {from,to,offset:top-row.top,height:row.height}
}
export function rowDragOffset(index,layout) {
  if(!layout) return 0
  const {from,to,offset,height}=layout
  if(index===from) return offset
  if(from<to && index>from && index<=to) return -height
  if(from>to && index>=to && index<from) return height
  return 0
}
export function edgeScrollSpeed(y,top,bottom) {
  const edge=Math.min(64,(bottom-top)/3)
  if(edge<=0) return 0
  if(y<top+edge) return -Math.ceil(18*Math.min(1,(top+edge-y)/edge))
  if(y>bottom-edge) return Math.ceil(18*Math.min(1,(y-bottom+edge)/edge))
  return 0
}

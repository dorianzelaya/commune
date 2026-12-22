// Private, session-memory-only cache. No localStorage or service-worker
// persistence. A mutation invalidates pending list reads before they can
// repopulate a stale snapshot.
export function createMySaintsCache(now=Date.now,ttl=30000) {
  const entries=new Map()
  let generation=0
  function peek(key) {
    const entry=entries.get(key)
    return entry && entry.expires>now()?entry.value:null
  }
  function load(key,request) {
    const existing=entries.get(key)
    const ready=peek(key)
    if(ready!==null) return Promise.resolve(ready)
    if(existing?.pending) return existing.pending
    const version=generation
    const entry={value:null,expires:0}
    entries.set(key,entry)
    entry.pending=Promise.resolve().then(request).then(value=>{
      if(version!==generation || entries.get(key)!==entry) throw Error('stale')
      entry.value=value
      entry.expires=now()+ttl
      return value
    }).finally(()=>{
      entry.pending=null
      if(entry.value===null && entries.get(key)===entry) entries.delete(key)
    })
    return entry.pending
  }
  function clear() { generation++;entries.clear() }
  return {peek,load,clear}
}

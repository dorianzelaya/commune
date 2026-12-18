// Memory only: custom practice text never goes into persistent browser storage.
// A session generation prevents late requests from restoring data after logout.
export function createRoutineCache() {
  let generation=0, sequence=0, accepted=0, snapshot=null, pending=null
  function clear() {
    generation++; accepted=0; snapshot=null; pending=null
  }
  function peek(account,day) {
    return snapshot?.data.account_id===account && snapshot.data.date===day ? snapshot : null
  }
  function ticket() { return {generation,sequence:++sequence} }
  function current(t) { return t.generation===generation }
  function remember(t,data,now=Date.now()) {
    if(!current(t) || t.sequence<accepted) return false
    accepted=t.sequence
    snapshot={data,loadedAt:now}
    return true
  }
  function prepare(account,day,request,now=Date.now()) {
    const cached=peek(account,day)
    if(cached && now-cached.loadedAt<30000) return Promise.resolve(cached.data)
    if(pending?.account===account && pending.day===day) return pending.promise
    const entry={account,day,promise:null}
    entry.promise=Promise.resolve().then(request).finally(()=>{
      if(pending===entry) pending=null
    })
    pending=entry
    return entry.promise
  }
  return {clear,peek,ticket,current,remember,prepare}
}

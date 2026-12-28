import {validNovenaSnapshot} from './novenaSyncCore.js'

// One authenticated session's last confirmed snapshot, never persisted.
// Clear on authentication changes and before uncertain writes. A generation
// prevents delayed reads from overwriting a successful mutation or logout.
export function createNovenaCache(){
  let generation=0,entry=null,pending=null
  const clear=()=>{generation++;entry=null;pending=null;return generation}
  const peek=account=>entry?.data.account_id===account?entry:null
  function publish(ticket,account,data,now=Date.now()){
    if(ticket!==generation||!validNovenaSnapshot(data,account))return false
    generation++;pending=null;entry={data,loadedAt:now}
    return true
  }
  function prepare(account,request,{force=false,now=Date.now()}={}){
    const cached=peek(account)
    if(!force&&cached&&now-cached.loadedAt<30000)return Promise.resolve(cached.data)
    if(pending?.account===account)return pending.promise
    const ticket=generation
    const job={account,promise:null}
    job.promise=Promise.resolve().then(request).then(data=>{
      if(ticket!==generation||pending!==job||!validNovenaSnapshot(data,account))throw Error('stale-snapshot')
      entry={data,loadedAt:Date.now()}
      return data
    }).finally(()=>{if(pending===job)pending=null})
    pending=job
    return job.promise
  }
  return {clear,peek,publish,prepare}
}

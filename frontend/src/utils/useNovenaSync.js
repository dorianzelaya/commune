import {useEffect,useRef,useState} from 'react'
import {getLocalDateKey} from './dateKey.js'
import {isNovenaAccount,novenaRequest,peekNovena,prefetchNovena,clearNovenaCache,publishNovena} from './novenaApi.js'
import {validServerRun,mergeConfirmedRuns} from './novenaSyncCore.js'
import {syncPrayerHistory} from './prayerHistoryStore'
import {NOVENAS_ENABLED} from '../data/novenaRelease.js'
// Parent must key by account. No persisted private snapshot.
export function useNovenaSync(account){
  const [snapshot,setSnapshot]=useState(()=>peekNovena(account)?.data??null),[today,setToday]=useState(getLocalDateKey)
  const [online,setOnline]=useState(()=>navigator.onLine!==false),[busy,setBusy]=useState(false),[error,setError]=useState(false)
  const task=useRef(null),current=useRef(snapshot),mounted=useRef(false)
  const enabled=NOVENAS_ENABLED&&!!account
  const alive=t=>mounted.current&&task.current===t&&isNovenaAccount(account)
  function accept(s){current.current=s;setSnapshot(s)}
  async function refresh(quiet=false,force=true){
    if(!enabled||!mounted.current||task.current||navigator.onLine===false)return
    const t={controller:new AbortController(),write:false};task.current=t
    if(!quiet&&!current.current){setBusy(true)}
    if(!quiet)setError(false)
    try{const s=await prefetchNovena(account,{force});if(alive(t)&&s){accept(s);setError(false)}}
    catch{if(alive(t))setError(true)}
    finally{if(task.current===t){task.current=null;if(mounted.current)setBusy(false)}}
  }
  useEffect(()=>{
    mounted.current=true
    if(!enabled)return ()=>{mounted.current=false}
    const tick=()=>{setToday(getLocalDateKey());setOnline(navigator.onLine!==false)}
    const update=()=>{tick();if(!document.hidden)void refresh(true)}
    void refresh(!!current.current,false)
    const clock=setInterval(tick,1000),poll=setInterval(update,30000)
    for(const event of ['online','offline','focus'])window.addEventListener(event,update)
    document.addEventListener('visibilitychange',update)
    return ()=>{mounted.current=false;task.current?.controller.abort();task.current=null;clearInterval(clock);clearInterval(poll)
      for(const event of ['online','offline','focus'])window.removeEventListener(event,update)
      document.removeEventListener('visibilitychange',update)}
  },[account,enabled])
  async function mutate(path,method,payload,extract,prayer=false){
    if(!enabled||!mounted.current||!current.current||navigator.onLine===false||!isNovenaAccount(account))throw Error('unavailable')
    if(task.current?.write)throw Error('busy')
    task.current?.controller.abort()
    const ticket=clearNovenaCache()
    const t={controller:new AbortController(),write:true};task.current=t;setBusy(true);setError(false)
    try{
      const raw=await novenaRequest(account,path,{method,payload,signal:t.controller.signal})
      if(!alive(t))throw Error('session')
      const {updates,result}=extract(raw)
      const next=mergeConfirmedRuns(current.current,account,updates)
      if(!publishNovena(ticket,account,next))throw Error('session')
      accept(next)
      if(prayer)void syncPrayerHistory()
      return result
    }catch(e){
      if(alive(t)){
        try{const s=await novenaRequest(account,'',{signal:t.controller.signal});if(alive(t)&&publishNovena(ticket,account,s)){accept(s);if(prayer)void syncPrayerHistory()}}
        catch{if(alive(t))accept(null)}
        if(alive(t))setError(true)
      }
      throw e
    }finally{if(task.current===t){task.current=null;if(mounted.current)setBusy(false)}}
  }
  const one=(id,check)=>raw=>{
    if(!validServerRun(raw)||raw.id!==id||!check(raw))throw Error('response')
    return {updates:[raw],result:raw}
  }
  const same=(r,x)=>x.catalogId===r.catalogId&&x.catalogRevision===r.catalogRevision
  function ensureToday(date){if(date!==getLocalDateKey()){setToday(getLocalDateKey());throw Error('date-changed')}}
  async function start(edition,date){
    ensureToday(date);const id=crypto.randomUUID()
    return mutate('','POST',{id,catalog_id:edition.id,catalog_revision:edition.revision,date},
      one(id,x=>same({catalogId:edition.id,catalogRevision:edition.revision},x)&&x.startDate===date&&x.status==='active'))
  }
  async function complete(run,date,day,gap){
    ensureToday(date)
    return mutate('/'+run.id+'/completion','PUT',{date,day,revision:run.revision,continue_after_gap:gap},
      one(run.id,x=>same(run,x)&&x.completedDates[day-1]===date),true)
  }
  async function abandon(run){
    return mutate('/'+run.id+'/abandon','PUT',{revision:run.revision},one(run.id,x=>same(run,x)&&x.status==='abandoned'))
  }
  async function restart(run,date){
    ensureToday(date);const id=crypto.randomUUID()
    return mutate('/'+run.id+'/restart','POST',{id,date,revision:run.revision},raw=>{
      const a=raw?.previous,b=raw?.next
      if(!validServerRun(a)||!validServerRun(b)||a.id!==run.id||b.id!==id||!same(run,a)||!same(run,b)||
        a.status!=='abandoned'||b.status!=='active'||b.startDate!==date||b.restartedFrom!==run.id)throw Error('response')
      return {updates:[a,b],result:b}
    })
  }
  return {snapshot,today,online,busy,error,onRefresh:()=>refresh(),onStart:start,onComplete:complete,onRestart:restart,onAbandon:abandon}
}

import { useEffect,useRef,useState } from 'react'
import { mySaintsRequest,peekMySaints,prefetchMySaints } from './mySaintsApi'
import { applySaintPreference,optimisticSaintPreference } from './mySaints.js'

// Private preferences remain session-scoped. Update the screen immediately,
// then reconcile with the server; a failed save restores the prior state.
export function useMySaints(account,query) {
  const [value,setValue]=useState(()=>{
    const cached=peekMySaints(account,query.lang)
    if(!cached) return null
    return query.id===undefined?cached:cached.find(row=>row.id===query.id&&row.type===query.type)?.preference??'none'
  })
  const [busy,setBusy]=useState(false)
  const [saving,setSaving]=useState(false)
  const [error,setError]=useState(null)
  const [online,setOnline]=useState(()=>navigator.onLine!==false)
  const task=useRef(null)
  async function run(options={}) {
    const writing=options.membership!==undefined
    if(!account || navigator.onLine===false || (writing&&value===null)) return
    if(task.current) {
      if(!writing || task.current.writing) return
      // A known cached state can be changed even during a background read.
      task.current.controller.abort()
    }
    const controller=new AbortController()
    const current={controller,writing}
    task.current=current
    const before=value
    setBusy(true);setSaving(writing);setError(null)
    if(writing) setValue(optimisticSaintPreference(before,query,options))
    try {
      const isListRead=query.id===undefined && options.id===undefined && !writing
      const result=isListRead
        ? await prefetchMySaints(account,query.lang)
        : await mySaintsRequest(account,{...query,...options,signal:controller.signal})
      if(result===null) throw Error('request')
      if(task.current===current) {
        setValue(writing?applySaintPreference(before,query,options,result):result)
      }
    } catch {
      if(task.current===current) {
        if(writing) setValue(before)
        setError(writing?'mySaints.saveError':'mySaints.loadError')
      }
    } finally {
      if(task.current===current) {task.current=null;setBusy(false);setSaving(false)}
    }
  }
  useEffect(()=>{
    const refresh=()=>{
      setOnline(navigator.onLine!==false)
      if(!document.hidden) void run()
    }
    refresh()
    for(const event of ['online','offline','focus']) window.addEventListener(event,refresh)
    document.addEventListener('visibilitychange',refresh)
    return ()=>{
      for(const event of ['online','offline','focus']) window.removeEventListener(event,refresh)
      document.removeEventListener('visibilitychange',refresh)
      if(task.current&&!task.current.writing) task.current.controller.abort()
      task.current=null
    }
  },[account,query.type,query.id,query.lang])
  return {value,busy,saving,error,online,run}
}

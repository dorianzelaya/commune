import { useEffect,useRef,useState } from 'react'
import { mySaintsRequest,peekMySaints,prefetchMySaints } from './mySaintsApi'

// Account and record changes remount the caller. Never store private
// preferences in the public artwork cache or the legacy whole-state blob.
export function useMySaints(account,query) {
  const [value,setValue]=useState(()=>{
    const cached=peekMySaints(account,query.lang)
    if(!cached) return null
    return query.id===undefined?cached:cached.find(row=>row.id===query.id&&row.type===query.type)?.preference??'none'
  })
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState(null)
  const [online,setOnline]=useState(()=>navigator.onLine!==false)
  const task=useRef(null)
  async function run(options={},after) {
    if(task.current || !account || navigator.onLine===false) return
    const controller=new AbortController()
    task.current=controller
    setBusy(true);setError(null)
    try {
      const isListRead=query.id===undefined && options.id===undefined && options.membership===undefined
      const result=isListRead
        ? await prefetchMySaints(account,query.lang)
        : await mySaintsRequest(account,{...query,...options,signal:controller.signal})
      if(result===null) throw Error('request')
      if(task.current===controller) {
        if(after) after(result)
        else setValue(result)
      }
    } catch {
      if(task.current===controller) setError(options.membership===undefined?'mySaints.loadError':'mySaints.saveError')
    } finally {
      if(task.current===controller) {task.current=null;setBusy(false)}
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
      task.current?.abort();task.current=null
    }
  },[account,query.type,query.id,query.lang])
  return {value,busy,error,online,run,setValue}
}

import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'
import { validRecordId,validPreference,validSavedList } from './mySaints.js'
import { createMySaintsCache } from './mySaintsCache.js'
import { createSaintWriteQueue } from './saintWriteQueue.js'

const listCache=createMySaintsCache()
const writes=createSaintWriteQueue()
const profileKey=()=>localStorage.getItem('saints_calendar_profile')==='us_ascension_thursday'?'us_ascension_thursday':'us_ascension_sunday'
const cacheKey=(account,lang)=>JSON.stringify([localStorage.getItem('token'),account,lang,profileKey()])
export function clearMySaintsCache(){listCache.clear()}
export function peekMySaints(account,lang='en') {
  if(!account || prayerAccount(localStorage.getItem('token'))!==account) return null
  if(writes.pending(localStorage.getItem('token'))) return null
  return listCache.peek(cacheKey(account,lang))
}
export async function prefetchMySaints(account,lang='en') {
  const token=localStorage.getItem('token')
  if(!account || prayerAccount(token)!==account || navigator.onLine===false) return null
  await writes.settled(token)
  if(localStorage.getItem('token')!==token) return null
  return listCache.load(cacheKey(account,lang),()=>mySaintsRequest(account,{lang})).catch(()=>null)
}

export async function mySaintsRequest(account,options={}) {
  const token=localStorage.getItem('token')
  if(!account || prayerAccount(token)!==account) throw Error('session')
  if(options.membership!==undefined || options.selected!==undefined) {
    clearMySaintsCache()
    // Once submitted, a write is not owned by the page that started it.
    // The transport still has its own bounded timeout and session checks.
    return writes.enqueue(token,async()=>{
      try {
        if(localStorage.getItem('token')!==token) throw Error('session')
        return await requestSaints(account,{...options,signal:undefined})
      } finally {clearMySaintsCache()}
    })
  }
  await writes.settled(token)
  if(localStorage.getItem('token')!==token) throw Error('session')
  return requestSaints(account,options)
}

async function requestSaints(account,{type,id,membership,selected,lang='en',signal}={}) {
  const token=localStorage.getItem('token')
  if(!account || prayerAccount(token)!==account) throw Error('session')
  const single=id!==undefined
  if(single && (!validRecordId(id)||!['identity','celebration'].includes(type))) throw Error('record')
  const writing=membership!==undefined || selected!==undefined
  if(writing && (!single||!['favorite','patron'].includes(membership)||typeof selected!=='boolean')) throw Error('preference')
  const controller=new AbortController()
  const abort=()=>controller.abort()
  if(signal?.aborted) abort()
  signal?.addEventListener('abort',abort,{once:true})
  const timeout=setTimeout(abort,8000)
  const check=()=>{if(controller.signal.aborted || localStorage.getItem('token')!==token) throw Error('session')}
  try {
    const profile=profileKey()
    const path='/auth/my-saints'+(single?'/'+type+'/'+encodeURIComponent(id):'?'+new URLSearchParams({lang,profile}))
    if(writing) clearMySaintsCache()
    const res=await fetch(API_URL+path,{method:writing?'PUT':'GET',
      headers:{Authorization:'Bearer '+token,...(writing?{'Content-Type':'application/json'}:{})},
      ...(writing?{body:JSON.stringify({account_id:account,membership,selected})}:{}),
      signal:controller.signal,cache:'no-store'})
    check()
    if(!res.ok) throw Error('request')
    const data=await res.json()
    check()
    if(single) {
      if(writing) clearMySaintsCache()
      if(data.account_id!==account || !validPreference(data.preference)) throw Error('response')
      return data.preference
    }
    if(!validSavedList(data,account,lang)) throw Error('response')
    return data.items
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort',abort)
  }
}

import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'
import { validRecordId,validPreference,validSavedList } from './mySaints.js'
import { createMySaintsCache } from './mySaintsCache.js'

const listCache=createMySaintsCache()
const profileKey=()=>localStorage.getItem('saints_calendar_profile')==='us_ascension_thursday'?'us_ascension_thursday':'us_ascension_sunday'
const cacheKey=(account,lang)=>JSON.stringify([localStorage.getItem('token'),account,lang,profileKey()])
export function clearMySaintsCache(){listCache.clear()}
export function peekMySaints(account,lang='en') {
  if(!account || prayerAccount(localStorage.getItem('token'))!==account) return null
  return listCache.peek(cacheKey(account,lang))
}
export function prefetchMySaints(account,lang='en') {
  if(!account || prayerAccount(localStorage.getItem('token'))!==account || navigator.onLine===false) return Promise.resolve(null)
  return listCache.load(cacheKey(account,lang),()=>mySaintsRequest(account,{lang})).catch(()=>null)
}

export async function mySaintsRequest(account,{type,id,membership,selected,lang='en',signal}={}) {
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

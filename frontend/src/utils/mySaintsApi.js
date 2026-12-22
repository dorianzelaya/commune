import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'
import { validRecordId,validPreference,validSavedList } from './mySaints.js'

export async function mySaintsRequest(account,{type,id,preference,lang='en',signal}={}) {
  const token=localStorage.getItem('token')
  if(!account || prayerAccount(token)!==account) throw Error('session')
  const single=id!==undefined
  if(single && (!validRecordId(id)||!['identity','celebration'].includes(type))) throw Error('record')
  if(preference!==undefined && (!single||!validPreference(preference))) throw Error('preference')
  const controller=new AbortController()
  const abort=()=>controller.abort()
  if(signal?.aborted) abort()
  signal?.addEventListener('abort',abort,{once:true})
  const timeout=setTimeout(abort,8000)
  const check=()=>{if(controller.signal.aborted || prayerAccount(localStorage.getItem('token'))!==account) throw Error('session')}
  try {
    const profile=localStorage.getItem('saints_calendar_profile')==='us_ascension_thursday'?'us_ascension_thursday':'us_ascension_sunday'
    const path='/auth/my-saints'+(single?'/'+type+'/'+encodeURIComponent(id):'?'+new URLSearchParams({lang,profile}))
    const writing=preference!==undefined
    const res=await fetch(API_URL+path,{method:writing?'PUT':'GET',
      headers:{Authorization:'Bearer '+token,...(writing?{'Content-Type':'application/json'}:{})},
      ...(writing?{body:JSON.stringify({account_id:account,preference})}:{}),
      signal:controller.signal,cache:'no-store'})
    check()
    if(!res.ok) throw Error('request')
    const data=await res.json()
    check()
    if(single) {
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

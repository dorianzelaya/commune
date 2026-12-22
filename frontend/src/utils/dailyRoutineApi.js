import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'
import { validSnapshot } from './dailyRoutine.js'
import { createRoutineCache } from './dailyRoutineCache.js'
import { getLocalDateKey } from './dateKey.js'
import { completeRosaryPractice } from './rosaryRoutine.js'

const cache=createRoutineCache()
export const clearRoutineCache=()=>cache.clear()
export const peekRoutine=(account,day)=>cache.peek(account,day)
export function prefetchRoutine(account,day) {
  if(!account || navigator.onLine===false) return Promise.resolve(null)
  return cache.prepare(account,day,()=>routineRequest(account,day)).catch(()=>null)
}

export async function routineRequest(account,day,{payload,completion=false,signal}={}) {
  const credential=localStorage.getItem('token')
  if (!account || prayerAccount(credential)!==account) throw Error('session')
  const ticket=cache.ticket()
  const controller=new AbortController()
  const abort=()=>controller.abort()
  if(signal?.aborted) abort()
  signal?.addEventListener('abort',abort,{once:true})
  const timeout=setTimeout(abort,8000)
  try {
    const res=await fetch(API_URL+'/auth/daily-routine'+(completion?'/completion':'')+'?day='+encodeURIComponent(day),{
      method:payload?'PUT':'GET',
      headers:{Authorization:'Bearer '+credential,...(payload?{'Content-Type':'application/json'}:{})},
      ...(payload?{body:JSON.stringify({...payload,account_id:account})}:{}),
      cache:'no-store',signal:controller.signal,
    })
    if(controller.signal.aborted || prayerAccount(localStorage.getItem('token'))!==account) throw Error('session')
    if(res.status===409) throw Error('conflict')
    if(!res.ok) throw Error('request')
    const data=await res.json()
    if(controller.signal.aborted || !cache.current(ticket) || prayerAccount(localStorage.getItem('token'))!==account) throw Error('session')
    if(!validSnapshot(data,account,day)) throw Error('response')
    cache.remember(ticket,data)
    return data
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort',abort)
  }
}

export const ROUTINE_CHANGED_EVENT = 'daily-routine:changed'
export async function recordRosaryRoutineCompletion() {
  const account = prayerAccount(localStorage.getItem('token'))
  const day = getLocalDateKey()
  const isCurrent = () => prayerAccount(localStorage.getItem('token')) === account
  const result = await completeRosaryPractice({ account, day, request: routineRequest, isCurrent, online: () => navigator.onLine !== false })
  if (isCurrent() && result === 'completed') window.dispatchEvent(new CustomEvent(ROUTINE_CHANGED_EVENT, { detail: { account, day } }))
  return result
}

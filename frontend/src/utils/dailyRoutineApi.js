import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'
import { validSnapshot } from './dailyRoutine.js'

export async function routineRequest(account,day,{payload,completion=false,signal}={}) {
  const credential=localStorage.getItem('token')
  if (!account || prayerAccount(credential)!==account) throw Error('session')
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
    if(!validSnapshot(data,account,day)) throw Error('response')
    return data
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort',abort)
  }
}

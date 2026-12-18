import API_URL from '../config'
import { prayerAccount } from './prayerHistoryCore.js'

export function validIntention(row) {
  return !!row && typeof row.id==='string' &&
    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(row.id) &&
    typeof row.text==='string' && !!row.text.trim() && [...row.text].length<=1000 &&
    typeof row.answered==='boolean' && Number.isSafeInteger(row.revision) && row.revision>=0 &&
    typeof row.created_at==='string' && Number.isFinite(Date.parse(row.created_at))
}

export async function intentionsRequest(account,{method='GET',id,revision,body,signal}={}) {
  const token=localStorage.getItem('token')
  if(!account || prayerAccount(token)!==account) throw Error('session')
  const controller=new AbortController()
  const abort=()=>controller.abort()
  if(signal?.aborted) abort()
  signal?.addEventListener('abort',abort,{once:true})
  const timeout=setTimeout(abort,8000)
  const check=()=>{
    if(controller.signal.aborted || prayerAccount(localStorage.getItem('token'))!==account) throw Error('session')
  }
  try {
    const path='/auth/prayer-intentions'+(id?'/'+encodeURIComponent(id):'')+
      (method==='DELETE'?'?revision='+encodeURIComponent(revision):'')
    const res=await fetch(API_URL+path,{
      method,headers:{Authorization:'Bearer '+token,...(body?{'Content-Type':'application/json'}:{})},
      ...(body?{body:JSON.stringify(body)}:{}),signal:controller.signal,cache:'no-store',
    })
    check()
    if(res.status===409 || res.status===404) throw Error('conflict')
    if(!res.ok) throw Error('request')
    if(method==='DELETE') return null
    const data=await res.json()
    check()
    if(method==='GET') {
      if(data.account_id!==account || !Array.isArray(data.intentions) ||
         !data.intentions.every(validIntention) ||
         new Set(data.intentions.map(x=>x.id)).size!==data.intentions.length) throw Error('response')
      return data.intentions
    }
    if(!validIntention(data) || data.id!==(id||body.id)) throw Error('response')
    return data
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort',abort)
  }
}

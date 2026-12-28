import API_URL from '../config'
import {prayerAccount} from './prayerHistoryCore.js'
import {validNovenaSnapshot} from './novenaSyncCore.js'
import {createNovenaCache} from './novenaCache.js'
import {NOVENAS_ENABLED} from '../data/novenaRelease.js'
const cache=createNovenaCache()
export const clearNovenaCache=()=>cache.clear()
export const peekNovena=account=>isNovenaAccount(account)?cache.peek(account):null
export function prefetchNovena(account,{force=false}={}){
  if(!NOVENAS_ENABLED||!isNovenaAccount(account)||navigator.onLine===false)return Promise.resolve(null)
  return cache.prepare(account,()=>novenaRequest(account),{force})
}
export const publishNovena=(ticket,account,data)=>isNovenaAccount(account)&&cache.publish(ticket,account,data)
export function isNovenaAccount(account){
  try{return !!account&&prayerAccount(localStorage.getItem('token'))===account}catch{return false}
}
export async function novenaRequest(account,path='',{method='GET',payload,signal}={}){
  const credential=localStorage.getItem('token')
  if(!account||prayerAccount(credential)!==account)throw Error('session')
  const controller=new AbortController(),abort=()=>controller.abort()
  if(signal?.aborted)abort()
  signal?.addEventListener('abort',abort,{once:true})
  const timeout=setTimeout(abort,8000)
  try{
    const res=await fetch(API_URL+'/auth/novenas'+path,{method,headers:{Authorization:'Bearer '+credential,...(payload?{'Content-Type':'application/json'}:{})},
      ...(payload?{body:JSON.stringify({...payload,account_id:account})}:{}),cache:'no-store',signal:controller.signal})
    if(controller.signal.aborted||!isNovenaAccount(account))throw Error('session')
    if(res.status===409)throw Error('conflict')
    if(!res.ok)throw Error('request')
    const data=await res.json()
    if(controller.signal.aborted||!isNovenaAccount(account))throw Error('session')
    if(method==='GET'&&!validNovenaSnapshot(data,account))throw Error('response')
    return data
  }finally{clearTimeout(timeout);signal?.removeEventListener('abort',abort)}
}

import {validRun} from './novenaProgress.js'
export const validRunId=id=>typeof id==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(id)
export function validServerRun(r){
  return validRun(r)&&validRunId(r.id)&&(r.restartedFrom===null||validRunId(r.restartedFrom))
}
export function validNovenaSnapshot(s,account){
  if(!s||s.account_id!==account||!Array.isArray(s.active)||!Array.isArray(s.recent)||s.recent.length>50)return false
  const all=[...s.active,...s.recent]
  return all.every(validServerRun)&&s.active.every(r=>r.status==='active')&&s.recent.every(r=>r.status!=='active')&&
    new Set(all.map(r=>r.id)).size===all.length&&new Set(s.active.map(r=>r.catalogId)).size===s.active.length
}
export function mergeConfirmedRuns(snapshot,account,updates){
  if(!validNovenaSnapshot(snapshot,account)||!updates.length||!updates.every(validServerRun))throw Error('response')
  const active=[...snapshot.active],recent=[...snapshot.recent]
  for(const r of updates){
    const old=[...active,...recent].find(x=>x.id===r.id)
    if(old&&(old.revision>r.revision||old.catalogId!==r.catalogId||old.catalogRevision!==r.catalogRevision||
      old.startDate!==r.startDate||old.restartedFrom!==r.restartedFrom||!old.completedDates.every((d,i)=>r.completedDates[i]===d)||
      (old.revision===r.revision&&(old.status!==r.status||old.completedDates.length!==r.completedDates.length))||
      (old.status!=='active'&&(old.status!==r.status||old.completedDates.length!==r.completedDates.length))))throw Error('stale-response')
    for(const list of [active,recent]){const i=list.findIndex(x=>x.id===r.id);if(i!==-1)list.splice(i,1)}
    ;(r.status==='active'?active:recent).unshift(r)
  }
  const next={account_id:account,active,recent:recent.slice(0,50)}
  if(!validNovenaSnapshot(next,account))throw Error('response')
  return next
}

// Unwired, pure progress model. No prayer text, storage, network or publication.
export const NOVENA_DAYS=9
export function civilOrdinal(day) {
  if(typeof day!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(day)||day.startsWith('0000')) return null
  const ms=Date.parse(day+'T00:00:00Z')
  if(!Number.isFinite(ms)||new Date(ms).toISOString().slice(0,10)!==day) return null
  return ms/86400000
}
export function validRun(run) {
  if(!run||typeof run.id!=='string'||!run.id||typeof run.catalogId!=='string'||!run.catalogId||
     typeof run.catalogRevision!=='string'||!run.catalogRevision||!Number.isSafeInteger(run.revision)||run.revision<0||
     !['active','completed','abandoned'].includes(run.status)||!Array.isArray(run.completedDates)||run.completedDates.length>NOVENA_DAYS) return false
  const start=civilOrdinal(run.startDate)
  if(start===null) return false
  let previous=start-1
  for(const date of run.completedDates) {
    const n=civilOrdinal(date)
    if(n===null||n<=previous) return false
    previous=n
  }
  return (run.status==='completed')===(run.completedDates.length===NOVENA_DAYS)
}
export function startRun({id,catalogId,catalogRevision,startDate}) {
  const run={id,catalogId,catalogRevision,startDate,completedDates:[],status:'active',revision:0}
  if(!validRun(run)) throw Error('invalid-run')
  return run
}
export function progressFor(run,today) {
  if(!validRun(run)) throw Error('invalid-run')
  const now=civilOrdinal(today)
  if(now===null) throw Error('invalid-date')
  const dates=run.completedDates
  const previous=dates.length?civilOrdinal(dates[dates.length-1]):civilOrdinal(run.startDate)-1
  const missed=run.status==='active'?Math.max(0,now-previous-1):0
  const consecutive=dates.every((d,i)=>civilOrdinal(d)===civilOrdinal(run.startDate)+i)
  const doneToday=dates.includes(today)
  const state=run.status!=='active'?run.status:now<previous||now<civilOrdinal(run.startDate)?'date-before-progress':doneToday?'done-today':missed?'missed-days':'ready'
  return {state,completed:dates.length,total:NOVENA_DAYS,nextDay:run.status==='active'?dates.length+1:null,missed,consecutive,canComplete:state==='ready'||state==='missed-days'}
}
// The API must authenticate the account, validate device date against
// server bounds, verify the catalog revision, and persist using CAS.
// This function does not claim that a prayer has actually been said.
export function completeDay(run,{date,day,expectedRevision,continueAfterGap=false}) {
  if(!validRun(run)) throw Error('invalid-run')
  if(civilOrdinal(date)===null||!Number.isInteger(day)||day<1||day>NOVENA_DAYS||
     !Number.isSafeInteger(expectedRevision)||expectedRevision<0) throw Error('invalid-completion')
  // Repeated requests for the same recorded day and date are idempotent,
  // even when the original request's revision is now stale.
  if(run.completedDates[day-1]===date) return run
  if(run.revision!==expectedRevision) throw Error('revision-conflict')
  const state=progressFor(run,date)
  if(!state.canComplete||day!==state.nextDay) throw Error('day-not-available')
  if(state.missed&&continueAfterGap!==true) throw Error('gap-confirmation-required')
  const completedDates=[...run.completedDates,date]
  return {...run,completedDates,status:completedDates.length===NOVENA_DAYS?'completed':'active',revision:run.revision+1}
}
export function abandonRun(run,expectedRevision) {
  if(!validRun(run)) throw Error('invalid-run')
  if(run.status==='abandoned') return run
  if(run.revision!==expectedRevision) throw Error('revision-conflict')
  if(run.status!=='active') throw Error('not-active')
  return {...run,status:'abandoned',revision:run.revision+1}
}
// Restart preserves the old run for history; no completion is copied.
// A future endpoint must save both records in one transaction.
export function restartRun(run,{id,date,expectedRevision}) {
  if(!validRun(run)||id===run.id||civilOrdinal(date)===null||civilOrdinal(date)<civilOrdinal(run.startDate)||
     (run.completedDates.length&&civilOrdinal(date)<civilOrdinal(run.completedDates.at(-1)))) throw Error('invalid-restart')
  if(run.status!=='active') throw Error('not-active')
  return {previous:abandonRun(run,expectedRevision),next:startRun({id,catalogId:run.catalogId,catalogRevision:run.catalogRevision,startDate:date})}
}

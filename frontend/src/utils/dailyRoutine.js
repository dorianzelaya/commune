export const PRESETS = ['morning-prayer','evening-prayer','scripture','mass-readings','rosary','divine-mercy','examination','charity','mass','adoration','spiritual-reading','angelus','hours']
export const MAX_PRACTICES = 30
export const MAX_LABEL = 120
export const practiceLabel = (p,t) => p.label ?? t('routine.practice.' + p.id)
export function movePractice(items,id,delta) {
  const from = items.findIndex(p=>p.id===id), to = from+delta
  if (from<0 || to<0 || to>=items.length) return items
  const next=[...items]
  ;[next[from],next[to]]=[next[to],next[from]]
  return next
}
// Monday=0 through Sunday=6. UTC is used only for arithmetic on a
// civil date supplied by the device, not to determine today's date.
export const scheduleOf = p => p.schedule ?? {frequency:'daily',days:[]}
export function weekdayOf(day) {
  return (new Date(day+'T12:00:00Z').getUTCDay()+6)%7
}
export function validSchedule(s) {
  return !!s && ['daily','weekly','flexible'].includes(s.frequency) &&
    Array.isArray(s.days) && s.days.every(d=>Number.isInteger(d)&&d>=0&&d<=6) &&
    new Set(s.days).size===s.days.length &&
    (s.frequency==='weekly' ? s.days.length>0 : s.days.length===0)
}
export function scheduledForDay(p,day) {
  const s=scheduleOf(p)
  return s.frequency==='daily' || (s.frequency==='weekly' && s.days.includes(weekdayOf(day)))
}
export function availableForDay(p,day) {
  return scheduleOf(p).frequency==='flexible' || scheduledForDay(p,day)
}
export function scheduledPractices(snapshot) {
  return snapshot?.practices.filter(p=>scheduledForDay(p,snapshot.date)) ?? []
}
export function optionalPractices(snapshot) {
  return snapshot?.practices.filter(p=>scheduleOf(p).frequency==='flexible') ?? []
}
export function progress(snapshot) {
  const scheduled=scheduledPractices(snapshot)
  const total=scheduled.length
  const done=scheduled.filter(p=>snapshot.completed.includes(p.id)).length
  return {total,done,percent:total?done/total*100:0}
}
export function validSnapshot(s,account,day) {
  if (!s || s.account_id!==account || s.date!==day || !Number.isSafeInteger(s.revision) || s.revision<0 ||
      !Array.isArray(s.practices) || s.practices.length>MAX_PRACTICES || !Array.isArray(s.completed) ||
      !s.completed.every(id=>typeof id==='string')) return false
  const ids=new Set()
  for (const p of s.practices) {
    if (!p || typeof p.id!=='string' || ids.has(p.id)) return false
    ids.add(p.id)
    if ((s.schedule_version===1 || p.schedule!==undefined) && !validSchedule(p.schedule)) return false
    if (PRESETS.includes(p.id)) { if (p.label!==null) return false }
    else if (!/^custom-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(p.id) ||
      typeof p.label!=='string' || !p.label.trim() || [...p.label].length>MAX_LABEL) return false
  }
  return true
}

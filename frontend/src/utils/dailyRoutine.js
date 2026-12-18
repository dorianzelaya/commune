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
export function progress(snapshot) {
  const total=snapshot?.practices.length ?? 0
  const done=snapshot?.practices.filter(p=>snapshot.completed.includes(p.id)).length ?? 0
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
    if (PRESETS.includes(p.id)) { if (p.label!==null) return false }
    else if (!/^custom-[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(p.id) ||
      typeof p.label!=='string' || !p.label.trim() || [...p.label].length>MAX_LABEL) return false
  }
  return true
}

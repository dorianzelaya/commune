export const validRecordId = id => typeof id==='string' && id.length<=120 && /^[a-z][a-z0-9_-]*(?::[a-z][a-z0-9_-]*)?$/.test(id)
export const validPreference = p => ['none','favorite','patron'].includes(p)
export function canSaveSaint(data,type) {
  if(data?.meta?.visibility!=='approved' || !validRecordId(data.id)) return false
  if(type==='celebration') return ['individual_saint','blessed'].includes(data.kind) && !data.primary_biographies?.length
  return type==='identity' && ['saint','individual_saint','blessed','archangel'].includes(data.kind) &&
    !data.biography && !data.roster_status && !data.group_member_count
}
export function validSavedList(data,account,lang) {
  if(data?.account_id!==account || !Array.isArray(data.items)) return false
  const seen=new Set()
  return data.items.every(row=>{
    if(!row || !validRecordId(row.id) || !['identity','celebration'].includes(row.type) ||
       !['favorite','patron'].includes(row.preference) || typeof row.available!=='boolean') return false
    const key=row.type+':'+row.id
    if(seen.has(key)) return false
    seen.add(key)
    return !row.available || (typeof row.name==='string' && !!row.name.trim() &&
      row.meta?.visibility==='approved' && row.meta.lang===lang && typeof row.meta.release_id==='string')
  })
}
export function saintPath(type,id) {
  if(!validRecordId(id) || !['identity','celebration'].includes(type)) return null
  return '/saints-feasts/'+(type==='identity'?'identities':'celebrations')+'/'+encodeURIComponent(id)
}
export function splitSaints(items,lang) {
  const sort=(a,b)=>(a.name||a.id).localeCompare(b.name||b.id,lang)
  return {patrons:items.filter(x=>x.preference==='patron').sort(sort),
    favorites:items.filter(x=>x.preference==='favorite').sort(sort)}
}

// A saint belongs to one collection at a time. Removing a designation
// never silently adds the saint to the other collection.
export function toggleSaintPreference(current, selected) {
  if (!validPreference(current) || !['favorite','patron'].includes(selected)) return current
  return current===selected?'none':selected
}

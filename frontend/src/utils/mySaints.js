export const validRecordId = id => typeof id==='string' && id.length<=120 && /^[a-z][a-z0-9_-]*(?::[a-z][a-z0-9_-]*)?$/.test(id)
export const validPreference = p => ['none','favorite','patron','both'].includes(p)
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
       !['favorite','patron','both'].includes(row.preference) || typeof row.available!=='boolean') return false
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
  return {patrons:items.filter(x=>hasSaintMembership(x.preference,'patron')).sort(sort),
    favorites:items.filter(x=>hasSaintMembership(x.preference,'favorite')).sort(sort)}
}

// The two memberships are independent. 'both' belongs in both lists.
export function hasSaintMembership(current, membership) {
  return ['favorite','patron'].includes(membership) && (current===membership || current==='both')
}
export function toggleSaintPreference(current, membership) {
  if(!validPreference(current) || !['favorite','patron'].includes(membership)) return current
  const favorite=hasSaintMembership(current,'favorite') !== (membership==='favorite')
  const patron=hasSaintMembership(current,'patron') !== (membership==='patron')
  return favorite && patron?'both':favorite?'favorite':patron?'patron':'none'
}

// Reconcile only the targeted record, retaining its approved metadata.
// The original snapshot also lets a server response restore a row that
// was optimistically removed from the list.
export function applySaintPreference(value,query,options,preference) {
  if(query.id!==undefined) return preference
  if(!Array.isArray(value)) return value
  return value.flatMap(row=>row.id===options.id&&row.type===options.type
    ? preference==='none'?[]:[{...row,preference}]:[row])
}
export function optimisticSaintPreference(value,query,options) {
  const current=query.id!==undefined?value:
    value?.find(row=>row.id===options.id&&row.type===options.type)?.preference
  if(!validPreference(current)) return value
  const next=hasSaintMembership(current,options.membership)===options.selected
    ? current:toggleSaintPreference(current,options.membership)
  return applySaintPreference(value,query,options,next)
}

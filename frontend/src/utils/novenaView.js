import {progressFor,validRun} from './novenaProgress.js'
// Structural guard only, not an authenticity or copyright certification.
export function validEdition(e){
  if(!e||e.approved!==true||typeof e.id!=='string'||!e.id||typeof e.revision!=='string'||!e.revision||!['repeated-daily','distinct-daily'].includes(e.form))return false
  for(const lang of ['en','es']){
    const l=e.languages?.[lang]
    if(!l||typeof l.title!=='string'||!l.title.trim()||typeof l.sourceLabel!=='string'||!l.sourceLabel.trim()||typeof l.sourceUrl!=='string'||!/^https:\/\//.test(l.sourceUrl)||!Array.isArray(l.days)||l.days.length!==(e.form==='repeated-daily'?1:9)||l.days.some(b=>!Array.isArray(b)||!b.length||b.some(s=>typeof s!=='string'||!s.trim())))return false
  }
  return e.languages.en.days.every((b,i)=>b.length===e.languages.es.days[i].length)
}
export function findEdition(catalog,id,revision){
  const matches=catalog.filter(e=>e?.id===id&&e.revision===revision&&validEdition(e))
  return matches.length===1?matches[0]:null
}
export function latestEditions(catalog){
  const seen=new Set()
  return catalog.filter(validEdition).filter(e=>{
    if(seen.has(e.id)||!findEdition(catalog,e.id,e.revision))return false
    seen.add(e.id);return true
  })
}
export function readerState(e,run,today,lang){
  if(!validEdition(e)||!['en','es'].includes(lang)||run&&(!validRun(run)||run.catalogId!==e.id||run.catalogRevision!==e.revision))return null
  const progress=run?progressFor(run,today):null
  const day=!progress?1:['done-today','completed','date-before-progress','abandoned'].includes(progress.state)?Math.max(1,progress.completed):progress.nextDay
  const l=e.languages[lang]
  return {day,title:l.title,blocks:l.days[e.form==='repeated-daily'?0:day-1],sourceLabel:l.sourceLabel,sourceUrl:l.sourceUrl,progress}
}

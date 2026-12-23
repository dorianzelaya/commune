// Research-stage source integrity check. Does not grant editorial approval.
import { createHash } from 'node:crypto'
import { readFileSync, realpathSync } from 'node:fs'
import { resolve, relative, isAbsolute } from 'node:path'

const required = ['edition','author','translator','locator','source_url','rights_evidence','text_path','sha256','reviewer','reviewed_at']
export function validateSourcePair(record, readText) {
  const errors=[]
  if(record?.origin!=='published-human-source') errors.push('source origin must be published-human-source')
  if(record?.approved!==false) errors.push('research tool cannot approve publication')
  if(!['repeated-daily','distinct-daily'].includes(record?.form)) errors.push('invalid form')
  if(record?.cadence!=='daily') errors.push('daily cadence must be verified; weekly forms not supported')
  const expected=record?.form==='repeated-daily'?[1]:[1,2,3,4,5,6,7,8,9]
  for(const lang of ['en','es']){
    const source=record?.languages?.[lang]
    if(!source){errors.push(lang+': missing source');continue}
    for(const field of required) if(typeof source[field]!=='string'||!source[field].trim()) errors.push(lang+': missing '+field)
    if(!/^https:\/\//.test(source.source_url||'')) errors.push(lang+': source URL must be HTTPS')
    if(!/^[a-f0-9]{64}$/.test(source.sha256||'')) errors.push(lang+': invalid sha256')
    if(source.transcription!=='faithful-source-copy'||source.translation!=='existing-published'||source.scan_comparison!==true||source.rights_review!==true) errors.push(lang+': incomplete source review')
    if(!Array.isArray(source.sequence)||JSON.stringify(source.sequence.map(day=>day?.day))!==JSON.stringify(expected)||source.sequence.some(day=>!Array.isArray(day.blocks)||!day.blocks.length||day.blocks.some(b=>typeof b!=='string'||!b.trim()))) errors.push(lang+': invalid source sequence')
    try{
      const bytes=readText(source.text_path)
      if(!bytes.length||createHash('sha256').update(bytes).digest('hex')!==source.sha256) errors.push(lang+': text hash mismatch')
      // Store the reviewed sequence itself in the hashed JSON, so references
      // cannot be modified independently of the evidence bytes.
      const parsed=JSON.parse(bytes.toString('utf8'))
      if(parsed.language!==lang||JSON.stringify(parsed.sequence)!==JSON.stringify(source.sequence)) errors.push(lang+': source sequence does not match hashed file')
    }catch{errors.push(lang+': source text unavailable or invalid')}
  }
  const en=record?.languages?.en,es=record?.languages?.es
  if(en&&es&&(en.text_path===es.text_path||en.sha256===es.sha256)) errors.push('language files must be distinct')
  if(!record?.comparison?.reviewer||!record?.comparison?.evidence||record.comparison.same_work!==true||record.comparison.same_sequence!==true) errors.push('bilingual comparison incomplete')
  if(en&&es&&Array.isArray(en.sequence)&&Array.isArray(es.sequence)&&JSON.stringify(en.sequence.map(d=>d?.blocks?.length))!==JSON.stringify(es.sequence.map(d=>d?.blocks?.length))) errors.push('bilingual block counts differ')
  return errors
}
export function readWithin(root,filename){
  if(typeof filename!=='string'||!filename||isAbsolute(filename)||filename.split(/[\\/]/).includes('..')) throw Error('unsafe path')
  const base=realpathSync(root)
  const path=realpathSync(resolve(base,filename))
  const rel=relative(base,path)
  if(!rel||rel==='..'||rel.startsWith('..'+(process.platform==='win32'?'\\':'/'))||isAbsolute(rel))throw Error('outside root')
  return readFileSync(path)
}

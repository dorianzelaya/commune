import {APPROVED_NOVENAS} from './novenaCatalog.js'
import {validEdition} from '../utils/novenaView.js'
export const NOVENA_RELEASE_AUTHORIZED=false
export function releaseReady(authorized,catalog){
  return authorized===true&&Array.isArray(catalog)&&catalog.length>0&&catalog.every(validEdition)&&
    new Set(catalog.map(e=>JSON.stringify([e.id,e.revision]))).size===catalog.length
}
export const NOVENAS_ENABLED=releaseReady(NOVENA_RELEASE_AUTHORIZED,APPROVED_NOVENAS)

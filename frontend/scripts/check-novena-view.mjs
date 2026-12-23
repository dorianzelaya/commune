import assert from 'node:assert/strict'
import {APPROVED_NOVENAS} from '../src/data/novenaCatalog.js'
import {validEdition,findEdition,latestEditions,readerState,makeNovenaConfirmation,currentNovenaConfirmation} from '../src/utils/novenaView.js'
import {startRun,completeDay} from '../src/utils/novenaProgress.js'
import {novenaLabel} from '../src/i18n/novenaLabels.js'
assert.deepEqual(APPROVED_NOVENAS,[])
const lang=name=>({title:'TEST '+name,sourceLabel:'TEST',sourceUrl:'https://example.invalid',days:Array.from({length:9},(_,i)=>['TEST '+name+' '+(i+1)])})
const e={id:'fixture',revision:'v1',approved:true,form:'distinct-daily',languages:{en:lang('en'),es:lang('es')}}
assert.ok(validEdition(e))
assert.equal(validEdition({...e,approved:false}),false)
assert.equal(validEdition({...e,languages:{en:e.languages.en}}),false)
assert.equal(validEdition({...e,languages:{...e.languages,es:{...e.languages.es,days:[['TEST']]}}}),false)
assert.equal(findEdition([e,e],e.id,e.revision),null)
assert.equal(findEdition([e],e.id,'missing'),null)
assert.equal(latestEditions([e,{...e,revision:'v0'}]).length,1)
const r=startRun({id:'run',catalogId:e.id,catalogRevision:e.revision,startDate:'2026-12-22'})
assert.equal(readerState(e,r,'2026-12-22','es').blocks[0],'TEST es 1')
assert.equal(readerState(e,{...r,catalogRevision:'v2'},'2026-12-22','en'),null)
assert.equal(readerState(e,r,'2026-12-22','fr'),null)
const next=completeDay(r,{date:'2026-12-22',day:1,expectedRevision:0})
assert.equal(readerState(e,next,'2026-12-22','en').day,1)
assert.equal(readerState(e,next,'2026-12-23','es').day,2)
assert.equal(readerState(e,next,'2026-12-24','es').progress.state,'missed-days')
assert.equal(novenaLabel('es','day',{day:2}),'Día 2 de 9')
const repeated={...e,form:'repeated-daily',languages:{en:{...e.languages.en,days:[['TEST en']]},es:{...e.languages.es,days:[['TEST es']]}}}
assert.equal(readerState(repeated,next,'2026-12-23','es').blocks[0],'TEST es')
console.log('Staged catalog and reader selection tests passed.')

const confirmation=makeNovenaConfirmation('gap',next,'2026-12-24')
assert.equal(currentNovenaConfirmation(confirmation,next,'2026-12-24'),'gap')
assert.equal(currentNovenaConfirmation(confirmation,next,'2026-12-25'),null)
assert.equal(currentNovenaConfirmation(confirmation,{...next,revision:2},'2026-12-24'),null)
assert.equal(currentNovenaConfirmation(confirmation,{...next,id:'other'},'2026-12-24'),null)
assert.equal(makeNovenaConfirmation('gap',next,'2026-12-23'),null)
assert.equal(makeNovenaConfirmation('restart',next,'2026-12-21'),null)
assert.equal(makeNovenaConfirmation('stop',{...next,status:'abandoned'},'2026-12-24'),null)
assert.equal(currentNovenaConfirmation(makeNovenaConfirmation('stop',next,'2026-12-24'),next,'2026-12-24'),'stop')

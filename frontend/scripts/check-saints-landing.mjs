import assert from 'node:assert/strict'
import { landingObservances, landingIntroduction } from '../src/utils/saintsLanding.js'
const primary={role:'primary',celebration_id:'guadalupe'},optional={role:'optional',celebration_id:'damasus'},weekday={role:'primary',celebration_id:null}
assert.equal(landingObservances({occurrences:[primary]}).additional,null)
assert.equal(landingObservances({occurrences:[weekday,optional]}).additional.occurrences[0],weekday)
assert.equal(landingObservances({occurrences:[primary,optional]}).additional.occurrences[0],optional)
assert.equal(landingObservances({occurrences:[primary],obligation:'obligatory'}).additional.occurrences.length,0)
assert.notEqual(landingObservances({occurrences:[primary],reading_options:[{}]}).additional,null)
assert.equal(landingObservances({occurrences:[weekday]}).featured,null)
assert.equal(landingIntroduction({introduction:' Approved introduction. ',significance:'other'},'en'),'Approved introduction.')
assert.equal(landingIntroduction({significance:'First complete sentence. '+('Long words '.repeat(50))+'End.'},'en'),'First complete sentence.')
assert.equal(landingIntroduction({overview:'Texto aprobado.'},'es'),'Texto aprobado.')
assert.equal(landingIntroduction(null,'en'),null)
console.log('Saints landing checks passed')

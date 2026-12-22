import assert from 'node:assert/strict'
import { PRESETS,movePractice,progress,validSnapshot,practiceLabel,validSchedule,scheduledPractices,optionalPractices,availableForDay,weekdayOf } from '../src/utils/dailyRoutine.js'
const a={id:'rosary',label:null},b={id:'scripture',label:null},c={id:'custom-12345678-1234-4234-8234-123456789abc',label:'Pray for family'}
const items=[a,b,c]
assert.equal(PRESETS.length,13)
assert.deepEqual(movePractice(items,b.id,-1),[b,a,c])
assert.deepEqual(movePractice(items,b.id,1),[a,c,b])
assert.equal(movePractice(items,a.id,-1),items)
assert.equal(movePractice(items,'missing',1),items)
assert.deepEqual(progress({practices:items,completed:[a.id,'removed']}),{total:3,done:1,percent:1/3*100})
assert.deepEqual(progress(null),{total:0,done:0,percent:0})
const s={account_id:'1',date:'2026-12-17',revision:1,practices:items,completed:[a.id]}
assert.ok(validSnapshot(s,'1',s.date))
assert.ok(!validSnapshot(s,'2',s.date))
assert.ok(!validSnapshot(s,'1','2026-12-18'))
assert.ok(!validSnapshot({...s,practices:[a,a]},'1',s.date))
assert.ok(!validSnapshot({...s,practices:[{id:'bad',label:'Bad'}]},'1',s.date))
assert.equal(practiceLabel(c,()=>{throw Error('custom text must not translate')}),'Pray for family')
console.log('Routine logic passed')

const weekly={...a,schedule:{frequency:'weekly',days:[0,2,4]}}
const flexible={...c,schedule:{frequency:'flexible',days:[]}}
const scheduled={...s,schedule_version:1,date:'2026-12-21',practices:[weekly,{...b,schedule:{frequency:'daily',days:[]}},flexible],completed:[a.id,c.id]}
assert.equal(weekdayOf('2026-12-21'),0)
assert.equal(weekdayOf('2026-12-27'),6)
assert.ok(validSnapshot(scheduled,'1',scheduled.date))
assert.deepEqual(scheduledPractices(scheduled).map(p=>p.id),[a.id,b.id])
assert.deepEqual(optionalPractices(scheduled),[flexible])
assert.deepEqual(progress(scheduled),{total:2,done:1,percent:50})
assert.deepEqual(progress({...scheduled,date:'2026-12-22'}),{total:1,done:0,percent:0})
assert.deepEqual(progress({...scheduled,practices:[flexible]}),{total:0,done:0,percent:0})
assert.ok(availableForDay(flexible,'2026-12-22'))
assert.ok(!availableForDay(weekly,'2026-12-22'))
for(const invalid of [{frequency:'weekly',days:[]},{frequency:'weekly',days:[7]},{frequency:'weekly',days:[1,1]},{frequency:'weekly',days:['1']},{frequency:'daily',days:[1]},{frequency:'flexible',days:[0]}]) assert.ok(!validSchedule(invalid))
assert.ok(!validSnapshot({...scheduled,practices:[a]},'1',scheduled.date))
console.log('Schedule filtering, optional progress, weekday arithmetic and validation passed.')

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { completeRosaryPractice } from '../src/utils/rosaryRoutine.js'
const day='2026-12-21', account='42'
const rosary={id:'rosary',label:null}
const other={id:'scripture',label:null}
let calls=[]
let current=true
let connected=true
let response={practices:[rosary,other],completed:['scripture']}
const request=async (...args)=>{
  calls.push(args)
  if(args[2]) return {...response,completed:[...response.completed,'rosary']}
  return response
}
const run=(overrides={})=>completeRosaryPractice({account,day,request,isCurrent:()=>current,online:()=>connected,...overrides})
assert.equal(await run(),'completed')
assert.deepEqual(calls,[[account,day],[account,day,{completion:true,payload:{practice_id:'rosary',completed:true}}]])
calls=[]
response={practices:[rosary,other],completed:['rosary','scripture']}
assert.equal(await run(),'completed')
assert.equal(calls.length,1)
calls=[]
response={practices:[other],completed:[]}
assert.equal(await run(),'not-selected')
assert.equal(calls.length,1)
calls=[]
connected=false
assert.equal(await run(),'unavailable')
assert.equal(calls.length,0)
connected=true
assert.equal(await run({request:async()=>{throw Error('network')}}),'unavailable')
assert.equal(await run({request:async()=>{current=false;return {practices:[rosary],completed:[]}}}),'unavailable')
assert.equal(calls.length,0)
current=true
assert.equal(await run({account:null}),'unavailable')
assert.equal(await run({request:async(a,d,opts)=>opts?{practices:[rosary],completed:[]}:{practices:[rosary],completed:[]}}),'unavailable')
const read=p=>readFileSync(new URL('../src/'+p,import.meta.url),'utf8')
const page=read('pages/Rosary.jsx')
const api=read('utils/dailyRoutineApi.js')
const routine=read('components/DailyRoutine.jsx')
const strings=read('i18n/strings.js')
assert.equal(page.split('void recordRosaryRoutineCompletion()').length-1,1)
assert.ok(page.includes('setPrayerSaveFailed(!recordPrayerToday())'))
assert.ok(page.includes('if (finishAttempt.current) return'))
assert.ok(api.includes('const day = getLocalDateKey()'))
assert.ok(routine.includes('ROUTINE_CHANGED_EVENT,onRoutineChanged'))
for(const key of ["routine.rosarySaving","routine.rosaryCompleted","routine.rosaryUnavailable"]) assert.equal(strings.split("'"+key+"':").length-1,2,key)
console.log('Rosary routine completion: selected, absent, already completed, offline, failed, account change and bilingual integration passed.')

response={practices:[{...rosary,schedule:{frequency:'weekly',days:[1]}}],completed:[]}
calls=[]
assert.equal(await run(),'not-selected')
assert.equal(calls.length,1)
response={practices:[{...rosary,schedule:{frequency:'flexible',days:[]}}],completed:[]}
calls=[]
assert.equal(await run(),'completed')
assert.equal(calls.length,2)
console.log('Rosary honors weekly and optional schedules.')

import assert from 'node:assert/strict'
import { createRoutineCache } from '../src/utils/dailyRoutineCache.js'
const cache=createRoutineCache()
const day='2026-12-17'
const data={account_id:'1',date:day,practices:[],completed:[],revision:0}
let calls=0,release
const deferred=new Promise(resolve=>{release=resolve})
const request=async()=>{calls++;const ticket=cache.ticket();await deferred;cache.remember(ticket,data,100);return data}
const first=cache.prepare('1',day,request,100)
const second=cache.prepare('1',day,request,100)
assert.equal(first,second)
assert.equal(cache.peek('1',day),null)
release()
assert.deepEqual(await first,data)
assert.equal(calls,1)
assert.deepEqual(cache.peek('1',day).data,data)
assert.equal(cache.peek('2',day),null)
assert.equal(cache.peek('1','2026-12-18'),null)
assert.deepEqual(await cache.prepare('1',day,()=>{throw Error('fresh cache must not fetch')},101),data)
const old=cache.ticket(), newer=cache.ticket()
assert.equal(cache.remember(newer,{...data,revision:2}),true)
assert.equal(cache.remember(old,data),false)
assert.equal(cache.peek('1',day).data.revision,2)
const stale=cache.ticket()
cache.clear()
assert.equal(cache.peek('1',day),null)
assert.equal(cache.remember(stale,data),false)
assert.equal(cache.current(stale),false)
console.log('Routine prefetch, cache reuse, date/account isolation and stale response protection passed')

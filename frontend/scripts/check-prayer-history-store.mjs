import assert from 'node:assert/strict'
import { createPrayerHistoryStore, prayerAccount } from '../src/utils/prayerHistoryCore.js'
const makeToken = id => 'header.' + btoa(JSON.stringify({sub: String(id)})) + '.signature'
let credential = makeToken(1), day = '2026-12-17', connected = false, calls = 0, changes = 0
const data = new Map()
const storage = { get length(){return data.size}, key:i=>[...data.keys()][i],
  getItem:k=>data.get(k)??null, setItem:(k,v)=>data.set(k,v), removeItem:k=>data.delete(k) }
const server = {'1': new Set(['2026-12-15']), '2': new Set()}
let fail = false, pause = null
const store = createPrayerHistoryStore({storage,token:()=>credential,today:()=>day,online:()=>connected,notify:()=>changes++,
  async request(token,id,dates) {
    calls++
    assert.equal(prayerAccount(token),id)
    if(fail) throw Error('offline')
    if(pause) await pause
    for(const date of dates) server[id].add(date)
    return {account_id:id,dates:[...server[id]].sort()}
  }})
assert.equal(store.read().hasCache,false)
assert.equal(store.record(),true)
assert.equal(store.record(),true)
assert.deepEqual(store.read().pending,[day])
assert.equal(await store.sync(),false)
assert.equal(calls,0)
connected=true; fail=true
assert.equal(await store.sync(),false)
assert.deepEqual(store.read().pending,[day])
fail=false
assert.equal(await store.sync(),true)
assert.deepEqual(store.read().dates,['2026-12-15','2026-12-17'])
assert.deepEqual(store.read().pending,[])
assert.equal(store.read().hasCache,true)
server['1'].add('2026-12-16')
await store.sync()
assert.equal(store.read().dates.length,3)
day='2026-12-18'; store.record()
let release
pause=new Promise(resolve=>{release=resolve})
const first=store.sync()
assert.equal(store.sync(),first)
day='2026-12-19'; store.record()
release(); pause=null
assert.equal(await first,true)
assert.deepEqual(store.read().pending,[])
assert.equal(server['1'].size,5)
day='2026-12-20'; store.record()
pause=new Promise(resolve=>{release=resolve})
const old=store.sync()
store.clearCache(credential)
credential=makeToken(2)
assert.deepEqual(store.read().dates,[])
release(); pause=null
assert.equal(await old,false)
assert.deepEqual(store.read().dates,[])
assert.equal(await store.sync(),true)
assert.equal(server['2'].size,0)
credential=makeToken(1)
assert.deepEqual(store.read().pending,['2026-12-20'])
assert.equal(await store.sync(),true)
assert.equal(store.read().dates.length,6)
assert.equal(store.read().pending.length,0)
// A rapid login to the same account must not resurrect cleared history.
day='2026-12-21'; store.record()
pause=new Promise(resolve=>{release=resolve})
const stale=store.sync()
store.clearCache(credential)
credential=null
credential=makeToken(1)
release(); pause=null
assert.equal(await stale,false)
assert.equal(store.read().hasCache,false)
assert.deepEqual(store.read().pending,['2026-12-21'])
assert.equal(await store.sync(),true)
assert.equal(store.read().dates.length,7)
credential=null
assert.equal(store.record(),false)
assert.deepEqual(store.read().dates,[])
assert.ok(changes>0)
console.log('Prayer history offline, retry, deduplication, cross-device merge, concurrent check-in and account isolation passed')

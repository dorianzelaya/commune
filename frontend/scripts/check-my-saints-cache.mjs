import assert from 'node:assert/strict'
import { createMySaintsCache } from '../src/utils/mySaintsCache.js'
let now=0,calls=0
const cache=createMySaintsCache(()=>now,30)
const load=()=>{calls++;return []}
assert.equal(cache.peek('a'),null)
const first=cache.load('a',load),second=cache.load('a',load)
assert.equal(first,second)
assert.deepEqual(await first,[])
assert.equal(calls,1)
assert.deepEqual(cache.peek('a'),[])
assert.equal(cache.peek('b'),null)
now=31
assert.equal(cache.peek('a'),null)
let release
const stale=cache.load('a',()=>new Promise(resolve=>{release=resolve}))
await Promise.resolve()
cache.clear()
release(['old'])
await assert.rejects(stale,/stale/)
assert.equal(cache.peek('a'),null)
assert.deepEqual(await cache.load('a',load),[])
console.log('Private saints cache: shared reads, expiry, session isolation and stale-write invalidation passed.')

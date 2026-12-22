import assert from 'node:assert/strict'
import { applySaintPreference,optimisticSaintPreference } from '../src/utils/mySaints.js'
import { createSaintWriteQueue } from '../src/utils/saintWriteQueue.js'
const query={id:'joseph',type:'celebration'}
const favorite={membership:'favorite',selected:true}
const patron={membership:'patron',selected:true}
assert.equal(optimisticSaintPreference('none',query,favorite),'favorite')
assert.equal(optimisticSaintPreference('patron',query,favorite),'both')
assert.equal(optimisticSaintPreference('favorite',query,patron),'both')
assert.equal(optimisticSaintPreference('both',query,{...favorite,selected:false}),'patron')
assert.equal(optimisticSaintPreference('both',query,{...patron,selected:false}),'favorite')
assert.equal(optimisticSaintPreference('favorite',query,favorite),'favorite')
const row={...query,preference:'favorite',name:'Joseph'}
const rows=[row,{id:'other',type:'identity',preference:'patron'}]
const change={...query,...favorite,selected:false}
assert.deepEqual(optimisticSaintPreference(rows,{},change),[rows[1]])
assert.deepEqual(applySaintPreference(rows,{},change,'patron'),[{...row,preference:'patron'},rows[1]])
assert.equal(rows[0].preference,'favorite')
const queue=createSaintWriteQueue()
let resolveFirst,events=[]
const first=queue.enqueue('session-a',()=>new Promise(resolve=>{resolveFirst=resolve;events.push('first')}))
const second=queue.enqueue('session-a',()=>{events.push('second');return 'both'})
const read=queue.settled('session-a').then(()=>events.push('read'))
await queue.settled('session-b')
assert.deepEqual(events,['first'])
assert.ok(queue.pending('session-a'))
resolveFirst('favorite')
assert.equal(await first,'favorite')
assert.equal(await second,'both')
await read
assert.deepEqual(events,['first','second','read'])
assert.ok(!queue.pending('session-a'))
const failed=queue.enqueue('session-a',()=>{throw Error('network')})
const recovered=queue.enqueue('session-a',()=> 'patron')
await assert.rejects(failed,/network/)
assert.equal(await recovered,'patron')
await queue.settled('session-a')
console.log('Optimistic independent memberships, list reconciliation, session write ordering and failure recovery passed.')

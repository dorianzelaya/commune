import assert from 'node:assert/strict'
import { directoryGroups, loadDirectoryPages } from '../src/utils/saintsDirectory.js'
const groupSample = [
  {
    "id": "1",
    "name": "Saints Cornelius and Cyprian"
  },
  {
    "id": "2",
    "name": "Saint Agatha"
  },
  {
    "id": "3",
    "name": "Saints Cosmas and Damian"
  },
  {
    "id": "4",
    "name": "St. Damasus"
  },
  {
    "id": "5",
    "name": "Saint Andrew"
  },
  {
    "id": "6",
    "name": "Blessed Virgin Mary"
  }
]
assert.equal(directoryGroups(groupSample,'en').map(([k])=>k).join(''),'ACDV')
assert.equal(directoryGroups([{id:'1',name:'Santos Cirilo y Metodio'},{id:'2',name:'Santa Águeda'},{id:'3',name:'San Ñuno'},{id:'4',name:'San Nicolás'},{id:'5',name:'San Óscar'}],'es').map(([k])=>k).join(','),'A,C,N,Ñ,O')
const rows = Array.from({length:264},(_,i)=>({type:'celebration',id:String(i),name:'Saint '+i}))
const meta = {release_id:'one',lang:'en',visibility:'approved'}
const page = offset => ({meta,total:264,items:rows.slice(offset,offset+100),next_offset:offset+100<264?offset+100:null,page_token:offset+100<264?'token':null})
const offsets=[]
const all=await loadDirectoryPages(async(o,t)=>{offsets.push(o);assert.equal(t,o?'token':null);return page(o)})
assert.equal(all.items.length,264)
assert.deepEqual(offsets,[0,100,200])
let attempts=0
const retry=await loadDirectoryPages(async(o)=>{if(o===0)attempts++;if(o===100&&attempts===1)throw Object.assign(Error('stale'),{status:409});return page(o)})
assert.equal(attempts,2)
assert.equal(retry.items.length,264)
await assert.rejects(loadDirectoryPages(async(o)=>({...page(o),next_offset:0})))
await assert.rejects(loadDirectoryPages(async(o)=>({...page(o),items:[rows[0],rows[0]]})))
console.log('Saints directory checks passed')

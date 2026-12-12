import assert from 'node:assert/strict'
import { createLandingCache, prepareLandingArtwork, prepareLandingSnapshot } from '../src/utils/saintsLandingCache.js'
let clock=0, calls=0, resolve
const cache=createLandingCache(()=>clock,300000)
const a=cache.load('today/en/sunday',()=>{calls++;return new Promise(r=>{resolve=r})})
const b=cache.load('today/en/sunday',()=>{throw Error('duplicate')})
assert.equal(a,b)
assert.equal(cache.peek('today/en/sunday'),null)
await Promise.resolve()
const snapshot={meta:{release_id:'a'},featured_article:{id:'saint'}}
resolve(snapshot)
assert.equal(await a,snapshot)
clock=20000
assert.equal(cache.peek('today/en/sunday'),snapshot)
assert.equal(await cache.load('today/en/sunday',()=>{throw Error('unnecessary fetch')}),snapshot)
assert.equal(calls,1)
for(const key of ['tomorrow/en/sunday','today/es/sunday','today/en/thursday'])assert.equal(cache.peek(key),null)
clock=300001
assert.equal(cache.peek('today/en/sunday'),null)
await cache.load('today/en/sunday',async()=>snapshot)
cache.invalidateRelease('b')
assert.equal(cache.peek('today/en/sunday'),null)
await assert.rejects(cache.load('failed',async()=>{throw Error('503')}))
assert.equal(cache.peek('failed'),null)
assert.equal(await cache.load('failed',async()=>snapshot),snapshot)
const artwork={state:'approved_asset',url:'/saints-artwork/test.webp'}
let image,decode,done=false
const prepared=prepareLandingSnapshot(snapshot,()=>artwork,work=>prepareLandingArtwork(work,{
  origin:'https://example.com',
  createImage:()=>{image={naturalWidth:300,naturalHeight:600,decode:()=>new Promise(r=>{decode=r})};return image}
})).then(value=>{done=true;return value})
assert.equal(image.src,'https://example.com/saints-artwork/test.webp')
image.onload()
await Promise.resolve()
assert.equal(done,false)
decode()
const result=await prepared
assert.equal(result.featured_artwork.width,300)
assert.equal(result.featured_artwork.height,600)
assert.equal(result.artwork_unavailable,false)
assert.equal(await prepareLandingArtwork({...artwork,url:'//other.example/test.webp'},{origin:'https://example.com'}),null)
const broken=await prepareLandingSnapshot(snapshot,()=>artwork,work=>prepareLandingArtwork(work,{
  origin:'https://example.com',timeoutMs:5,createImage:()=>({})
}))
assert.equal(broken.featured_artwork,null)
assert.equal(broken.artwork_unavailable,true)
await cache.load('broken',async()=>broken)
clock+=15001
assert.equal(cache.peek('broken'),null)
cache.clear()
assert.equal(cache.peek('failed'),null)
console.log('Daily snapshot reuse, key isolation, expiry, release invalidation, image decode and bounded fallback passed')

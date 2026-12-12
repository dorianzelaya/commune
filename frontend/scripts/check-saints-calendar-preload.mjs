import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { calendarMonthEndpoint, prefetchTarget } from '../src/utils/saintsNavigation.js'
import { createLandingCache } from '../src/utils/saintsLandingCache.js'
const en='en', es='es', sunday='us_ascension_sunday', thursday='us_ascension_thursday'
const today='2026-12-12', key=calendarMonthEndpoint(today,en,sunday)
assert.equal(key,'/calendar/month/2026/12?lang=en&profile=us_ascension_sunday')
assert.equal(calendarMonthEndpoint('2026-12-25',en,sunday),key)
assert.equal(prefetchTarget('/saints-feasts/calendar',en,sunday,today).path,key)
assert.equal(prefetchTarget('/saints-feasts/calendar?date=2027-01-04&profile='+thursday,es,sunday,today).path,calendarMonthEndpoint('2027-01-01',es,thursday))
assert.equal(prefetchTarget('/saints-feasts/calendar?date=2027-02-30',en,sunday,today).path,key)
assert.equal(prefetchTarget('/saints-feasts/calendar',en,sunday),null)
let time=0,calls=0,finish
const cache=createLandingCache(()=>time,300000,8)
const prefetch=cache.load(key,()=>{calls++;return new Promise(r=>{finish=r})})
const navigation=cache.load(key,()=>{throw Error('duplicate request')})
assert.equal(prefetch,navigation)
assert.equal(cache.peek(key),null)
await Promise.resolve()
const data={meta:{release_id:'approved-release',lang:en,visibility:'approved'},days:[{date:today}]}
finish(data)
assert.equal(await navigation,data)
assert.equal(cache.peek(key),data)
assert.equal(calls,1)
for(const k of [calendarMonthEndpoint('2027-01-01',en,sunday),calendarMonthEndpoint(today,es,sunday),calendarMonthEndpoint(today,en,thursday)])assert.equal(cache.peek(k),null)
time=300001
assert.equal(cache.peek(key),null)
await cache.load(key,async()=>data)
cache.invalidateRelease('changed-release')
assert.equal(cache.peek(key),null)
await assert.rejects(cache.load(key,async()=>{throw Error('network')}))
assert.equal(cache.peek(key),null)
const source=readFileSync(new URL('../src/pages/SaintsFeasts.jsx',import.meta.url),'utf8')
assert.match(source,/endpoint = calendarMonthEndpoint\(day, lang, profile\)/)
assert.match(source,/prefetchSaintsMonth\(shiftCivilMonth\(monthStart, -1\)/)
assert.match(source,/prefetchSaintsMonth\(shiftCivilMonth\(monthStart, 1\)/)
const app=readFileSync(new URL('../src/App.jsx',import.meta.url),'utf8')
assert.match(app,/prefetchSaintsMonth\(today, lang\)/)
const calendar=readFileSync(new URL('../src/pages/saintsFeasts/Calendar.jsx',import.meta.url),'utf8')
assert.match(calendar,/if \(pending && !data\) return/)
console.log('Calendar month prefetch, cache isolation, request reuse, release invalidation and cold state checks passed')

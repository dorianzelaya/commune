import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const require=createRequire(import.meta.url)
const {chromium}=require(process.env.COMMUNE_PLAYWRIGHT||'playwright')
const base='http://127.0.0.1:4173'
const browser=await chromium.launch(process.env.COMMUNE_CHROME?{executablePath:process.env.COMMUNE_CHROME}:{})
try {
  for(const lang of process.argv[2]?[process.argv[2]]:['en','es']){
    const ctx=await browser.newContext({viewport:{width:390,height:844},locale:lang,reducedMotion:'reduce',serviceWorkers:'block'})
    const token='header.'+Buffer.from(JSON.stringify({sub:'1'})).toString('base64url')+'.signature'
    const last={bookSlug:'genesis',bookName:'Genesis',chapter:2}
    const legacy={id:'john-3-16',bookSlug:'john',bookName:'John',chapter:3,verse:16,verseEnd:17,text:'TEST FIXTURE'}
    const data={language:lang,theme_mode:'violet',bible_last_read:JSON.stringify(last),saved_verses:JSON.stringify([legacy])}
    await ctx.addInitScript(({token,data})=>{
      if(!localStorage.getItem('token')){
        localStorage.setItem('token',token)
        for(const [k,v] of Object.entries(data))localStorage.setItem(k,v)
      }
    },{token,data})
    await ctx.route('**/*',async route=>{
      const url=new URL(route.request().url())
      if(url.origin!==base)return route.abort()
      if(!url.pathname.startsWith('/test-api/'))return route.continue()
      const p=url.pathname.slice('/test-api'.length)
      if(p==='/auth/me')return route.fulfill({json:{id:1,first_name:'Test',email:'test@example.invalid'}})
      if(p==='/auth/state')return route.fulfill({json:{data}})
      if(p.startsWith('/bible/chapter/'))return route.fulfill({json:{verses:Array.from({length:36},(_,i)=>({verse:i+1,text:'TEST FIXTURE '+(i+1)+' '+('sample '.repeat(25))}))}})
      return route.fulfill({status:404,json:{detail:'Mock route not needed'}})
    })
    const page=await ctx.newPage()
    page.setDefaultTimeout(15000)
    await page.goto(base+'/bible')
    console.log(lang,'opening Continue Reading')
    await page.locator('.bible-continue-card').click()
    for(const n of [5,6,9])await page.locator('.bible-verse[data-verse="'+n+'"]').click()
    console.log(lang,'saving three selected verses')
    await page.locator('.bible-action-btn').first().click()
    await page.waitForFunction(()=>JSON.parse(localStorage.getItem('saved_verses')||'[]').length===2)
    let rows=await page.evaluate(()=>JSON.parse(localStorage.getItem('saved_verses')))
    assert.deepEqual(rows.find(v=>v.bookSlug==='genesis').verseNums,[5,6,9])
    await page.locator('.back-button').click()
    await page.locator('.bible-shelf-btn').first().click()
    console.log(lang,'opening nonconsecutive grouped entry')
    await page.locator('.bible-search-result').filter({hasText:'5-6, 9'}).click()
    await page.locator('.bible-verse.selected[data-verse="5"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[5,6,9])
    await page.locator('.back-button').click()
    console.log(lang,'opening legacy range')
    await page.locator('.bible-search-result').filter({hasText:'16-17'}).click()
    await page.locator('.bible-verse.selected[data-verse="16"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[16,17])
    console.log(lang,'checking first-verse alignment')
    await page.waitForFunction(()=>{
      const v=document.querySelector('.bible-verse[data-verse="16"]'),s=v?.closest('.page-content')
      if(!v||!s||s.scrollTop<=0)return false
      const margin=parseFloat(getComputedStyle(v).scrollMarginTop)||0
      const padding=parseFloat(getComputedStyle(s).scrollPaddingTop)||0
      const actual=v.getBoundingClientRect().top-s.getBoundingClientRect().top-s.clientTop
      const header=document.querySelector('.page-header')
      return Math.abs(actual-margin-padding)<12 &&
        (!header||v.getBoundingClientRect().top>=header.getBoundingClientRect().bottom-2)
    })
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    await page.locator('.back-button').click()
    await page.locator('.back-button').click()
    assert.ok(await page.locator('.bible-continue-card').isVisible())
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    console.log(lang,'Continue Reading and return navigation passed')
    await ctx.close()
  }
  console.log('Saved verse browser: grouped save, exact highlights, first-verse scroll, Back, Continue Reading in English and Spanish')
} finally {await browser.close()}

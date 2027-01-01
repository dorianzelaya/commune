import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
const require=createRequire(import.meta.url)
const {chromium,webkit,devices}=require(process.env.COMMUNE_PLAYWRIGHT||'playwright')
const base='http://127.0.0.1:4173'
const useWebKit=process.env.COMMUNE_WEBKIT==='1'
const mobile=useWebKit||process.env.COMMUNE_TOUCH==='1'
const browser=useWebKit?await webkit.launch():await chromium.launch(process.env.COMMUNE_CHROME?{executablePath:process.env.COMMUNE_CHROME}:{})
try {
  for(const lang of process.argv[2]?[process.argv[2]]:['en','es']){
    const ctx=await browser.newContext({...mobile?devices['iPhone 13']:{viewport:{width:390,height:844}},locale:lang,reducedMotion:mobile?'no-preference':'reduce',serviceWorkers:'block'})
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
      if(p.startsWith('/bible/chapter/')){
        // Delay an uncached chapter to exercise the render/scroll handoff.
        if(p.includes('/john/3'))await new Promise(resolve=>setTimeout(resolve,300))
        return route.fulfill({json:{verses:Array.from({length:36},(_,i)=>({verse:i+1,text:'TEST FIXTURE '+(i+1)+' '+('sample '.repeat(25))}))}})
      }
      return route.fulfill({status:404,json:{detail:'Mock route not needed'}})
    })
    const page=await ctx.newPage()
    const press=locator=>mobile?locator.tap():locator.click()
    page.setDefaultTimeout(15000)
    await page.goto(base+'/bible')
    console.log(lang,'opening Continue Reading')
    await press(page.locator('.bible-continue-card'))
    for(const n of [5,6,9])await press(page.locator('.bible-verse[data-verse="'+n+'"]'))
    console.log(lang,'saving three selected verses')
    await press(page.locator('.bible-action-btn').first())
    await page.waitForFunction(()=>JSON.parse(localStorage.getItem('saved_verses')||'[]').length===2)
    let rows=await page.evaluate(()=>JSON.parse(localStorage.getItem('saved_verses')))
    assert.deepEqual(rows.find(v=>v.bookSlug==='genesis').verseNums,[5,6,9])
    await press(page.locator('.back-button'))
    await press(page.locator('.bible-shelf-btn').first())
    console.log(lang,'opening nonconsecutive grouped entry')
    const groupLink=page.locator('a.bible-saved-link').filter({hasText:'5-6, 9'})
    assert.equal(await groupLink.getAttribute('href'),'/bible#saved/genesis/2/5,6,9')
    assert.equal(await groupLink.locator('.bible-saved-chevron').count(),1)
    // Tap the displayed text, not just the center of the enclosing card.
    await press(groupLink.locator('.bible-search-text'))
    await page.waitForURL('**/bible#saved/genesis/2/5,6,9')
    await page.locator('.bible-verse.selected[data-verse="5"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[5,6,9])
    await press(page.locator('.back-button'))
    console.log(lang,'opening legacy range')
    const legacyLink=page.locator('a.bible-saved-link').filter({hasText:'16-17'})
    assert.equal(await legacyLink.getAttribute('href'),'/bible#saved/john/3/16,17')
    await press(legacyLink.locator('.bible-search-ref'))
    await page.waitForURL('**/bible#saved/john/3/16,17')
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
    // Re-open via the real destination, independently of in-place reader state.
    await press(page.locator('.back-button'))
    await press(page.locator('a.bible-saved-link').filter({hasText:'16-17'}))
    await page.waitForURL('**/bible#saved/john/3/16,17')
    await page.waitForFunction(()=>{
      const v=document.querySelector('.bible-verse.selected[data-verse="16"]'),s=v?.closest('.page-content')
      return v&&s&&s.scrollTop>0&&v.getBoundingClientRect().top>=document.querySelector('.page-header').getBoundingClientRect().bottom-2
    })
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[16,17])
    await press(page.locator('.back-button'))
    await press(page.locator('.back-button'))
    await page.locator('.bible-continue-card').waitFor()
    assert.ok(await page.locator('.bible-continue-card').isVisible())
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    // The separate Daily Walk > My Verses view must navigate as well.
    // Exercise the actual screen the owner reported, not just Bible's shelf.
    // Retain the just-saved account state in this isolated API fixture.
    Object.assign(data,await page.evaluate(()=>({saved_verses:localStorage.getItem('saved_verses'),bible_last_read:localStorage.getItem('bible_last_read')})))
    await page.goto(base+'/daily-walk')
    await press(page.locator('[data-walk-view="verses"]'))
    await page.waitForURL('**/daily-walk?view=verses')
    const walkLink=page.locator('a.daily-walk-verse-link').filter({hasText:'5-6, 9'})
    assert.equal(await walkLink.getAttribute('href'),'/bible#saved/genesis/2/5,6,9')
    assert.equal(await walkLink.locator('.bible-saved-chevron').count(),1)
    assert.equal(await walkLink.locator('button').count(),0,'unsave must not be nested in link')
    await press(walkLink.locator('.saved-verse-text'))
    await page.waitForURL('**/bible#saved/genesis/2/5,6,9')
    await page.locator('.bible-verse.selected[data-verse="5"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[5,6,9])
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    await press(page.locator('.back-button'))
    await page.waitForURL('**/daily-walk?view=verses')
    const walkLegacy=page.locator('a.daily-walk-verse-link').filter({hasText:'16-17'})
    await press(walkLegacy.locator('.saved-verse-ref'))
    await page.waitForURL('**/bible#saved/john/3/16,17')
    await page.locator('.bible-verse.selected[data-verse="16"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[16,17])
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    await press(page.locator('.back-button'))
    await page.waitForURL('**/daily-walk?view=verses')
    await page.waitForFunction(()=>document.querySelectorAll('.saved-verse-row').length===2)
    assert.equal(await page.locator('.saved-verse-row').count(),2)
    // A direct bookmarked URL also works on a fresh document load.
    await page.goto(base+'/bible#saved/john/3/16,17')
    await page.reload()
    await page.locator('.bible-verse.selected[data-verse="16"]').waitFor()
    assert.deepEqual(await page.locator('.bible-verse.selected').evaluateAll(a=>a.map(v=>Number(v.dataset.verse))),[16,17])
    assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('bible_last_read'))),last)
    console.log(lang,'Continue Reading, direct link and return navigation passed')
    await ctx.close()
  }
  console.log('Saved verse browser: grouped save, exact highlights, first-verse scroll, Back, Continue Reading in English and Spanish')
} finally {await browser.close()}

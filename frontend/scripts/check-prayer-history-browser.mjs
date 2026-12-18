import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
const { chromium } = require(process.env.COMMUNE_PLAYWRIGHT || 'playwright')
import { mkdir } from 'node:fs/promises'

const base = 'http://127.0.0.1:4173'
const browser = await chromium.launch(process.env.COMMUNE_CHROME ? { executablePath: process.env.COMMUNE_CHROME } : {})
const day = offset => {
  const d = new Date()
  d.setUTCDate(d.getUTCDate() + offset)
  return d.toISOString().slice(0,10)
}
const today = day(0), yesterday = day(-1)
const errors = []
await mkdir('test-artifacts/daily-walk', {recursive:true})
async function fixture(id, lang, seed) {
  const ctx = await browser.newContext({viewport:{width:390,height:844},timezoneId:'UTC',locale:lang,reducedMotion:'reduce',serviceWorkers:'block'})
  const dates = new Set(seed)
  let posts = 0
  const token = 'header.' + Buffer.from(JSON.stringify({sub:String(id)})).toString('base64url') + '.signature'
  await ctx.addInitScript(({token,lang}) => {
    if (!localStorage.getItem('token')) {
      localStorage.setItem('token',token)
      localStorage.setItem('language',lang)
      localStorage.setItem('theme_mode','violet')
    }
  }, {token,lang})
  // All non-local requests are blocked; never touch production services.
  await ctx.route('**/*', async route => {
    const url = new URL(route.request().url())
    if (url.origin !== base) return route.abort()
    if (!url.pathname.startsWith('/test-api/')) return route.continue()
    const path = url.pathname.slice('/test-api'.length)
    const fulfill = json => route.fulfill({json})
    if (path === '/auth/me') return fulfill({id,first_name:'Test',email:'test@example.invalid'})
    if (path === '/auth/state') return fulfill({data:{language:lang,theme_mode:'violet',prayer_streak:JSON.stringify({v:2,count:12,lastDate:yesterday})}})
    if (path === '/auth/prayer-days') {
      if (route.request().method() === 'POST') {
        posts++
        const payload = route.request().postDataJSON()
        assert.equal(payload.account_id,String(id))
        for (const date of payload.dates) dates.add(date)
      }
      return fulfill({account_id:String(id),dates:[...dates].sort()})
    }
    return route.fulfill({status:404,json:{detail:'Mock route not needed'}})
  })
  const page = await ctx.newPage()
  page.setDefaultTimeout(15000)
  page.on('pageerror',error=>errors.push(error.message))
  return {ctx,page,dates,posts:()=>posts}
}
async function waitCount(page,value) {
  await page.waitForFunction(v=>document.querySelector('.profile-streak-count')?.textContent===v,value)
}
try {
  const f = await fixture(1,'en',[yesterday])
  await f.page.goto(base+'/daily-walk')
  await waitCount(f.page,'1 day')
  assert.equal(f.posts(),0,'opening Daily Walk must not count')
  assert.equal(await f.page.locator('.walk-streak-day').count(),7)
  assert.equal(await f.page.locator('.walk-streak-dot.is-prayed').count(),1)
  assert.match(await f.page.locator('.walk-streak-actions').innerText(),/Previous visit streak: 12 days/)
  await f.page.screenshot({path:'test-artifacts/daily-walk/en-before.png'})
  await f.ctx.setOffline(true)
  await f.page.waitForFunction(()=>!navigator.onLine)
  await f.page.locator('.walk-streak-mark').click()
  await waitCount(f.page,'2 days')
  assert.equal(f.posts(),0)
  assert.match(await f.page.locator('.walk-streak-actions').innerText(),/Waiting to sync/)
  assert.equal(await f.page.locator('.walk-streak-mark').isDisabled(),true)
  await f.ctx.setOffline(false)
  await f.page.waitForFunction(()=>document.querySelector('.walk-streak-actions') && !document.querySelector('.walk-streak-actions').textContent.includes('Waiting to sync'))
  assert.equal(f.posts(),1)
  assert.ok(f.dates.has(today))
  await f.page.reload()
  await waitCount(f.page,'2 days')
  assert.equal(await f.page.locator('.walk-streak-mark').isDisabled(),true)
  assert.equal(f.posts(),1)
  await f.page.setViewportSize({width:320,height:700})
  for (const theme of ['crimson','blue','green','violet','white','red','rose']) {
    await f.page.evaluate(theme=>document.documentElement.dataset.color=theme,theme)
    const fits=await f.page.locator('.walk-streak-week').evaluate(el=>{
      const parent=el.getBoundingClientRect()
      return el.scrollWidth<=el.clientWidth+1 && [...el.querySelectorAll('.walk-streak-dot')].every(dot=>{
        const r=dot.getBoundingClientRect()
        return r.left>=parent.left && r.right<=parent.right
      })
    })
    assert.ok(fits,'week overflow: '+theme)
    await f.page.screenshot({path:'test-artifacts/daily-walk/en-'+theme+'.png'})
  }
  await f.ctx.close()

  const g = await fixture(2,'es',[])
  await g.page.goto(base+'/rosary')
  await g.page.locator('.rosary-today-btn').click()
  assert.equal(g.posts(),0,'starting Rosary must not count')
  // Exit partway through and resume, then complete the actual guided session.
  await g.page.locator('.rosary-next-btn').click()
  await g.page.locator('.rosary-exit-btn').click()
  assert.equal(g.posts(),0,'interrupted Rosary must not count')
  await g.page.locator('.rosary-continue-btn').click()
  console.log('Resumed guided Rosary')
  for(let i=0;i<150;i++){
    if(await g.page.locator('.rosary-finished-heading').count()) break
    await g.page.locator('.rosary-next-btn').click()
  }
  await g.page.locator('.rosary-finished-heading').waitFor()
  await g.page.waitForFunction(()=>JSON.parse(localStorage.getItem('commune_prayer_days_v1:2:confirmed')||'[]').length===1)
  assert.equal(g.posts(),1)
  await g.page.goto(base+'/daily-walk')
  await waitCount(g.page,'1 día')
  assert.equal(await g.page.locator('.walk-streak-mark').innerText(),'Oración registrada hoy')
  assert.equal(g.posts(),1)
  await g.page.screenshot({path:'test-artifacts/daily-walk/es-after-rosary.png'})
  await g.ctx.close()
  assert.deepEqual(errors,[])
  console.log('Browser: manual check-in, offline retry, reload, seven themes, interrupted/resumed Rosary, Spanish passed')
} finally { await browser.close() }

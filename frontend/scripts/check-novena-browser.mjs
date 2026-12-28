import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdir} from 'node:fs/promises'
const require=createRequire(import.meta.url)
const {chromium}=require(process.env.COMMUNE_PLAYWRIGHT||'playwright')
const base='http://127.0.0.1:4173'
const browser=await chromium.launch(process.env.COMMUNE_CHROME?{executablePath:process.env.COMMUNE_CHROME}:{})
const date=offset=>{const d=new Date();d.setUTCDate(d.getUTCDate()+offset);return d.toISOString().slice(0,10)}
const today=date(0), yesterday=date(-1), earlier=date(-2)
const accounts=new Map(), errors=[]
let requests=0,writes=0,failNext=false
const gate=process.argv[2]
assert.ok(['closed','fixture','research','release'].includes(gate))
const catalogId=gate==='release'?'st-joseph-seven-sorrows-joys-raccolta':'fixture'
const catalogRevision=gate==='release'?'raccolta-1910-en-1860-es-v1':'v1'
const releaseEditions=gate==='release'?(await import('../src/data/novenaCatalog.js')).APPROVED_NOVENAS:[]
const snapshot=id=>{if(!accounts.has(id))accounts.set(id,{account_id:id,active:[],recent:[]});return accounts.get(id)}
const run=(id,startDate,completedDates=[],cid=catalogId,rev=catalogRevision)=>({id,catalogId:cid,catalogRevision:rev,startDate,completedDates,status:'active',revision:completedDates.length,restartedFrom:null})
await mkdir('test-artifacts/novenas',{recursive:true})
async function session(id,lang='en'){
 let getDelay=0,readCount=0
 const ctx=await browser.newContext({viewport:{width:390,height:844},timezoneId:'UTC',locale:lang,reducedMotion:'reduce',serviceWorkers:'block'})
 const token='header.'+Buffer.from(JSON.stringify({sub:id})).toString('base64url')+'.signature'
 await ctx.addInitScript(({token,lang})=>{localStorage.setItem('token',token);localStorage.setItem('language',lang);localStorage.setItem('theme_mode','violet')},{token,lang})
 await ctx.route('**/*',async route=>{
   const req=route.request(),url=new URL(req.url())
   if(url.origin!==base)return route.abort()
   if(!url.pathname.startsWith('/test-api/'))return route.continue()
   const path=url.pathname.slice('/test-api'.length), method=req.method()
   const reply=(json,status=200)=>route.fulfill({json,status})
   if(path==='/auth/me')return reply({id:Number(id),first_name:'Test',email:'test@example.invalid'})
   if(path==='/auth/state')return reply({data:{language:lang,theme_mode:'violet'}})
   if(path==='/auth/prayer-days')return reply({account_id:id,dates:[]})
   if(path==='/auth/daily-routine'&&method==='GET')return reply({account_id:id,date:url.searchParams.get('day'),revision:0,schedule_version:1,practices:[],completed:[]})
   if(!path.startsWith('/auth/novenas'))return reply({detail:'Mock route not needed'},404)
   requests++
   assert.equal(req.headers().authorization,'Bearer '+token)
   const s=snapshot(id)
   if(method==='GET'){readCount++;if(getDelay)await new Promise(resolve=>setTimeout(resolve,getDelay));return reply(s)}
   writes++
   const p=req.postDataJSON()
   assert.equal(p.account_id,id)
   if(failNext){failNext=false;return reply({detail:'Test conflict'},409)}
   if(path==='/auth/novenas'&&method==='POST'){
     assert.ok(gate==='release'?releaseEditions.some(e=>e.id===p.catalog_id&&e.revision===p.catalog_revision):p.catalog_id===catalogId&&p.catalog_revision===catalogRevision);assert.equal(p.date,today)
     const next=run(p.id,p.date,[],p.catalog_id,p.catalog_revision);s.active.push(next);return reply(next)
   }
   const [, , ,rid,action]=path.split('/')
   const r=s.active.find(x=>x.id===rid)
   assert.ok(r);assert.equal(p.revision,r.revision)
   if(action==='completion'){
     assert.equal(p.day,r.completedDates.length+1);assert.equal(p.date,today)
     if(r.completedDates.length&&r.completedDates.at(-1)===earlier)assert.equal(p.continue_after_gap,true)
     r.completedDates.push(p.date);r.revision++
     if(r.completedDates.length===9){r.status='completed';s.active=s.active.filter(x=>x.id!==rid);s.recent.unshift(r)}
     return reply(r)
   }
   if(action==='abandon'||action==='restart'){
     r.status='abandoned';r.revision++;s.active=s.active.filter(x=>x.id!==rid);s.recent.unshift(r)
     if(action==='abandon')return reply(r)
     const next={...run(p.id,p.date,[],r.catalogId,r.catalogRevision),restartedFrom:rid};s.active.push(next)
     return reply({previous:r,next})
   }
   return reply({detail:'Unknown mock mutation'},404)
 })
 const page=await ctx.newPage()
 page.setDefaultTimeout(15000)
 page.on('pageerror',error=>errors.push(error.message))
 return {ctx,page,delayReads:ms=>{getDelay=ms},reads:()=>readCount}
}
const btn=(page,name)=>page.getByRole('button',{name,exact:true})
async function open(page){await page.locator('.novena-row').first().click();await page.locator('.novena-text').first().waitFor()}
async function count(page,n){await page.waitForFunction(n=>document.querySelectorAll('.novena-days .is-recorded').length===n,n)}
// Sample every animation frame across navigation, not merely the settled UI.
// The existing page may remain visible until route commit, but the new page
// must never display a generic reader header or a partial accordion.
async function traceFrames(page,path){
 await page.evaluate(path=>{
   const trace={path,frames:[],done:false}
   window.__novenaTrace=trace
   function sample(){
     if(trace.done)return
     if(location.pathname===path){
       const reader=document.querySelector('.novena-page')
       const walk=document.querySelector('.walk-novena-section')
       trace.frames.push({launch:!!document.querySelector('.app-launch'),reader:!!reader,
         heading:document.querySelector('.page-header h1')?.textContent??null,
         prayer:!!reader?.querySelector('.novena-text'),
         readerCount:reader?.querySelectorAll('.novena-days span').length??0,
         readerRecorded:reader?.querySelectorAll('.novena-days .is-recorded').length??0,
         walk:!!walk,expanded:walk?.querySelector('.walk-novena-toggle')?.getAttribute('aria-expanded'),
         tracks:walk?.querySelectorAll('.walk-novena-track span').length??0,
         recorded:walk?.querySelectorAll('.walk-novena-track .is-recorded').length??0,
         status:!!walk?.querySelector('.walk-novena-status')})
     }
     requestAnimationFrame(sample)
   }
   requestAnimationFrame(sample)
 },path)
}
async function endFrames(page){
 // Ensure the final committed view has actually been painted.
 return page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>{
   const t=window.__novenaTrace;t.done=true;resolve(t.frames)
 }))))
}
function assertReaderFrames(frames,title,recorded){
 const shown=frames.filter(f=>f.reader)
 assert.ok(shown.length,'reader frame was never captured')
 assert.ok(!frames.some(f=>f.launch),'warm reader flashed loading screen')
 for(const f of shown){assert.equal(f.heading,title);assert.equal(f.prayer,true);assert.equal(f.readerCount,9);assert.equal(f.readerRecorded,recorded)}
}
function assertWalkFrames(frames,editions,recorded){
 const shown=frames.filter(f=>f.walk)
 assert.ok(shown.length,'Daily Walk frame was never captured')
 assert.ok(!frames.some(f=>f.launch),'warm Daily Walk flashed loading screen')
 for(const f of shown){assert.equal(f.expanded,'true');assert.equal(f.tracks,editions*9);assert.equal(f.recorded,recorded);assert.equal(f.status,false)}
}
async function fit(page){
 const ok=await page.locator('.novena-days').evaluate(el=>{const box=el.getBoundingClientRect();return el.scrollWidth<=el.clientWidth+1&&[...el.children].every(c=>{const b=c.getBoundingClientRect();return b.left>=box.left-1&&b.right<=box.right+1})})
 assert.ok(ok,'nine-day strip overflows')
}
try{
 if(gate==='closed'){
   for(const lang of ['en','es']){
     const {ctx,page}=await session(lang==='en'?'1':'2',lang)
     await page.goto(base+'/novenas?from=walk&run=00000000-0000-4000-8000-000000000001')
     await page.waitForURL('**/prayers')
     await page.locator('.prayers-row').first().waitFor()
     assert.equal(await page.locator('.novena-page').count(),0)
     assert.equal(await page.getByText('Novenas',{exact:true}).count(),0)
     await page.goto(base+'/daily-walk')
     await page.locator('.page-header h1').waitFor()
     assert.equal(await page.locator('.walk-novena-section').count(),0)
     assert.equal(await page.getByText('Novenas',{exact:true}).count(),0)
     await page.goto(base+'/home')
     await page.locator('.page').waitFor()
     assert.equal(await page.getByText('Novenas',{exact:true}).count(),0)
     assert.equal(requests,0,'disabled Novenas must not prefetch or make API requests')
     await ctx.close()
   }
 }else if(gate==='research'||gate==='release'){
   const {languages:researchLanguages}=await import('./prepare-novena-research-preview.mjs')
   const editions=gate==='release'?releaseEditions:[{id:'fixture',revision:'v1',languages:researchLanguages}]
   assert.equal(editions.length,gate==='release'?3:1)
   await mkdir('test-artifacts/novena-research',{recursive:true})
   for(const [index,edition] of editions.entries())for(const lang of ['en','es']){
     const languages=edition.languages
     const account=String(10+index*2+(lang==='es'?1:0))
     const prefix='test-artifacts/novena-research/'+edition.id+'-'+lang
     const {ctx,page}=await session(account,lang)
     await page.goto(base+'/novenas')
     await page.locator('.novena-row').first().waitFor()
     assert.equal(await page.locator('.novena-row').count(),editions.length)
     for(const width of [320,390]){
       await page.setViewportSize({width,height:844})
       await page.screenshot({path:prefix+'-'+width+'-directory.png'})
     }
     await page.getByText(languages[lang].title,{exact:true}).first().click()
     await page.locator('.novena-text').first().waitFor()
     assert.equal(await page.locator('h1').innerText(),languages[lang].title)
     assert.deepEqual(await page.locator('.novena-text').allTextContents(),languages[lang].days[0])
     const source=page.locator('.novena-source')
     assert.equal(await source.getAttribute('href'),languages[lang].sourceUrl)
     assert.equal(await source.innerText(),languages[lang].sourceLabel)
     if(lang==='es')assert.doesNotMatch(await source.innerText(),/printed pp\.|prayer pp\./)
     assert.equal(await source.getAttribute('target'),'_blank')
     const start=btn(page,lang==='en'?'Start novena':'Iniciar novena')
     for(const width of [320,390]){
       await page.setViewportSize({width,height:844})
       for(const theme of ['crimson','blue','green','violet','white','red','rose']){
         await page.evaluate(theme=>{document.documentElement.dataset.color=theme;document.querySelector('.novena-page').scrollTop=0},theme)
         await fit(page)
         assert.ok(await page.locator('.novena-page').evaluate(el=>el.scrollWidth<=el.clientWidth+1),'reader horizontal overflow')
         await page.screenshot({path:'test-artifacts/novena-research/'+lang+'-'+width+'-'+theme+'-top.png'})
         await source.scrollIntoViewIfNeeded()
         assert.ok(await source.isVisible())
         const bounds=await source.boundingBox()
         assert.ok(bounds&&bounds.y>=0&&bounds.y+bounds.height<=844,'source cannot be scrolled into viewport')
         await page.screenshot({path:'test-artifacts/novena-research/'+lang+'-'+width+'-'+theme+'-end.png'})
       }
     }
     await start.click()
     await btn(page,lang==='en'?'Mark day complete':'Marcar día como completado').click()
     await count(page,1)
     assert.equal(snapshot(account).active[0].catalogId,edition.id)
     assert.equal(snapshot(account).active[0].catalogRevision,edition.revision)
     await page.reload();await page.getByText(languages[lang].title,{exact:true}).first().click();await count(page,1)
     assert.deepEqual(await page.locator('.novena-text').allTextContents(),languages[lang].days[0])
     await ctx.close()
   }
   if(gate==='release')for(const lang of ['en','es']){
     const account=lang==='en'?'81':'82'
     const activeEdition=editions[2],fresh=editions[0],rid='00000000-0000-4000-8000-0000000000'+account
     snapshot(account).active.push(run(rid,yesterday,[yesterday],activeEdition.id,activeEdition.revision))
     const {ctx,page,delayReads}=await session(account,lang)
     const section=page.locator('.walk-novena-section'),toggle=section.locator('.walk-novena-toggle')
     const item=e=>section.locator('.walk-novena-item[data-catalog-id="'+e.id+'"]')
     const back=()=>btn(page,lang==='en'?'Back':'Volver').click()
     const mark=()=>btn(page,lang==='en'?'Mark day complete':'Marcar día como completado')
     const checkList=async()=>{
       await toggle.waitFor()
       assert.equal(await toggle.getAttribute('aria-expanded'),'true')
       await item(activeEdition).locator('.walk-novena-track .is-recorded').first().waitFor()
       assert.equal(await section.locator('.walk-novena-preview').count(),editions.length)
       assert.equal(await section.locator('[aria-expanded]').count(),1)
       assert.equal(await section.locator('dialog,details,.novena-text,.walk-novena-browse').count(),0)
       assert.equal(await section.locator('.walk-novena-track span').count(),editions.length*9)
     }
     await page.goto(base+'/daily-walk')
     await toggle.waitFor()
     assert.equal(await toggle.getAttribute('aria-expanded'),'false')
     await toggle.click()
     await checkList()
     for(const width of [320,390]){
       await page.setViewportSize({width,height:844})
       assert.ok(await section.evaluate(el=>el.scrollWidth<=el.clientWidth+1))
       await section.scrollIntoViewIfNeeded()
       await page.screenshot({path:'test-artifacts/novenas/walk-list-'+lang+'-'+width+'.png'})
     }
     delayReads(900)
     await traceFrames(page,'/novenas')
     await item(activeEdition).locator('.walk-novena-preview').click()
     await page.waitForURL('**/novenas?*')
     assert.equal(new URL(page.url()).searchParams.get('run'),rid)
     await page.locator('.novena-text').first().waitFor()
     assert.equal(await page.locator('h1').innerText(),activeEdition.languages[lang].title)
     assert.deepEqual(await page.locator('.novena-text').allTextContents(),activeEdition.languages[lang].days[0])
     assert.equal(await page.locator('.novena-source').getAttribute('href'),activeEdition.languages[lang].sourceUrl)
     assertReaderFrames(await endFrames(page),activeEdition.languages[lang].title,1)
     await mark().click()
     await count(page,2)
     await traceFrames(page,'/daily-walk')
     await back()
     await page.waitForURL('**/daily-walk')
     await checkList()
     await item(activeEdition).locator('.walk-novena-track .is-recorded').nth(1).waitFor()
     assertWalkFrames(await endFrames(page),editions.length,2)
     await traceFrames(page,'/novenas')
     await item(fresh).locator('.walk-novena-preview').click()
     await page.waitForURL('**/novenas?*')
     assert.equal(new URL(page.url()).searchParams.get('edition'),fresh.id)
     await page.locator('.novena-text').first().waitFor()
     assert.equal(await page.locator('h1').innerText(),fresh.languages[lang].title)
     assertReaderFrames(await endFrames(page),fresh.languages[lang].title,0)
     await btn(page,lang==='en'?'Start novena':'Iniciar novena').click()
     await mark().click()
     await count(page,1)
     await traceFrames(page,'/daily-walk')
     await back()
     await page.waitForURL('**/daily-walk')
     await checkList()
     await item(fresh).locator('.walk-novena-track .is-recorded').waitFor()
     assertWalkFrames(await endFrames(page),editions.length,3)
     assert.equal(snapshot(account).active.length,2)
     await ctx.close()
   }
   if(gate==='release')for(const lang of ['en','es']){
     const account=lang==='en'?'83':'84',stopped=editions[0],rid='00000000-0000-4000-8000-0000000000'+account
     snapshot(account).recent.push({...run(rid,yesterday,[],stopped.id,stopped.revision),status:'abandoned',revision:1})
     const {ctx,page}=await session(account,lang)
     await page.goto(base+'/daily-walk')
     const section=page.locator('.walk-novena-section'),toggle=section.locator('.walk-novena-toggle')
     await toggle.click()
     const item=section.locator('.walk-novena-item[data-catalog-id="'+stopped.id+'"]')
     await item.locator('.walk-novena-track').waitFor()
     assert.equal(await section.locator('.walk-novena-preview').count(),editions.length)
     assert.match(await item.locator('.walk-novena-sub').innerText(),lang==='en'?/Stopped/:/Interrumpida/)
     await item.locator('.walk-novena-preview').click()
     await page.waitForURL('**/novenas?*')
     assert.equal(new URL(page.url()).searchParams.get('run'),rid)
     await btn(page,lang==='en'?'Start again':'Volver a empezar').click()
     await btn(page,lang==='en'?'Start novena':'Iniciar novena').waitFor()
     await btn(page,lang==='en'?'Back':'Volver').click()
     await page.waitForURL('**/daily-walk')
     await item.locator('.walk-novena-track').waitFor()
     assert.match(await item.locator('.walk-novena-sub').innerText(),lang==='en'?/Stopped/:/Interrumpida/)
     assert.equal(snapshot(account).recent.length,1)
     assert.equal(snapshot(account).active.length,0)
     await ctx.close()
   }
   if(gate==='release'){
     const account='85',edition=editions[0],rid='00000000-0000-4000-8000-000000000085'
     snapshot(account).active.push(run(rid,yesterday,[yesterday],edition.id,edition.revision))
     const {ctx,page,delayReads}=await session(account)
     delayReads(1400)
     await page.goto(base+'/novenas?from=walk&run='+rid)
     await page.locator('.app-launch').waitFor()
     assert.equal(await page.locator('.novena-page').count(),0,'cold reader must not mount incomplete content')
     await page.locator('.novena-text').first().waitFor()
     assert.equal(await page.locator('h1').innerText(),edition.languages.en.title)
     await count(page,1)
     assert.ok(await page.locator('.novena-page').evaluate(el=>!!el.closest('.page').style.getPropertyValue('--header-h')),'header measured on first complete page')
     await ctx.close()
   }
 }else{
   const a=await session('1')
   const p=a.page
   await p.goto(base+'/prayers')
   await p.getByRole('button',{name:/Novenas/}).click()
   await open(p)
   await btn(p,'Start novena').click()
   await btn(p,'Mark day complete').waitFor()
   await count(p,0)
   await a.ctx.setOffline(true)
   await p.getByText('Connect to the internet to update progress.').waitFor()
   assert.equal(await btn(p,'Mark day complete').isDisabled(),true)
   assert.equal(writes,1)
   await a.ctx.setOffline(false)
   await p.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>b.textContent==='Mark day complete'&&!b.disabled))
   failNext=true
   await btn(p,'Mark day complete').click()
   await p.getByRole('alert').waitFor()
   await count(p,0)
   await btn(p,'Refresh').click()
   await p.getByRole('alert').waitFor({state:'hidden'})
   await btn(p,'Mark day complete').click()
   await p.getByText('Recorded for today',{exact:true}).waitFor()
   await count(p,1)
   assert.equal(await btn(p,'Mark day complete').count(),0)
   assert.deepEqual(snapshot('1').active[0].completedDates,[today])
   for(const width of [320,390]){
     await p.setViewportSize({width,height:844})
     for(const theme of ['crimson','blue','green','violet','white','red','rose']){
       await p.evaluate(theme=>document.documentElement.dataset.color=theme,theme)
       await fit(p)
       await p.screenshot({path:'test-artifacts/novenas/en-'+width+'-'+theme+'.png'})
     }
   }
   await p.reload();await open(p);await count(p,1)
   const b=await session('1','es')
   await b.page.goto(base+'/novenas');await open(b.page);await count(b.page,1)
   await b.page.getByText('Registrado hoy',{exact:true}).waitFor()
   assert.match(await b.page.locator('.novena-text').first().innerText(),/TEST ES/)
   await b.page.screenshot({path:'test-artifacts/novenas/es-reader.png'})
   await btn(b.page,'Reiniciar').click();await btn(b.page,'Cancelar').click()
   await count(b.page,1)
   await btn(b.page,'Reiniciar').click();await btn(b.page,'Confirmar').click()
   await btn(b.page,'Marcar día como completado').waitFor();await count(b.page,0)
   assert.equal(snapshot('1').recent[0].status,'abandoned')
   await btn(b.page,'Interrumpir novena').click();await btn(b.page,'Confirmar').click()
   await b.page.getByText('Interrumpida',{exact:true}).waitFor()
   await a.ctx.close();await b.ctx.close()
   const other=await session('2')
   await other.page.goto(base+'/novenas');await open(other.page)
   await btn(other.page,'Start novena').waitFor();await count(other.page,0)
   assert.equal(snapshot('2').active.length,0)
   await other.ctx.close()
   snapshot('3').active.push(run('00000000-0000-4000-8000-000000000003',earlier,[earlier]))
   const gap=await session('3')
   await gap.page.goto(base+'/novenas');await open(gap.page)
   await btn(gap.page,'Continue after gap').click();await btn(gap.page,'Confirm').click()
   await gap.page.getByText('Recorded for today',{exact:true}).waitFor();await count(gap.page,2)
   await gap.ctx.close()
 }
 assert.deepEqual(errors,[])
 console.log('Novena browser verification passed:',gate)
}finally{await browser.close()}

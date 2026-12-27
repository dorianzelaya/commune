import {useId,useLayoutEffect,useRef,useState} from 'react'
import {APPROVED_NOVENAS} from '../data/novenaCatalog.js'
import {findEdition,latestEditions,readerState,makeNovenaConfirmation,currentNovenaConfirmation} from '../utils/novenaView.js'
import {novenaLabel} from '../i18n/novenaLabels.js'
import '../styles/novenas.css'

function Section({title,children}){
  return <section className="prayers-section"><h2 className="prayers-section-head"><span className="prayers-section-label">{title}</span><span className="prayers-section-rule" aria-hidden="true"/></h2>{children}</section>
}
function Chevron(){return <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>}
function Row({title,sub,onClick}){
  return <button type="button" className="prayers-row novena-row" onClick={onClick}><span className="prayers-row-text"><span className="prayers-row-name">{title}</span><span className="prayers-row-sub">{sub}</span></span><span className="prayers-row-chevron"><Chevron/></span></button>
}
function Progress({count,t}){
  return <div className="novena-progress" role="group" aria-label={t('recorded',{count})}><p className="novena-meta">{t('recorded',{count})}</p><div className="novena-days" aria-hidden="true">{Array.from({length:9},(_,i)=><span key={i} className={i<count?'is-recorded':''}>{i+1}</span>)}</div></div>
}
// Staged only. Parent supplies server-confirmed account snapshots,
// local date, action callbacks, and keys this component by account.
// Successful start/restart callbacks return the confirmed new run;
// parent commits its snapshot before resolving. Never fake completion.
export default function NovenaLibrary({lang='en',catalog=APPROVED_NOVENAS,snapshot=null,today,busy=false,error=false,online=true,onBack,onRefresh,onStart,onComplete,onRestart,onAbandon,initialRunId=null,initialEdition=null,directBack=false,inline=false}){
  const t=(key,vars)=>novenaLabel(lang,key,vars)
  const inlineId=useId()
  const [selection,setSelection]=useState(()=>initialRunId?{runId:initialRunId}:initialEdition)
  const [confirm,setConfirm]=useState(null)
  const [localBusy,setLocalBusy]=useState(false)
  const [localError,setLocalError]=useState(false)
  const pending=useRef(false),dialog=useRef(null),scroll=useRef(null),directoryScroll=useRef(0),generation=useRef(0)
  useLayoutEffect(()=>()=>{generation.current++},[])
  const active=snapshot?.active??[],recent=snapshot?.recent??[]
  const run=selection?.runId?[...active,...recent].find(r=>r.id===selection.runId):selection?active.find(r=>r.catalogId===selection.id):null
  const edition=run?findEdition(catalog,run.catalogId,run.catalogRevision):selection&&!selection.runId?findEdition(catalog,selection.id,selection.revision):null
  const reader=edition?readerState(edition,run,today,lang):null
  const p=reader?.progress
  const confirmation=currentNovenaConfirmation(confirm,run,today)
  useLayoutEffect(()=>{if(confirm&&!confirmation)setConfirm(null)},[confirm,confirmation])
  const modalOpen=inline&&!!selection
  useLayoutEffect(()=>{
    const el=dialog.current
    if(!el||!modalOpen)return
    if(!el.open)el.showModal()
    return ()=>{if(el.open)el.close()}
  },[modalOpen])
  const screen=selection?(selection.runId?'run:'+selection.runId:'edition:'+selection.id+':'+selection.revision):'directory'
  const scrollKey=screen+(reader?':day:'+reader.day:'')
  useLayoutEffect(()=>{if(scroll.current)scroll.current.scrollTop=screen==='directory'?directoryScroll.current:0},[scrollKey,screen])
  // Keep reader identity tied to the selected edition and recorded day.
  const blocked=busy||localBusy||!online||!snapshot
  const open=s=>{directoryScroll.current=scroll.current?.scrollTop??0;setSelection(s);setConfirm(null)}
  const back=()=>{if(busy||localBusy||pending.current)return;if(selection&&!directBack){setConfirm(null);setSelection(null)}else onBack?.()}
  async function act(fn,args,selectNew=false){
    if(blocked||pending.current||!fn)return
    const g=generation.current
    pending.current=true;setLocalBusy(true);setLocalError(false);setConfirm(null)
    try{
      const result=await fn(...args)
      if(g!==generation.current)return
      if(selectNew){if(!result?.id)throw Error('missing confirmed run');setSelection({runId:result.id})}
    }catch{if(g===generation.current)setLocalError(true)}
    finally{pending.current=false;if(g===generation.current)setLocalBusy(false)}
  }
  function confirmAction(){
    if(!run||!confirmation)return
    if(confirmation==='restart')void act(onRestart,[run,today],true)
    if(confirmation==='stop')void act(onAbandon,[run])
    if(confirmation==='gap'&&p?.canComplete&&p.missed)void act(onComplete,[run,today,p.nextDay,true])
  }
  const ask=kind=>setConfirm(makeNovenaConfirmation(kind,run,today))
  const rows=items=>items.map(r=>{
    const e=findEdition(catalog,r.catalogId,r.catalogRevision)
    return <Row key={r.id} title={e?.languages[lang]?.title??t('unavailable')} sub={r.status==='completed'?t('completed'):r.status==='abandoned'?t('abandoned'):t('recorded',{count:r.completedDates.length})} onClick={()=>open({runId:r.id})}/>
  })
  const editions=latestEditions(catalog)
  const readerBody=reader&&<>
        <Section title={t('day',{day:reader.day})}>{reader.blocks.map((block,i)=><p className="prayer-text novena-text" key={i}>{block}</p>)}</Section>
        <div className="novena-actions" aria-busy={busy||localBusy}>
          {!run&&<button type="button" className="routine-primary" disabled={blocked} onClick={()=>void act(onStart,[edition,today],true)}>{localBusy?t('busy'):t('start')}</button>}
          {p?.state==='ready'&&<button type="button" className="routine-primary" disabled={blocked} onClick={()=>void act(onComplete,[run,today,p.nextDay,false])}>{localBusy?t('busy'):t('mark')}</button>}
          {p?.state==='missed-days'&&<><p className="novena-meta">{t('missed')}</p><button type="button" className="routine-primary" disabled={blocked} onClick={()=>ask('gap')}>{t('gap')}</button></>}
          {p?.state==='done-today'&&<div role="status"><p>{t('saved')}</p><p className="novena-meta">{t('tomorrow')}</p></div>}
          {p?.state==='completed'&&<p role="status">{t('completed')}</p>}
          {p?.state==='abandoned'&&<p role="status">{t('abandoned')}</p>}
          {inline&&run&&run.status!=='active'&&!active.some(r=>r.catalogId===run.catalogId)&&editions.some(e=>e.id===run.catalogId)&&<button type="button" className="routine-primary" disabled={blocked} onClick={()=>{const e=editions.find(e=>e.id===run.catalogId);open({id:e.id,revision:e.revision})}}>{t('startAgain')}</button>}
          {p?.state==='date-before-progress'&&<p role="status">{t('date')}</p>}
          {run?.status==='active'&&<div className="novena-secondary"><button type="button" className="routine-small" disabled={blocked||p?.state==='date-before-progress'} onClick={()=>ask('restart')}>{t('restart')}</button><button type="button" className="routine-link" disabled={blocked} onClick={()=>ask('stop')}>{t('stop')}</button></div>}
          {confirmation&&run?.status==='active'&&<div className="novena-notice" role="group" aria-label={t('confirm')}><p>{t(confirmation==='restart'?'restartConfirm':confirmation==='stop'?'stopConfirm':'missed')}</p><div className="novena-secondary"><button type="button" className="routine-small" onClick={()=>setConfirm(null)}>{t('cancel')}</button><button type="button" className="routine-primary" disabled={blocked} onClick={confirmAction}>{t('confirm')}</button></div></div>}
        </div>
        <section className="prayer-about"><h2 className="learn-head"><span className="learn-head-name">{t('source')}</span><span className="learn-head-rule" aria-hidden="true"/></h2><a className="novena-source" href={reader.sourceUrl} target="_blank" rel="noopener noreferrer">{reader.sourceLabel}</a></section>
  </>
  // Same state machine and server-confirmed actions as the full reader.
  // Daily Walk lists only titles and progress; the prayer opens in a modal reader.
  if(inline){
    const locked=busy||localBusy||pending.current
    const statusFor=r=>r?.status==='completed'?t('completed'):r?.status==='abandoned'?t('abandoned'):r?t('active'):t('notStarted')
    const select=s=>{if(!locked)open(s)}
    const currentRows=editions.map(e=>{
      const current=active.find(r=>r.catalogId===e.id)??recent.find(r=>r.catalogId===e.id)
      const shown=current
      const exact=shown?findEdition(catalog,shown.catalogId,shown.catalogRevision):e
      const count=shown?.completedDates.length??0
      const target=current?{runId:current.id}:{id:e.id,revision:e.revision}
      return <div key={e.id} className="walk-novena-item" data-catalog-id={e.id}>
        <button type="button" className="walk-novena-row walk-novena-preview" aria-haspopup="dialog" disabled={locked} onClick={()=>select(target)}>
          <span className="walk-novena-content">
            <span className="walk-novena-name">{exact?.languages[lang]?.title??e.languages[lang].title}</span>
            {snapshot&&<><span className="walk-novena-sub">{statusFor(shown)} · {t('recorded',{count})}</span><span className="walk-novena-track" aria-hidden="true">{Array.from({length:9},(_,i)=><span key={i} className={i<count?'is-recorded':''}/>)}</span></>}
          </span>
          <span className="prayers-row-chevron walk-novena-disclosure" aria-hidden="true"><Chevron/></span>
        </button>
      </div>
    })
    // Preserve access to older records and editions that are no longer in the catalog.
    const otherRuns=[...active,...recent].filter(r=>!editions.some(e=>e.id===r.catalogId&&(active.find(x=>x.catalogId===e.id)??recent.find(x=>x.catalogId===e.id))?.id===r.id))
    return <><div className="walk-novena-list">
      {!online&&<p className="walk-novena-status" role="status">{t('offline')}</p>}
      {(error||localError)&&<div className="novena-notice" role="alert"><p>{t('error')}</p><button type="button" className="routine-small" disabled={locked||!online} onClick={()=>{setLocalError(false);onRefresh?.()}}>{t('retry')}</button></div>}
      {!snapshot&&!error&&<p className="walk-novena-status" role="status">{t('loading')}</p>}
      {currentRows.length?currentRows:<p className="novena-meta">{t('empty')}</p>}
      {!!otherRuns.length&&<details className="walk-novena-history"><summary>{t('history')}</summary>{otherRuns.map(r=>{
        const e=findEdition(catalog,r.catalogId,r.catalogRevision)
        return <div key={r.id}><button type="button" className="walk-novena-row" aria-haspopup="dialog" disabled={locked} onClick={()=>select({runId:r.id,history:true})}><span className="walk-novena-content"><span className="walk-novena-name">{e?.languages[lang]?.title??t('unavailable')}</span><span className="walk-novena-sub">{statusFor(r)} · {t('recorded',{count:r.completedDates.length})}</span></span><span className="prayers-row-chevron walk-novena-disclosure"><Chevron/></span></button></div>
      })}</details>}
    </div>
    <dialog ref={dialog} className="walk-novena-dialog" aria-labelledby={inlineId} onCancel={e=>{e.preventDefault();back()}}>
      {selection&&<>
        <header className="walk-novena-dialog-header">
          <h2 id={inlineId}>{reader?.title??t('title')}</h2>
          <button type="button" className="walk-novena-close" disabled={locked} onClick={back} aria-label={t('close')} autoFocus>×</button>
        </header>
        <div ref={scroll} className="walk-novena-reader">
          {!online&&<p className="novena-meta" role="status">{t('offline')}</p>}
          {(error||localError)&&<div className="novena-notice" role="alert"><p>{t('error')}</p><button type="button" className="routine-small" disabled={locked||!online} onClick={()=>{setLocalError(false);onRefresh?.()}}>{t('retry')}</button></div>}
          {reader?<><Progress count={p?.completed??0} t={t}/>{readerBody}</>:<p className="novena-meta">{t(snapshot?'unavailable':'loading')}</p>}
        </div>
      </>}
    </dialog></>
  }
  return <div className="page">
    <div className="page-header"><button type="button" className="back-button" disabled={busy||localBusy} onClick={back} aria-label={t('back')}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6"/></svg></button><p className="readings-eyebrow">{selection?t('title'):t('nine')}</p><h1 className="struggle-category-title">{reader?.title??t('title')}</h1></div>
    <div key={scrollKey} ref={scroll} className={'page-content '+(selection?'prayer-page':'prayers-page')+' novena-page'}>
      {!online&&<p className="novena-meta" role="status">{t('offline')}</p>}
      {(error||localError)&&<div className="novena-notice" role="alert"><p>{t('error')}</p><button type="button" className="routine-small" disabled={busy||localBusy||!online} onClick={()=>{setLocalError(false);onRefresh?.()}}>{t('retry')}</button></div>}
      {!snapshot&&!error&&<p className="novena-meta" role="status">{t('loading')}</p>}
      {!selection&&<>
        {!!active.length&&<Section title={t('active')}><div className="prayers-panel">{rows(active)}</div></Section>}
        <Section title={t('library')}>{editions.length?<div className="prayers-panel">{editions.map(e=>{
          const existing=active.find(r=>r.catalogId===e.id)
          return <Row key={e.id} title={e.languages[lang]?.title??t('unavailable')} sub={existing?t('continue'):t('nine')} onClick={()=>open(existing?{runId:existing.id}:{id:e.id,revision:e.revision})}/>
        })}</div>:<p className="novena-meta">{t('empty')}</p>}</Section>
        {!!recent.length&&<Section title={t('history')}><div className="prayers-panel">{rows(recent)}</div></Section>}
      </>}
      {selection&&!reader&&snapshot&&<p className="novena-meta">{t('unavailable')}</p>}
      {reader&&<><Progress count={p?.completed??0} t={t}/>{readerBody}</>}
    </div>
  </div>
}

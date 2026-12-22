import { useEffect,useRef,useState } from 'react'
import { useLang } from '../i18n/LanguageContext'
import { useAuth } from '../context/AuthContext'
import { getLocalDateKey } from '../utils/dateKey.js'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { routineRequest,peekRoutine,ROUTINE_CHANGED_EVENT } from '../utils/dailyRoutineApi'
import { PRESETS,MAX_PRACTICES,MAX_LABEL,practiceLabel,progress,scheduleOf,validSchedule,weekdayOf,scheduledPractices,optionalPractices } from '../utils/dailyRoutine.js'

import { reorderPractice } from '../utils/routineReorder.js'
import { useRoutineReorder } from '../utils/useRoutineReorder.js'

function Check({checked}) {
  return <span className={'routine-check'+(checked?' is-checked':'')} aria-hidden="true">
    {checked && <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="m5 12 4 4L19 6"/></svg>}
  </span>
}
function ScheduleEditor({practice,day,t,lang,disabled,onChange}) {
  const schedule=scheduleOf(practice)
  const weekday=(i,style)=>new Date('2024-01-0'+(i+1)+'T12:00:00Z').toLocaleDateString(lang,{weekday:style,timeZone:'UTC'})
  return <div className="routine-schedule-editor">
    <label className="routine-schedule-label">
      {t('routine.frequency')}
      <select value={schedule.frequency} disabled={disabled} onChange={e=>{
        const frequency=e.target.value
        onChange({frequency,days:frequency==='weekly'?[weekdayOf(day)]:[]})
      }}>
        {['daily','weekly','flexible'].map(f=><option key={f} value={f}>{t('routine.frequency.'+f)}</option>)}
      </select>
    </label>
    {schedule.frequency==='weekly' && <>
      <div className="routine-weekdays" role="group" aria-label={t('routine.chooseDays')}>
        {Array.from({length:7},(_,i)=><button key={i} type="button" aria-label={weekday(i,'long')} aria-pressed={schedule.days.includes(i)} disabled={disabled} onClick={()=>onChange({frequency:'weekly',days:schedule.days.includes(i)?schedule.days.filter(d=>d!==i):[...schedule.days,i].sort((a,b)=>a-b)})}>{weekday(i,'short')}</button>)}
      </div>
      {!schedule.days.length && <p className="routine-muted" role="alert">{t('routine.chooseDays')}</p>}
    </>}
  </div>
}
function RoutineCard({account}) {
  const {t,lang}=useLang()
  const [day,setDay]=useState(getLocalDateKey)
  const [snapshot,setSnapshot]=useState(()=>peekRoutine(account,getLocalDateKey())?.data ?? null)
  const [online,setOnline]=useState(()=>navigator.onLine!==false)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState(()=>!snapshot && navigator.onLine!==false ? 'routine.loadError' : null)
  const [draft,setDraft]=useState(null)
  const [scheduleOpen,setScheduleOpen]=useState(null)
  const [positionOpen,setPositionOpen]=useState(null)
  const reorder=useRoutineReorder({disabled:busy||!online||!draft,onReorder:(id,to)=>setDraft(old=>old?reorderPractice(old,id,to):old)})
  const [revision,setRevision]=useState(0)
  const [custom,setCustom]=useState('')
  const [inputError,setInputError]=useState(null)
  const request=useRef(null)
  const editing=useRef(false)
  const current=snapshot?.date===day?snapshot:null
  const supportsSchedules=current?.schedule_version===1

  function cancelRead() {
    if(request.current?.kind==='read') {
      request.current.controller.abort()
      request.current=null
    }
  }
  async function load({quiet=false,discard=false}={}) {
    const date=getLocalDateKey()
    setDay(date)
    if(request.current || (editing.current&&!discard) || !account || navigator.onLine===false) return
    const task={kind:'read',controller:new AbortController()}
    request.current=task
    if(!quiet) {setBusy(true);setError(null)}
    try {
      const data=await routineRequest(account,date,{signal:task.controller.signal})
      if(request.current!==task) return
      setSnapshot(data)
      setError(null)
      if(discard) {setPositionOpen(null);setScheduleOpen(null);setDraft(data.practices);setRevision(data.revision);setCustom('');setInputError(null)}
    } catch {
      if(request.current===task) setError('routine.loadError')
    } finally {
      if(request.current===task) {request.current=null;setBusy(false)}
    }
  }
  useEffect(()=>{
    function refresh() {
      setDay(getLocalDateKey())
      setOnline(navigator.onLine!==false)
      if(!document.hidden) void load({quiet:true})
    }
    // Entry has already loaded the first snapshot (or settled a failure).
    // Revalidate older snapshots silently; never replace the card with Loading.
    const cached=peekRoutine(account,getLocalDateKey())
    if(cached && Date.now()-cached.loadedAt>=30000) void load({quiet:true})
    function onRoutineChanged(event) {
      if (event.detail?.account !== account || event.detail?.day !== getLocalDateKey()) return
      // The Rosary may finish syncing while Daily Walk is already open.
      // Do not interrupt a user's own editor or in-flight manual write.
      if (editing.current || request.current?.kind === 'write') return
      cancelRead()
      const cached = peekRoutine(account,getLocalDateKey())
      if (cached) setSnapshot(cached.data)
      void load({quiet:true})
    }
    window.addEventListener(ROUTINE_CHANGED_EVENT,onRoutineChanged)
    const timer=window.setInterval(refresh,30000)
    const clock=window.setInterval(()=>setDay(getLocalDateKey()),1000)
    for(const event of ['online','offline','focus']) window.addEventListener(event,refresh)
    document.addEventListener('visibilitychange',refresh)
    return ()=>{
      window.clearInterval(timer);window.clearInterval(clock)
      for(const event of ['online','offline','focus']) window.removeEventListener(event,refresh)
      document.removeEventListener('visibilitychange',refresh)
      window.removeEventListener(ROUTINE_CHANGED_EVENT,onRoutineChanged)
      request.current?.controller.abort();request.current=null
    }
  },[account])
  // Fetch immediately when the local day changes, not at the next poll.
  useEffect(()=>{if(snapshot && snapshot.date!==day) void load({quiet:true})},[day,snapshot?.date])

  function beginEdit() {
    if(!current || busy || !online) return
    cancelRead()
    editing.current=true
    setDraft(current.practices.map(p=>({...p})))
    setScheduleOpen(null)
    setPositionOpen(null)
    setRevision(current.revision)
    setCustom('');setInputError(null);setError(null)
  }
  function cancelEdit() {
    editing.current=false
    setDraft(null);setScheduleOpen(null);setPositionOpen(null);setCustom('');setInputError(null);setError(null)
    void load()
  }
  function togglePreset(id) {
    setDraft(old=>old.some(p=>p.id===id)?old.filter(p=>p.id!==id):old.length<MAX_PRACTICES?[...old,{id,label:null}]:old)
  }
  function addCustom() {
    const label=custom.trim()
    if(reorder.dragging || !label || label.length>MAX_LABEL || draft.length>=MAX_PRACTICES) return
    if(draft.some(p=>practiceLabel(p,t).toLocaleLowerCase()===label.toLocaleLowerCase())) {
      setInputError('routine.duplicate');return
    }
    if(!globalThis.crypto?.randomUUID) {setInputError('routine.saveError');return}
    setDraft(old=>[...old,{id:'custom-'+crypto.randomUUID(),label}])
    setCustom('');setInputError(null)
  }
  async function mutate(payload,completion) {
    if(busy || !online || !account || request.current?.kind==='write') return
    if(!completion && payload.practices.some(p=>!validSchedule(scheduleOf(p)))) return
    cancelRead()
    const date=getLocalDateKey()
    if(completion && date!==day) {setDay(date);void load();return}
    const task={kind:'write',controller:new AbortController()}
    request.current=task
    setBusy(true);setError(null)
    try {
      const data=await routineRequest(account,date,{payload,completion,signal:task.controller.signal})
      if(request.current!==task) return
      setSnapshot(data);setDay(getLocalDateKey())
      if(!completion) {editing.current=false;setDraft(null);setScheduleOpen(null);setPositionOpen(null);setCustom('');setInputError(null)}
    } catch(e) {
      if(request.current===task) setError(e.message==='conflict'?'routine.conflict':'routine.saveError')
    } finally {
      if(request.current===task) {request.current=null;setBusy(false)}
    }
  }
  const {total,done,percent}=progress(current)
  const scheduled=scheduledPractices(current)
  const optional=optionalPractices(current)
  const disabled=busy||!online
  const invalidDraft=draft?.some(p=>!validSchedule(scheduleOf(p)))
  const scheduleSummary=p=>{
    const s=scheduleOf(p)
    if(s.frequency!=='weekly') return t('routine.frequency.'+s.frequency)
    return s.days.length?s.days.map(i=>new Date('2024-01-0'+(i+1)+'T12:00:00Z').toLocaleDateString(lang,{weekday:'short',timeZone:'UTC'})).join(', '):t('routine.chooseDays')
  }
  function renderPractice(p) {
    const checked=current.completed.includes(p.id)
    return <button type="button" key={p.id} className="routine-row" role="checkbox" aria-checked={checked} disabled={disabled} onClick={()=>void mutate({practice_id:p.id,completed:!checked},true)}>
      <Check checked={checked}/><span>{practiceLabel(p,t)}</span>
    </button>
  }
  return <>
    <h2 className="profile-section-label">{t('routine.title')}</h2>
    <section className="profile-section routine-card" aria-label={t('routine.title')} aria-busy={busy}>
      {!online && <p className="routine-note" role="status">{t('routine.offline')}</p>}
      {error && <div className="routine-error" role="alert">
        <p>{t(error)}</p>
        {draft ? (error==='routine.conflict' && <button type="button" className="routine-link" disabled={disabled} onClick={()=>void load({discard:true})}>{t('routine.reloadDraft')}</button>) :
          <button type="button" className="routine-link" disabled={disabled} onClick={()=>void load()}>{t('routine.retry')}</button>}
      </div>}
      {draft ? <div className="routine-editor">
        <h3>{t('routine.customize')}</h3>
        <p className="routine-muted">{t('routine.choose')}</p>
        <div className="routine-editor-list">
          {PRESETS.map(id=>{
            const checked=draft.some(p=>p.id===id)
            return <button key={id} type="button" className="routine-row" role="checkbox" aria-checked={checked} disabled={busy||reorder.dragging||(!checked&&draft.length>=MAX_PRACTICES)} onClick={()=>togglePreset(id)}>
              <Check checked={checked}/><span>{t('routine.practice.'+id)}</span>
            </button>
          })}
        </div>
        <h4>{t('routine.custom')}</h4>
        <form className="routine-add" onSubmit={e=>{e.preventDefault();addCustom()}}>
          <input aria-label={t('routine.custom')} placeholder={t('routine.placeholder')} value={custom} maxLength={MAX_LABEL} disabled={busy} onChange={e=>{setCustom(e.target.value);setInputError(null)}}/>
          <button type="submit" className="routine-small" disabled={busy||reorder.dragging||!custom.trim()||draft.length>=MAX_PRACTICES}>{t('routine.add')}</button>
        </form>
        {inputError && <p role="alert" className="routine-muted">{t(inputError)}</p>}
        <h4>{t('routine.order')}</h4>
        <p className="routine-muted">{t('routine.selected',{n:draft.length,max:MAX_PRACTICES})}</p>
        {draft.length>1 && <p className="routine-muted routine-reorder-hint">{t('routine.dragHint')}</p>}
        <div className="routine-order-list" ref={reorder.listRef}>
        {draft.map((p,i)=><div key={p.id} {...reorder.rowProps(p.id,i)}>
          <div className="routine-order-row">
            <div className="routine-order-name">
              <span>{practiceLabel(p,t)}</span>
              {supportsSchedules && <button type="button" className="routine-schedule-toggle" disabled={busy||reorder.dragging} aria-expanded={scheduleOpen===p.id} aria-label={t('routine.editSchedule',{name:practiceLabel(p,t)})} onClick={()=>setScheduleOpen(old=>old===p.id?null:p.id)}>{scheduleSummary(p)} <span aria-hidden="true">⌄</span></button>}
            </div>
            <div className="routine-order-controls">
              <button type="button" disabled={busy||reorder.dragging} aria-label={t('routine.remove',{name:practiceLabel(p,t)})} onClick={()=>setDraft(old=>old.filter(x=>x.id!==p.id))}>×</button>
              {draft.length>1 && <button type="button" className="routine-drag-grip" disabled={disabled} aria-label={t('routine.reorderPractice',{name:practiceLabel(p,t),position:i+1,total:draft.length})} aria-expanded={positionOpen===p.id} {...reorder.gripProps(p.id,()=>setPositionOpen(old=>old===p.id?null:p.id))}>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M5 6h14M5 12h14M5 18h14"/></svg>
              </button>}
            </div>
          </div>
          {positionOpen===p.id && draft.length>1 && <label className="routine-schedule-label routine-position-picker">
            {t('routine.movePosition')}
            <select value={i} disabled={disabled||reorder.dragging} onChange={e=>{const to=Number(e.target.value);setDraft(old=>reorderPractice(old,p.id,to));setPositionOpen(null)}}>
              {draft.map((_,index)=><option key={index} value={index}>{index+1}</option>)}
            </select>
          </label>}
          {supportsSchedules && scheduleOpen===p.id && <ScheduleEditor practice={p} day={day} t={t} lang={lang} disabled={busy||reorder.dragging} onChange={schedule=>setDraft(old=>old.map(x=>x.id===p.id?{...x,schedule}:x))}/>}
        </div>)}
        </div>
        <div className="routine-editor-actions">
          <button type="button" className="routine-small" disabled={busy} onClick={cancelEdit}>{t('routine.cancel')}</button>
          <button type="button" className="routine-primary" disabled={disabled||reorder.dragging||error==='routine.conflict'||!!custom.trim()||invalidDraft} onClick={()=>void mutate({revision,practices:draft},false)}>{t(busy?'routine.saving':'routine.save')}</button>
        </div>
      </div> : !current ? (!error && <p className="routine-note">{t(busy?'common.loading':'routine.unavailable')}</p>) : current.practices.length===0 ?
        <div className="routine-empty">
          <h3>{t('routine.emptyTitle')}</h3><p className="routine-muted">{t('routine.emptyDescription')}</p>
          <button type="button" className="routine-primary" disabled={disabled} onClick={beginEdit}>{t('routine.create')}</button>
        </div> : <>
          <div className="routine-summary">
            <h3>{t('routine.today')}</h3>
            <button type="button" className="routine-link" disabled={disabled} onClick={beginEdit}>{t('routine.edit')}</button>
            <p className="routine-muted">{total?t('routine.progress',{done,total}):t('routine.noneScheduled')}</p>
            {total>0 && <div className="routine-progress" role="progressbar" aria-label={t('routine.title')} aria-valuenow={done} aria-valuemax={total} aria-valuemin={0}><span style={{width:percent+'%'}}/></div>}
          </div>
          {scheduled.length>0 && <div className="routine-list">{scheduled.map(renderPractice)}</div>}
          {total>0 && done===total && <p className="routine-complete" role="status">{t('routine.complete')}</p>}
          {optional.length>0 && <div className="routine-optional">
            <h4 className="profile-section-label">{t('routine.optional')}</h4>
            <p className="routine-muted">{t('routine.optionalNote')}</p>
            {optional.map(renderPractice)}
          </div>}
        </>}
    </section>
  </>
}
export default function DailyRoutine() {
  const {token}=useAuth()
  const account=prayerAccount(token)
  return <RoutineCard key={account||'none'} account={account}/>
}

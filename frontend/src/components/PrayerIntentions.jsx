import { useEffect,useRef,useState } from 'react'
import { useLang } from '../i18n/LanguageContext'
import { useAuth } from '../context/AuthContext'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { intentionsRequest } from '../utils/prayerIntentionsApi'

function IntentionsList({account}) {
  const {t,lang}=useLang()
  const [items,setItems]=useState(null)
  const [tab,setTab]=useState('active')
  const [draft,setDraft]=useState(null)
  const [confirm,setConfirm]=useState(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState(null)
  const [online,setOnline]=useState(()=>navigator.onLine!==false)
  const task=useRef(null)
  const editorOpen=useRef(false)

  async function load(quiet=false) {
    if(task.current || !account || navigator.onLine===false) return
    const controller=new AbortController()
    task.current=controller
    if(!quiet) setBusy(true)
    setError(null)
    try {
      const rows=await intentionsRequest(account,{signal:controller.signal})
      if(task.current===controller) setItems(rows)
    } catch {
      if(task.current===controller) setError('intentions.loadError')
    } finally {
      if(task.current===controller) {task.current=null;setBusy(false)}
    }
  }
  useEffect(()=>{
    void load()
    function refresh(){
      setOnline(navigator.onLine!==false)
      if(!document.hidden && !editorOpen.current) void load(true)
    }
    for(const event of ['online','offline','focus']) window.addEventListener(event,refresh)
    document.addEventListener('visibilitychange',refresh)
    return ()=>{
      for(const event of ['online','offline','focus']) window.removeEventListener(event,refresh)
      document.removeEventListener('visibilitychange',refresh)
      task.current?.abort();task.current=null
    }
  },[account])

  function begin(row=null) {
    if(task.current || !online) return
    if(!row && !globalThis.crypto?.randomUUID) {setError('intentions.saveError');return}
    editorOpen.current=true
    setConfirm(null);setError(null)
    setDraft(row?{...row,isNew:false}:{id:crypto.randomUUID(),text:'',answered:false,revision:0,isNew:true})
  }
  function closeDraft() {
    editorOpen.current=false
    setDraft(null);setError(null)
  }
  async function mutate(options,after) {
    if(task.current || !online || !account) return
    const controller=new AbortController()
    task.current=controller
    setBusy(true);setError(null)
    try {
      const result=await intentionsRequest(account,{...options,signal:controller.signal})
      if(task.current===controller) after(result)
    } catch(e) {
      if(task.current===controller) setError(e.message==='conflict'?'intentions.conflict':'intentions.saveError')
    } finally {
      if(task.current===controller) {task.current=null;setBusy(false)}
    }
  }
  function save(e) {
    e.preventDefault()
    const text=draft?.text.trim()
    if(!text || text.length>1000) return
    const options=draft.isNew?{method:'POST',body:{id:draft.id,text}}:
      {method:'PUT',id:draft.id,body:{text,answered:draft.answered,revision:draft.revision}}
    void mutate(options,row=>{
      setItems(old=>[row,...(old||[]).filter(x=>x.id!==row.id)])
      setTab(row.answered?'answered':'active')
      closeDraft()
    })
  }
  function changeStatus(row) {
    void mutate({method:'PUT',id:row.id,body:{text:row.text,answered:!row.answered,revision:row.revision}},updated=>{
      setItems(old=>old.map(x=>x.id===updated.id?updated:x))
    })
  }
  function remove(row) {
    void mutate({method:'DELETE',id:row.id,revision:row.revision},()=>{
      setItems(old=>old.filter(x=>x.id!==row.id));setConfirm(null)
    })
  }
  function reload() {
    closeDraft();setConfirm(null);void load()
  }
  const disabled=busy||!online
  const active=(items||[]).filter(x=>!x.answered)
  const answered=(items||[]).filter(x=>x.answered)
  const shown=tab==='active'?active:answered
  return <div className="intentions-page" aria-busy={busy}>
    <p className="intentions-intro">{t('intentions.intro')}</p>
    {!online && <p className="routine-note" role="status">{t('intentions.offline')}</p>}
    {error && <div className="profile-section routine-error" role="alert">
      <p>{t(error)}</p>
      {(error==='intentions.conflict'||!draft) && <button type="button" className="routine-link" disabled={disabled} onClick={reload}>{t('intentions.reload')}</button>}
    </div>}
    {draft ? <form className="profile-section intentions-editor" onSubmit={save}>
      <label htmlFor="intention-text">{t(draft.isNew?'intentions.new':'intentions.edit')}</label>
      <textarea id="intention-text" value={draft.text} maxLength={1000} rows={4} placeholder={t('intentions.placeholder')} disabled={busy} onChange={e=>setDraft(old=>({...old,text:e.target.value}))}/>
      <div className="intentions-actions">
        <button type="button" className="routine-small" disabled={busy} onClick={closeDraft}>{t('routine.cancel')}</button>
        <button type="submit" className="routine-primary" disabled={disabled||!draft.text.trim()||error==='intentions.conflict'}>{t(busy?'routine.saving':'intentions.save')}</button>
      </div>
    </form> : <button type="button" className="routine-primary intentions-add" disabled={disabled||!items} onClick={()=>begin()}>
      <span aria-hidden="true">+</span> {t('intentions.new')}
    </button>}
    {items ? <>
      <div className="intentions-tabs" role="group" aria-label={t('intentions.title')}>
        {['active','answered'].map(key=><button type="button" key={key} aria-pressed={tab===key} onClick={()=>{setTab(key);setConfirm(null)}}>
          {t('intentions.'+key)} <span>{key==='active'?active.length:answered.length}</span>
        </button>)}
      </div>
      {shown.length===0 ? <div className="profile-section intentions-empty">{t(tab==='active'?'intentions.emptyActive':'intentions.emptyAnswered')}</div> :
        <div className="profile-section intentions-list">
          {shown.map(row=><article key={row.id} className="intentions-item">
            <time dateTime={row.created_at}>{new Date(row.created_at).toLocaleDateString(lang,{year:'numeric',month:'short',day:'numeric'})}</time>
            <p className="intentions-text">{row.text}</p>
            {confirm===row.id ? <>
              <p className="routine-muted">{t('intentions.confirmDelete')}</p>
              <div className="intentions-actions">
                <button type="button" className="routine-small" disabled={busy} onClick={()=>setConfirm(null)}>{t('routine.cancel')}</button>
                <button type="button" className="routine-small intentions-delete" disabled={disabled} onClick={()=>remove(row)}>{t('intentions.delete')}</button>
              </div>
            </> : <div className="intentions-item-actions">
              <button type="button" className="routine-link" disabled={disabled||!!draft} onClick={()=>changeStatus(row)}>{t(row.answered?'intentions.reopen':'intentions.markAnswered')}</button>
              <button type="button" className="routine-link" disabled={disabled||!!draft} onClick={()=>begin(row)}>{t('routine.edit')}</button>
              <button type="button" className="routine-link intentions-delete" disabled={disabled||!!draft} onClick={()=>setConfirm(row.id)}>{t('intentions.delete')}</button>
            </div>}
          </article>)}
        </div>}
    </> : !error && <p className="routine-note" role="status">{t(online?'common.loading':'intentions.offline')}</p>}
  </div>
}
export default function PrayerIntentions() {
  const {token}=useAuth()
  const account=prayerAccount(token)
  return <IntentionsList key={account||'none'} account={account}/>
}

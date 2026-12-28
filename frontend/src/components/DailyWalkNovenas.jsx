import {useId,useState} from 'react'
import {useLocation,useNavigate} from 'react-router-dom'
import {useLang} from '../i18n/LanguageContext'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import {APPROVED_NOVENAS} from '../data/novenaCatalog.js'
import {findEdition,latestEditions} from '../utils/novenaView.js'
import {novenaLabel} from '../i18n/novenaLabels.js'
import '../styles/novenas.css'

function Chevron(){
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>
}
export default function DailyWalkNovenas({account}){
  const {lang}=useLang(),location=useLocation(),navigate=useNavigate()
  const {snapshot,error,online,busy,onRefresh}=useNovenaSync(account)
  const [expanded,setExpanded]=useState(()=>location.state?.novenaExpanded===true)
  const panelId=useId()
  const t=(k,v)=>novenaLabel(lang,k,v)
  const active=snapshot?.active??[],recent=snapshot?.recent??[]
  const editions=latestEditions(APPROVED_NOVENAS)
  function open(e,r,event){
    const scrollTop=event.currentTarget.closest('.page-content')?.scrollTop??0
    const query=r?{from:'walk',run:r.id}:{from:'walk',edition:e.id,revision:e.revision}
    navigate('/novenas?'+new URLSearchParams(query).toString(),{state:{walkScrollTop:scrollTop}})
  }
  return <section className="walk-novena-section" aria-label={t('title')}>
    <div className="prayers-panel">
      <div className={'prayers-group'+(expanded?' is-open':'')}>
        <button type="button" className="prayers-row walk-novena-toggle" aria-expanded={expanded} aria-controls={panelId} onClick={()=>setExpanded(v=>!v)}>
          <span className="prayers-row-text"><span className="prayers-row-name">{t('title')}</span>{snapshot&&active.length>0&&<span className="prayers-row-sub">{t('activeCount',{count:active.length})}</span>}</span>
          <span className="prayers-row-chevron prayers-row-toggle"><Chevron/></span>
        </button>
        <div id={panelId} hidden={!expanded}>
          {expanded&&<div className="walk-novena-list">
            {(!snapshot||error||!online)&&<p className="walk-novena-status" role="status">{t(!online?'offline':error?'error':'loading')}</p>}
            {!snapshot&&error&&online&&<button type="button" className="routine-small" disabled={busy} onClick={onRefresh}>{t('retry')}</button>}
            {snapshot&&editions.map(e=>{
              const r=active.find(x=>x.catalogId===e.id)??recent.find(x=>x.catalogId===e.id)
              const exact=r?findEdition(APPROVED_NOVENAS,r.catalogId,r.catalogRevision):e
              const count=r?.completedDates.length??0
              return <div key={e.id} className="walk-novena-item" data-catalog-id={e.id}>
                <button type="button" className="walk-novena-row walk-novena-preview" onClick={event=>open(e,r,event)}>
                  <span className="walk-novena-content">
                    <span className="walk-novena-name">{exact?.languages[lang]?.title??e.languages[lang].title}</span>
                    {snapshot&&<>
                      <span className="walk-novena-sub">{!r?t('notStarted'):r.status==='abandoned'?t('abandoned')+' · '+t('recorded',{count}):r.status==='completed'?t('completed'):t('recorded',{count})}</span>
                      <span className="walk-novena-track" aria-hidden="true">{Array.from({length:9},(_,i)=><span key={i} className={i<count?'is-recorded':''}/>)}</span>
                    </>}
                  </span>
                  <span className="prayers-row-chevron"><Chevron/></span>
                </button>
              </div>
            })}
          </div>}
        </div>
      </div>
    </div>
  </section>
}

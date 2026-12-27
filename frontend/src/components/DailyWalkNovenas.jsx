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
  const {lang}=useLang(),navigate=useNavigate(),location=useLocation()
  const {snapshot,error,online}=useNovenaSync(account)
  const [expanded,setExpanded]=useState(()=>location.state?.novenaExpanded===true)
  const panelId=useId()
  const t=(k,v)=>novenaLabel(lang,k,v)
  const active=snapshot?.active??[]
  const preview=[
    ...active.map(r=>({key:r.id,title:findEdition(APPROVED_NOVENAS,r.catalogId,r.catalogRevision)?.languages[lang]?.title??t('unavailable'),sub:t('recorded',{count:r.completedDates.length}),query:{run:r.id}})),
    ...latestEditions(APPROVED_NOVENAS).filter(e=>!active.some(r=>r.catalogId===e.id)).map(e=>({key:e.id,title:e.languages[lang].title,sub:t('nine'),query:{edition:e.id,revision:e.revision}}))
  ].slice(0,3)
  const go=(query={})=>navigate('/novenas?'+new URLSearchParams({from:'walk',...query}).toString())
  return <section className="prayers-section walk-novena-section" aria-label={t('title')}>
    <div className="prayers-panel">
      <div className={'prayers-group'+(expanded?' is-open':'')}>
        <button type="button" className="prayers-row walk-novena-toggle" aria-expanded={expanded} aria-controls={panelId} onClick={()=>setExpanded(v=>!v)}>
          <span className="prayers-row-text"><span className="prayers-row-name">{t('title')}</span><span className="prayers-row-sub">{active.length?t('activeCount',{count:active.length}):t('nine')}</span></span>
          <span className="prayers-row-chevron prayers-row-toggle" aria-hidden="true"><Chevron/></span>
        </button>
        <div id={panelId} hidden={!expanded}>
          {expanded&&<div className="prayers-sublist">
            {(!snapshot||error||!online)&&<p className="walk-novena-status" role="status">{t(!online?'offline':error?'loadProgressError':'loading')}</p>}
            {preview.map(row=><button key={row.key} type="button" className="prayers-subrow walk-novena-preview" onClick={()=>go(row.query)}>
              <span className="prayers-subrow-name"><span className="walk-novena-name">{row.title}</span><span className="prayers-row-sub">{row.sub}</span></span>
              <span className="prayers-subrow-chevron"><Chevron/></span>
            </button>)}
            <button type="button" className="prayers-subrow walk-novena-browse" onClick={()=>go()}><span className="prayers-subrow-name">{t('browseAll')}</span><span className="prayers-subrow-chevron"><Chevron/></span></button>
          </div>}
        </div>
      </div>
    </div>
  </section>
}

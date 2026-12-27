import {useNavigate} from 'react-router-dom'
import {useLang} from '../i18n/LanguageContext'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import {APPROVED_NOVENAS} from '../data/novenaCatalog.js'
import {findEdition} from '../utils/novenaView.js'
import {novenaLabel} from '../i18n/novenaLabels.js'
import '../styles/novenas.css'

function Chevron(){
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>
}
export default function DailyWalkNovenas({account}){
  const {lang}=useLang(),navigate=useNavigate()
  const {snapshot,error,online}=useNovenaSync(account)
  const t=(k,v)=>novenaLabel(lang,k,v)
  const active=snapshot?.active??[]
  const go=(id)=>navigate('/novenas?'+new URLSearchParams(id?{from:'walk',run:id}:{from:'walk'}).toString())
  return <section className="walk-novena-section" aria-label={t('title')}>
    <h2 className="prayers-section-head"><span className="prayers-section-label">{t('title')}</span><span className="prayers-section-rule" aria-hidden="true"/></h2>
    <div className="walk-novena-list">
      {(!snapshot||error||!online)&&<p className="walk-novena-status" role="status">{t(!online?'offline':error?'loadProgressError':'loading')}</p>}
      {active.map(r=>{
        const title=findEdition(APPROVED_NOVENAS,r.catalogId,r.catalogRevision)?.languages[lang]?.title??t('unavailable')
        const count=r.completedDates.length
        return <button key={r.id} type="button" className="walk-novena-row walk-novena-preview" onClick={()=>go(r.id)}>
          <span className="walk-novena-content">
            <span className="walk-novena-name">{title}</span>
            <span className="walk-novena-sub">{t('recorded',{count})}</span>
            <span className="walk-novena-track" aria-hidden="true">{Array.from({length:9},(_,i)=><span key={i} className={i<count?'is-recorded':''}/>)}</span>
          </span>
          <span className="prayers-row-chevron" aria-hidden="true"><Chevron/></span>
        </button>
      })}
      <button type="button" className={'walk-novena-row walk-novena-browse'+(active.length?' has-active':'')} onClick={()=>go()}>
        <span className="walk-novena-content">
          <span className="walk-novena-name">{t(active.length?'browseAll':'browse')}</span>
          {!active.length&&<span className="walk-novena-sub">{t('beginDevotion')}</span>}
        </span>
        <span className="prayers-row-chevron" aria-hidden="true"><Chevron/></span>
      </button>
    </div>
  </section>
}

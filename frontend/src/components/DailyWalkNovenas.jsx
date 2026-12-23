import {useNavigate} from 'react-router-dom'
import {useLang} from '../i18n/LanguageContext'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import {APPROVED_NOVENAS} from '../data/novenaCatalog.js'
import {findEdition} from '../utils/novenaView.js'
import {novenaLabel} from '../i18n/novenaLabels.js'
export default function DailyWalkNovenas({account}){
  const {lang}=useLang(),navigate=useNavigate(),{snapshot,error}=useNovenaSync(account)
  const t=(k,v)=>novenaLabel(lang,k,v),go=id=>navigate('/novenas?from=walk'+(id?'&run='+encodeURIComponent(id):''))
  return <section className="prayers-section">
    <h2 className="prayers-section-head"><span className="prayers-section-label">{t('title')}</span><span className="prayers-section-rule" aria-hidden="true"/></h2>
    <div className="prayers-panel">
      <button type="button" className="prayers-row novena-row" onClick={()=>go()}><span className="prayers-row-text"><span className="prayers-row-name">{t('library')}</span><span className="prayers-row-sub">{error?t('retry'):t('nine')}</span></span><span className="prayers-row-chevron" aria-hidden="true">›</span></button>
      {(snapshot?.active??[]).map(r=>{
        const e=findEdition(APPROVED_NOVENAS,r.catalogId,r.catalogRevision)
        return <button key={r.id} type="button" className="prayers-row novena-row" onClick={()=>go(r.id)}><span className="prayers-row-text"><span className="prayers-row-name">{e?.languages[lang]?.title??t('unavailable')}</span><span className="prayers-row-sub">{t('recorded',{count:r.completedDates.length})}</span></span><span className="prayers-row-chevron">{t('continue')}</span></button>
      })}
    </div>
  </section>
}

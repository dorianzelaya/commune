import {useId,useState} from 'react'
import {useLang} from '../i18n/LanguageContext'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import {novenaLabel} from '../i18n/novenaLabels.js'
import NovenaLibrary from './NovenaLibrary'
import '../styles/novenas.css'

export default function DailyWalkNovenas({account}){
  const {lang}=useLang(),sync=useNovenaSync(account)
  const [expanded,setExpanded]=useState(false)
  const panelId=useId()
  const t=(k,v)=>novenaLabel(lang,k,v)
  const count=sync.snapshot?.active.length??0
  return <section className="walk-novena-section" aria-label={t('title')}>
    <div className="prayers-panel">
      <div className={'prayers-group'+(expanded?' is-open':'')}>
        <button type="button" className="prayers-row walk-novena-toggle" aria-expanded={expanded} aria-controls={panelId} onClick={()=>setExpanded(v=>!v)}>
          <span className="prayers-row-text"><span className="prayers-row-name">{t('title')}</span>{sync.snapshot&&count>0&&<span className="prayers-row-sub">{t('activeCount',{count})}</span>}</span>
          <span className="prayers-row-chevron prayers-row-toggle" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m9 6 6 6-6 6"/></svg></span>
        </button>
        <div id={panelId} hidden={!expanded}><NovenaLibrary {...sync} lang={lang} inline/></div>
      </div>
    </div>
  </section>
}

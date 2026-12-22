import { Link } from 'react-router-dom'
import { ChevronRight,BookOpen } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../i18n/LanguageContext'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { saintPath,splitSaints,hasSaintMembership } from '../utils/mySaints.js'
import { useMySaints } from '../utils/useMySaints.js'
import { approvedCelebrationArtwork } from '../utils/saintsArtwork.js'
import { formatCivilDate,validCivilDate } from '../saintsFeasts'
import { Artwork } from '../pages/saintsFeasts/Detail'

function SavedList({account,lang}) {
  const {t}=useLang()
  const {value,busy,saving,error,online,run}=useMySaints(account,{lang})
  const {patrons,favorites}=splitSaints(value||[],lang)
  function change(row,membership,selected) {
    if(saving||!online) return
    void run({type:row.type,id:row.id,membership,selected})
  }
  function section(items,key,membership) {
    const other=membership==='patron'?'favorite':'patron'
    return <section className="my-saints-group">
      <h2 className="profile-section-label">{t(key)}</h2>
      {items.length===0?<p className="routine-muted">{t('mySaints.emptyGroup')}</p>:<div className="profile-section">
        {items.map(row=>{
          const artwork=row.available&&row.type==='celebration'?approvedCelebrationArtwork(row,lang):null
          const path=saintPath(row.type,row.id)
          return <article className="my-saint-row" key={row.type+':'+row.id}>
            {row.available?<Link className="my-saint-link" to={path} state={{saintsBack:true}}>
              <span><strong>{row.name}</strong>{validCivilDate(row.feast_date)&&<small>{formatCivilDate(row.feast_date,lang,{month:'long',day:'numeric'})}</small>}</span>
              <ChevronRight size={18} aria-hidden="true"/>
            </Link>:<p className="routine-muted">{t('mySaints.unavailableRecord')} ({row.id})</p>}
            {artwork?.state==='approved_asset' && <div className="my-saint-art">
              <Artwork artwork={artwork}/>
              {artwork.contextual && <p className="routine-muted">{artwork.caption}</p>}
            </div>}
            <div className="my-saint-controls">
              {row.available && !hasSaintMembership(row.preference,other) && <button type="button" className="routine-link" aria-disabled={saving||!online} disabled={!online} onClick={()=>change(row,other,true)}>{t(other==='patron'?'mySaints.makePatron':'mySaints.addFavorite')}</button>}
              <button type="button" className="routine-link" aria-disabled={saving||!online} disabled={!online} onClick={()=>change(row,membership,false)}>{t(membership==='patron'?'mySaints.removePatron':'mySaints.removeFavorite')}</button>
            </div>
          </article>
        })}
      </div>}
    </section>
  }
  return <div className="my-saints-page">
    <p className="intentions-intro">{t('mySaints.intro')}</p>
    <Link className="sf-editorial-link my-saints-browse" to="/saints-feasts/directory" state={{saintsBack:true}}>
      <div className="my-saints-browse-icon"><BookOpen size={24} aria-hidden="true"/></div>
      <span><strong>{t('mySaints.browse')}</strong><small>{t('mySaints.browseDescription')}</small></span>
      <ChevronRight size={19} className="sf-editorial-chevron" aria-hidden="true"/>
    </Link>
    {!online && <p className="routine-note" role="status">{t('mySaints.offline')}</p>}
    {error && <div className="routine-error" role="alert"><p>{t(error)}</p><button type="button" className="routine-link" disabled={busy||!online} onClick={()=>void run()}>{t('routine.retry')}</button></div>}
    {value===null?(!error&&online&&<p className="routine-note" role="status">{t('common.loading')}</p>):<>
      {section(patrons,'mySaints.patrons','patron')}
      {section(favorites,'mySaints.favorites','favorite')}
    </>}
  </div>
}
export default function MySaints() {
  const {token}=useAuth()
  const {lang}=useLang()
  const account=prayerAccount(token)
  return <SavedList key={(account||'none')+':'+lang} account={account} lang={lang}/>
}

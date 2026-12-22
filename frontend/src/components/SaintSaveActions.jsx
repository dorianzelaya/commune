import { useState } from 'react'
import { Heart,Shield } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../i18n/LanguageContext'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { canSaveSaint,hasSaintMembership } from '../utils/mySaints.js'
import { useMySaints } from '../utils/useMySaints.js'

function Actions({account,type,id}) {
  const {t}=useLang()
  const {value,busy,saving,error,online,run}=useMySaints(account,{type,id})
  const [pending,setPending]=useState(null)
  const unavailable=!online||value===null
  async function change(membership) {
    if(unavailable||saving||pending) return
    setPending(membership)
    try { await run({membership,selected:!hasSaintMembership(value,membership)}) }
    finally { setPending(null) }
  }
  function action(membership,Icon,addKey,removeKey) {
    const selected=hasSaintMembership(value,membership)
    return <button type="button" className="routine-small sf-saint-action"
      aria-pressed={selected} aria-disabled={unavailable||saving||!!pending}
      aria-busy={pending===membership} disabled={unavailable}
      onClick={()=>void change(membership)}>
      <Icon size={17} fill={selected?'currentColor':'none'} aria-hidden="true"/>
      {t(selected?removeKey:addKey)}
    </button>
  }
  return <section className="sf-my-saints-actions" aria-label={t('mySaints.title')}>
    {action('favorite',Heart,'mySaints.addFavorite','mySaints.removeFavorite')}
    {action('patron',Shield,'mySaints.makePatron','mySaints.removePatron')}
    {!online && <p className="routine-muted" role="status">{t('mySaints.offline')}</p>}
    {error && <div className="routine-error" role="alert"><p>{t(error)}</p><button type="button" className="routine-link" disabled={busy||!online} onClick={()=>void run()}>{t('routine.retry')}</button></div>}
  </section>
}
export default function SaintSaveActions({data,type}) {
  const {token}=useAuth()
  const account=prayerAccount(token)
  if(!account || !canSaveSaint(data,type)) return null
  return <Actions key={account+':'+type+':'+data.id} account={account} type={type} id={data.id}/>
}

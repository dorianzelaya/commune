import { Heart,Shield } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useLang } from '../i18n/LanguageContext'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { canSaveSaint } from '../utils/mySaints.js'
import { useMySaints } from '../utils/useMySaints.js'

function Actions({account,type,id}) {
  const {t}=useLang()
  const {value,busy,error,online,run}=useMySaints(account,{type,id})
  const disabled=busy||!online||value===null
  return <section className="sf-my-saints-actions" aria-busy={busy} aria-label={t('mySaints.title')}>
    <button type="button" className="routine-small" aria-pressed={value==='favorite'||value==='patron'} disabled={disabled}
      onClick={()=>void run({preference:value==='none'?'favorite':'none'})}>
      <Heart size={17} fill={value==='favorite'||value==='patron'?'currentColor':'none'} aria-hidden="true"/>
      {t(value==='favorite'||value==='patron'?'mySaints.saved':'mySaints.add')}
    </button>
    <button type="button" className="routine-small" aria-pressed={value==='patron'} disabled={disabled}
      onClick={()=>void run({preference:value==='patron'?'favorite':'patron'})}>
      <Shield size={17} fill={value==='patron'?'currentColor':'none'} aria-hidden="true"/>
      {t(value==='patron'?'mySaints.isPatron':'mySaints.makePatron')}
    </button>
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

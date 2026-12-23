import {useLocation,useNavigate} from 'react-router-dom'
import {useAuth} from '../context/AuthContext'
import {useLang} from '../i18n/LanguageContext'
import {prayerAccount} from '../utils/prayerHistoryCore.js'
import {validRunId} from '../utils/novenaSyncCore.js'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import NovenaLibrary from './NovenaLibrary'
function AccountLibrary({account,initialRunId,returnTo}){
  const {lang}=useLang(),navigate=useNavigate()
  const sync=useNovenaSync(account)
  return <NovenaLibrary {...sync} lang={lang} initialRunId={initialRunId} onBack={()=>navigate(returnTo)}/>
}
export default function NovenaEntry(){
  const {token}=useAuth(),location=useLocation(),account=prayerAccount(token)
  const query=new URLSearchParams(location.search),id=query.get('run')
  return <AccountLibrary key={(account||'none')+':'+(id||'')} account={account} initialRunId={validRunId(id)?id:null} returnTo={query.get('from')==='walk'?'/daily-walk':'/prayers'}/>
}

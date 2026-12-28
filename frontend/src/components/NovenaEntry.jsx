import {useLocation,useNavigate} from 'react-router-dom'
import {useAuth} from '../context/AuthContext'
import {useLang} from '../i18n/LanguageContext'
import {prayerAccount} from '../utils/prayerHistoryCore.js'
import {validRunId} from '../utils/novenaSyncCore.js'
import {useNovenaSync} from '../utils/useNovenaSync.js'
import NovenaLibrary from './NovenaLibrary'
import PageTransition from './PageTransition'
import {findEdition} from '../utils/novenaView.js'
import {APPROVED_NOVENAS} from '../data/novenaCatalog.js'
function AccountLibrary({account,initialRunId,initialEdition,returnTo,walkScrollTop}){
  const {lang}=useLang(),navigate=useNavigate()
  const sync=useNovenaSync(account)
  // Mount the real page and measure its header only after a complete snapshot.
  if(account&&sync.online&&!sync.snapshot&&!sync.error)return <div className="app-launch" role="status">Commune</div>
  return <PageTransition><NovenaLibrary {...sync} lang={lang} initialRunId={initialRunId} initialEdition={initialEdition} directBack={returnTo==='/daily-walk'&&!!(initialRunId||initialEdition)} onBack={()=>navigate(returnTo,returnTo==='/daily-walk'?{state:{novenaExpanded:true,walkScrollTop}}:undefined)}/></PageTransition>
}
export default function NovenaEntry(){
  const {token}=useAuth(),location=useLocation(),account=prayerAccount(token)
  const query=new URLSearchParams(location.search),id=query.get('run')
  const initialRunId=validRunId(id)?id:null
  const edition=findEdition(APPROVED_NOVENAS,query.get('edition'),query.get('revision'))
  const initialEdition=!initialRunId&&edition?{id:edition.id,revision:edition.revision}:null
  return <AccountLibrary key={JSON.stringify([account,initialRunId,initialEdition])} account={account} initialRunId={initialRunId} initialEdition={initialEdition} walkScrollTop={location.state?.walkScrollTop} returnTo={query.get('from')==='walk'?'/daily-walk':'/prayers'}/>
}

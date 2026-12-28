import { useEffect,useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { getLocalDateKey } from '../utils/dateKey.js'
import { prayerAccount } from '../utils/prayerHistoryCore.js'
import { readPrayerHistory,syncPrayerHistory } from '../utils/prayerHistoryStore'
import { peekRoutine,prefetchRoutine } from '../utils/dailyRoutineApi'
import {peekNovena,prefetchNovena} from '../utils/novenaApi'
import {NOVENAS_ENABLED} from '../data/novenaRelease.js'
import PageTransition from './PageTransition'
import DailyWalk from '../pages/DailyWalk'

// Keep the page out of the layout until its initial data is ready. On
// subsequent visits the in-memory routine snapshot makes entry immediate.
function ReadyWalk({account}) {
  const [ready,setReady]=useState(()=>navigator.onLine===false || !account ||
    (!!peekRoutine(account,getLocalDateKey()) && readPrayerHistory().hasCache && (!NOVENAS_ENABLED||!!peekNovena(account))))
  useEffect(()=>{
    if(ready) return
    let cancelled=false
    const day=getLocalDateKey()
    const routine=peekRoutine(account,day) ? Promise.resolve() : prefetchRoutine(account,day)
    const prayer=readPrayerHistory().hasCache ? Promise.resolve() : syncPrayerHistory()
    // A failed/offline request still releases the page; its normal retry UI
    // remains available. No artificial delay or per-card entrance animation.
    const novena=NOVENAS_ENABLED&&!peekNovena(account)?prefetchNovena(account):Promise.resolve()
    Promise.allSettled([routine,prayer,novena]).then(()=>{if(!cancelled)setReady(true)})
    return ()=>{cancelled=true}
  },[account,ready])
  if(!ready) return <div className="app-launch" role="status">Commune</div>
  return <PageTransition><DailyWalk /></PageTransition>
}
export default function DailyWalkEntry() {
  const {token}=useAuth()
  const account=prayerAccount(token)
  return <ReadyWalk key={account||'none'} account={account}/>
}

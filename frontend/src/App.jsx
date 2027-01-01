import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AnimatePresence } from 'framer-motion'
import { AuthProvider, useAuth } from './context/AuthContext'
import { LanguageProvider, useLang } from './i18n/LanguageContext'
import { useEffect } from 'react'
import { getLocalDateKey } from './utils/dateKey'
import { startPrayerHistorySync } from './utils/prayerHistoryStore'
import ProtectedRoute from './components/ProtectedRoute'
import NavBar from './components/NavBar'
import LiturgicalTheme from './components/LiturgicalTheme'
import PageTransition from './components/PageTransition'
import Home from './pages/Home'
import Readings from './pages/Readings'
import Rosary from './pages/Rosary'
import Struggle from './pages/Struggle'
import Register from './pages/Register'
import Login from './pages/Login'
import ForgotPassword from './pages/ForgotPassword'
import ResetPassword from './pages/ResetPassword'
import SaintsFeasts from './pages/SaintsFeasts'
import { SAINTS_PATH, prefetchSaintsToday, prefetchSaintsMonth } from './saintsFeasts'
import ExaminationOfConscience from './pages/ExaminationOfConscience'
import Prayers from './pages/Prayers'
import NovenaEntry from './components/NovenaEntry'
import {NOVENAS_ENABLED} from './data/novenaRelease.js'
import Bible from './pages/Bible'
import Learn from './pages/Learn'
import Profile from './pages/Profile'
import DailyWalkEntry from './components/DailyWalkEntry'
import { prefetchRoutine } from './utils/dailyRoutineApi'
import { prefetchNovena } from './utils/novenaApi'
import { prayerAccount } from './utils/prayerHistoryCore.js'
import { isSavedBibleHash } from './utils/savedVerses'

const AUTH_ROUTES = ['/login', '/register', '/forgot-password', '/reset-password']
const isSaintsRoute = path => path === SAINTS_PATH || path.startsWith(SAINTS_PATH + '/')

function AnimatedRoutes() {
  const location = useLocation()
  const bibleKey = isSavedBibleHash(location.hash) ? location.hash : location.state?.bibleKey ?? 'bible'
  const withinSaints = isSaintsRoute(location.pathname)
  const home = <ProtectedRoute waitForSync={false}><PageTransition><Home /></PageTransition></ProtectedRoute>

  return (
    <AnimatePresence mode="wait">
      <Routes location={location} key={withinSaints ? SAINTS_PATH : location.pathname}>
        <Route path="/" element={home} />
        <Route path="/register" element={
          <PageTransition><Register /></PageTransition>
        } />
        <Route path="/login" element={
          <PageTransition><Login /></PageTransition>
        } />
        <Route path="/forgot-password" element={
          <PageTransition><ForgotPassword /></PageTransition>
        } />
        <Route path="/reset-password" element={
          <PageTransition><ResetPassword /></PageTransition>
        } />
        <Route path="/home" element={home} />
        <Route path="/readings" element={
          <ProtectedRoute><PageTransition><Readings /></PageTransition></ProtectedRoute>
        } />
        <Route path="/rosary" element={
          <ProtectedRoute><PageTransition><Rosary /></PageTransition></ProtectedRoute>
        } />
        <Route path="/struggle" element={
          <ProtectedRoute><PageTransition><Struggle /></PageTransition></ProtectedRoute>
        } />
        <Route path="/saint" element={<Navigate to={SAINTS_PATH} replace />} />
        <Route path={`${SAINTS_PATH}/*`} element={
          <ProtectedRoute waitForSync={false}><PageTransition><SaintsFeasts /></PageTransition></ProtectedRoute>
        } />
        <Route path="/examination" element={
          <ProtectedRoute><PageTransition><ExaminationOfConscience /></PageTransition></ProtectedRoute>
        } />
        <Route path="/prayers" element={
          <ProtectedRoute><PageTransition><Prayers /></PageTransition></ProtectedRoute>
        } />
        {NOVENAS_ENABLED ? <Route path="/novenas" element={<ProtectedRoute><NovenaEntry /></ProtectedRoute>} /> : <Route path="/novenas" element={<Navigate to="/prayers" replace />} />}
        <Route path="/learn" element={
          <ProtectedRoute><PageTransition><Learn /></PageTransition></ProtectedRoute>
        } />
        <Route path="/bible" element={
          <ProtectedRoute>
            <PageTransition key={bibleKey}>
              <Bible />
            </PageTransition>
          </ProtectedRoute>
        } />
        <Route path="/daily-walk" element={
          <ProtectedRoute><DailyWalkEntry /></ProtectedRoute>
        } />
        <Route path="/profile" element={
          <ProtectedRoute><PageTransition><Profile /></PageTransition></ProtectedRoute>
        } />
      </Routes>
    </AnimatePresence>
  )
}

function AppShell() {
  const location = useLocation()
  const { token, loading } = useAuth()
  const { lang } = useLang()
  useEffect(() => { if (token) return startPrayerHistorySync() }, [token])
  useEffect(() => {
    if (!token) return
    function prepare() {
      if (document.visibilityState === 'visible') {
        const today = getLocalDateKey()
        prefetchSaintsToday(today, lang)
        prefetchSaintsMonth(today, lang)
      }
    }
    prepare()
    const interval = setInterval(prepare, 60000)
    document.addEventListener('visibilitychange', prepare)
    window.addEventListener('online', prepare)
    return () => {
      clearInterval(interval)
      document.removeEventListener('visibilitychange', prepare)
      window.removeEventListener('online', prepare)
    }
  }, [token, lang])
  const isHome = location.pathname === '/' || location.pathname === '/home'
  useEffect(() => {
    if (!token || !isHome) return
    const prepare = () => { if (!document.hidden) { const account=prayerAccount(token); void prefetchRoutine(account, getLocalDateKey()); if(NOVENAS_ENABLED)void prefetchNovena(account).catch(()=>{}) } }
    prepare()
    window.addEventListener('online', prepare)
    document.addEventListener('visibilitychange', prepare)
    return () => {
      window.removeEventListener('online', prepare)
      document.removeEventListener('visibilitychange', prepare)
    }
  }, [token, isHome])
  const hideNav = !token || AUTH_ROUTES.includes(location.pathname) ||
    (loading && !isHome && !isSaintsRoute(location.pathname))

  return (
    <div className="app-shell">
      {/* Renders nothing. Sets data-color on <html>, which swaps the page
          background to the day's liturgical colour or to whatever the user
          pinned in settings. */}
      <LiturgicalTheme />
      <div className={`app-content ${hideNav ? 'no-nav' : ''}`}>
        <AnimatedRoutes />
      </div>
      {!hideNav && <NavBar />}
    </div>
  )
}

function App() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <BrowserRouter>
          <AppShell />
        </BrowserRouter>
      </AuthProvider>
    </LanguageProvider>
  )
}

export default App

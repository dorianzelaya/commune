import { createContext, useContext, useState, useEffect } from 'react'
import API_URL from '../config'
import * as syncedState from '../utils/syncedState'
import { clearPrayerHistoryCache } from '../utils/prayerHistoryStore'
import { clearRoutineCache } from '../utils/dailyRoutineApi'
import { clearNovenaCache } from '../utils/novenaApi'
import { clearMySaintsCache } from '../utils/mySaintsApi'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(() => localStorage.getItem('token'))
  const [loading, setLoading] = useState(true)

  // Resolve the logged-in user whenever we hold a token.
  // Without this, `user` stayed null forever and the account card
  // fell back to a placeholder name.
  useEffect(() => {
    let cancelled = false
    const controller = new AbortController()

    async function loadUser() {
      const saved = localStorage.getItem('token')

      if (!saved) {
        if (!cancelled) {
          setUser(null)
          setToken(null)
          setLoading(false)
        }
        return
      }

      const timeout = setTimeout(() => controller.abort(), 8000)
      try {
        const res = await fetch(`${API_URL}/auth/me`, {
          headers: { Authorization: `Bearer ${saved}` },
          signal: controller.signal,
        })

        if (cancelled) return

        if (res.ok) {
          const profile = await res.json()
          if (cancelled) return
          setUser(profile)
          setToken(saved)

          // Pages that initialize from synced personal state wait here.
          // Home uses the device's theme, date and verse while sync runs.
          await syncedState.hydrate()
          if (!cancelled) syncedState.start()
        } else if (res.status === 401) {
          // Token expired or invalid — clear it so the user is sent to login
          clearPrayerHistoryCache(saved)
          clearRoutineCache()
          clearNovenaCache()
    clearMySaintsCache()
          localStorage.removeItem('token')
          setToken(null)
          setUser(null)
          syncedState.stop()
          syncedState.clearLocal()
        }
      } catch {
        // Network failure: keep the token, just leave user unresolved
      } finally {
        clearTimeout(timeout)
        if (!cancelled) setLoading(false)
      }
    }

    loadUser()
    return () => {
      cancelled = true
      controller.abort()
    }
  }, [token])

  function login(newToken) {
    clearRoutineCache()
    clearNovenaCache()
    clearMySaintsCache()
    localStorage.setItem('token', newToken)
    setToken(newToken)   // triggers the effect above, which fetches the user
    setLoading(true)
  }

  function logout() {
    clearRoutineCache()
    clearNovenaCache()
    clearMySaintsCache()
    clearPrayerHistoryCache(localStorage.getItem('token'))
    localStorage.removeItem('token')
    setToken(null)
    setUser(null)
    // Stop pushing, then drop this user's synced keys so the next person
    // to log in on this device does not inherit them. Their copy is on
    // the server and comes back at their next login.
    syncedState.stop()
    syncedState.clearLocal()
  }

  return (
    <AuthContext.Provider value={{ user, setUser, token, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}

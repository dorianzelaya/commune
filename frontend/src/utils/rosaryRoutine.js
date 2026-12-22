// Only a confirmed guided Rosary finish calls this helper. Never add a
// practice to someone's routine, never toggle an already completed one,
// and never replay an old completion after a later manual uncheck.
import { availableForDay } from './dailyRoutine.js'

export async function completeRosaryPractice({ account, day, request, isCurrent, online }) {
  if (!account || !isCurrent() || !online()) return 'unavailable'
  try {
    const snapshot = await request(account, day)
    if (!isCurrent()) return 'unavailable'
    const practice = snapshot.practices.find(p => p.id === 'rosary')
    if (!practice || !availableForDay(practice, day)) return 'not-selected'
    if (snapshot.completed.includes('rosary')) return 'completed'
    const updated = await request(account, day, {
      completion: true, payload: { practice_id: 'rosary', completed: true },
    })
    return isCurrent() && updated.completed.includes('rosary') ? 'completed' : 'unavailable'
  } catch {
    return 'unavailable'
  }
}

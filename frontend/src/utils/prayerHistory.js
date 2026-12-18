// Date-only UTC arithmetic: independent of DST and elapsed hours.
export function validPrayerDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const date = new Date(value + 'T00:00:00Z')
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value
}
export function shiftPrayerDate(key, days) {
  const date = new Date(key + 'T00:00:00Z')
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}
export function mergePrayerDates(...lists) {
  return [...new Set(lists.flat().filter(validPrayerDate))].sort()
}
export function prayerStats(dates, today) {
  const recorded = mergePrayerDates(dates).filter(date => date <= today)
  const set = new Set(recorded)
  let longest = 0, run = 0, previous = null
  for (const date of recorded) {
    run = previous && shiftPrayerDate(previous, 1) === date ? run + 1 : 1
    longest = Math.max(longest, run)
    previous = date
  }
  // Yesterday's streak remains active until today's local day ends.
  let cursor = set.has(today) ? today : shiftPrayerDate(today, -1)
  let current = 0
  while (set.has(cursor)) {
    current++
    cursor = shiftPrayerDate(cursor, -1)
  }
  return { current, longest, prayedToday: set.has(today),
    week: Array.from({ length: 7 }, (_, i) => {
      const date = shiftPrayerDate(today, i - 6)
      return { date, prayed: set.has(date), today: date === today }
    }) }
}

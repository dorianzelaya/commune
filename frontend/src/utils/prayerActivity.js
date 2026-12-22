import { mergePrayerDates, shiftPrayerDate, validPrayerDate } from './prayerHistory.js'

// Month keys and date arithmetic are civil dates, not elapsed local hours.
// Use Monday-first weeks consistently in both supported languages.
export function monthKey(date) {
  return date.slice(0, 7)
}

export function shiftMonth(month, delta) {
  const date = new Date(month + '-01T12:00:00Z')
  date.setUTCMonth(date.getUTCMonth() + delta)
  return date.toISOString().slice(0, 7)
}

export function activityMonth(history, month, today) {
  const dates = mergePrayerDates(history.dates).filter(date => date <= today)
  const recorded = new Set(dates)
  const pending = new Set(history.pending || [])
  const first = month + '-01'
  const last = shiftPrayerDate(shiftMonth(month, 1) + '-01', -1)
  const offset = (new Date(first + 'T12:00:00Z').getUTCDay() + 6) % 7
  const length = Number(last.slice(-2))
  const cells = Array.from({ length: Math.ceil((offset + length) / 7) * 7 }, (_, i) => {
    const day = i - offset + 1
    if (day < 1 || day > length) return null
    const date = shiftPrayerDate(first, day - 1)
    return {
      date, day, today: date === today,
      status: date > today ? 'future' : recorded.has(date) ? 'recorded' : history.hasCache ? 'unrecorded' : 'unknown',
      pending: date <= today && recorded.has(date) && pending.has(date),
    }
  })
  const current = monthKey(today)
  const earliest = dates.length ? monthKey(dates[0]) : current
  return {
    cells,
    recorded: dates.filter(date => monthKey(date) === month).length,
    pending: cells.filter(cell => cell?.pending).length,
    canPrevious: month > earliest,
    canNext: month < current,
    current,
  }
}

export function clampActivityMonth(month, history, today) {
  const current = monthKey(today)
  const dates = mergePrayerDates(history.dates).filter(date => date <= today)
  const earliest = dates.length ? monthKey(dates[0]) : current
  if (!validPrayerDate(month + '-01') || month > current) return current
  return month < earliest ? earliest : month
}

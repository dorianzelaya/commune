import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
const read = path => readFileSync(new URL('../src/' + path, import.meta.url), 'utf8')
const walk = read('pages/DailyWalk.jsx')
const profile = read('pages/Profile.jsx')
const home = read('pages/Home.jsx')
const app = read('App.jsx')
const strings = read('i18n/strings.js')
const nav = read('components/NavBar.jsx')
assert.ok(home.includes("key: 'dailyWalk', path: '/daily-walk'"))
assert.ok(!home.includes("key: 'bible', path:"))
assert.ok(nav.includes("path: '/bible'"))
assert.ok(app.includes('path="/daily-walk"'))
const streak = read('components/PrayerStreak.jsx')
assert.match(walk, /<PrayerStreak\s+onViewHistory=\{\(\) => setView\('activity'\)\}\s*\/>/)
assert.doesNotMatch(streak, /prayer_streak|legacyStreak|legacyCount/)
assert.ok(!walk.includes('updateStreak'))
for (const key of ['saved_prayers','saved_verses','bible_read_chapters']) {
  assert.ok(walk.includes(key), key)
  assert.ok(!profile.includes(key), key)
}
for (const view of ['journal','reading-plan','saved','verses']) {
  assert.ok(walk.includes("activeView === '" + view + "'"), view)
  assert.ok(walk.includes("view: '" + view + "'"), view)
}
assert.ok(walk.includes("authFetch('/journal'"))
assert.ok(walk.includes("navigate('/home')"))
assert.ok(profile.includes('<ThemePicker />') && profile.includes('<LanguagePicker />'))
assert.ok(profile.includes('logout()'))
assert.doesNotMatch(walk, /profile-account-card|<ThemePicker|<LanguagePicker/)
assert.doesNotMatch(profile, /updateStreak|journal-compose|saved-verse-row/)
for (const key of ["home.tile.dailyWalk","home.tile.dailyWalk.sub","walk.eyebrow","walk.personalSpace","walk.streakDescription","walk.journalDescription","walk.readingDescription","walk.prayersDescription","walk.versesDescription","walk.chaptersRead"]) {
  assert.equal(strings.split("'" + key + "':").length - 1, 2, key)
}
console.log('Daily Walk Phase 1 checks passed')

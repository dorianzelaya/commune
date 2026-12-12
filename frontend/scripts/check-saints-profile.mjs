import assert from 'node:assert/strict'
import { profileCalendarHref, profileObservance, profileIsSaint, profileParagraphs } from '../src/utils/saintsProfile.js'
assert.equal(profileCalendarHref('/saints-feasts/calendar?profile=us_ascension_thursday','2027-04-23'),'/saints-feasts/calendar?profile=us_ascension_thursday&date=2027-04-23')
assert.equal(profileCalendarHref('/saints-feasts/calendar','2026-04-23'),'/saints-feasts/calendar?date=2026-04-23')
const dates=[{date:'2026-04-23'},{date:'2027-04-23'}]
assert.equal(profileObservance(dates,'2027-04-23'),dates[1])
assert.equal(profileObservance(dates,'2028-04-23'),dates[0])
assert.equal(profileObservance([],'2026-04-23'),null)
assert.ok(profileIsSaint('saint_group'))
assert.ok(profileIsSaint('individual_saint'))
assert.ok(!profileIsSaint('christ_or_mystery'))
assert.deepEqual(profileParagraphs('First.\n\nSecond.'),['First.','Second.'])
assert.deepEqual(profileParagraphs('One line.'),['One line.'])
assert.deepEqual(profileParagraphs(null),[])
console.log('Saints profile checks passed')

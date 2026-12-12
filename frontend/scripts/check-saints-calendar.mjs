import assert from 'node:assert/strict'
import { calendarMonthSeasons, calendarDayColor, calendarLegendColors, calendarObligationKey } from '../src/utils/saintsCalendar.js'
const days=[
  {
    "season_label": "Advent",
    "colors": [
      "violet",
      "white"
    ]
  },
  {
    "season_label": "Advent",
    "colors": [
      "rose"
    ]
  },
  {
    "season_label": "Christmas",
    "colors": [
      "white"
    ]
  },
  {
    "season_label": "Christmas",
    "colors": [
      "red"
    ]
  },
  {
    "season_label": "Christmas",
    "colors": []
  }
]
assert.deepEqual(calendarMonthSeasons(days),['Advent','Christmas'])
assert.deepEqual(calendarMonthSeasons([{season_label:'Adviento'},{season_label:'Navidad'}]),['Adviento','Navidad'])
assert.deepEqual(calendarLegendColors(days),['violet','white','red','rose'])
assert.equal(calendarDayColor({colors:['unknown','green']}),'green')
assert.deepEqual(calendarLegendColors([]),[])
assert.deepEqual(calendarMonthSeasons(),[])
for (const [day, expected] of [
  [
    {
      "date": "2026-12-20",
      "obligation": "obligatory"
    },
    "saints.sundayObligation"
  ],
  [
    {
      "date": "2026-12-25",
      "obligation": "obligatory"
    },
    "saints.obligatory"
  ],
  [
    {
      "date": "2026-12-20",
      "obligation": "dispensed"
    },
    "saints.dispensed"
  ],
  [
    {
      "date": "2026-12-21",
      "obligation": "none"
    },
    null
  ],
  [
    {
      "date": "2026-12-20"
    },
    null
  ]
]) {
  assert.equal(calendarObligationKey(day),expected)
}
console.log('Saints calendar checks passed')

import assert from 'node:assert/strict'
import { calendarMonthSeasons, calendarDayColor, calendarLegendColors } from '../src/utils/saintsCalendar.js'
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
console.log('Saints calendar checks passed')

// The season and the week of the season, worked out from the date.
//
// The readings API gives a season name and, when there is one, a saint's
// memorial. It does not give the week, so this derives it the way the
// calendar does: from Easter, which is computus, and from Advent, which
// is fixed to Christmas.
//
// Order matters here. Christmas is tested before Advent, because
// 26 December is after Advent began and would otherwise be read as
// Advent for the rest of the year.
//
// Not handled, and deliberately so: Ascension, which is Thursday in some
// provinces and Sunday in others, and local or transferred solemnities.
// Those need a province, which this app does not ask for.

const DAY = 86400000
const utc = (y, m, d) => new Date(Date.UTC(y, m, d))
const add = (date, n) => new Date(date.getTime() + n * DAY)
const weeksBetween = (a, b) => Math.floor((b - a) / (7 * DAY))

/** Meeus/Jones/Butcher. Gregorian Easter at UTC midnight. */
export function easterOf(year) {
  const a = year % 19
  const b = Math.floor(year / 100)
  const c = year % 100
  const d = Math.floor(b / 4)
  const e = b % 4
  const f = Math.floor((b + 8) / 25)
  const g = Math.floor((b - f + 1) / 3)
  const h = (19 * a + b - d - g + 15) % 30
  const i = Math.floor(c / 4)
  const k = c % 4
  const l = (32 + 2 * e + 2 * i - h - k) % 7
  const m = Math.floor((a + 11 * h + 22 * l) / 451)
  const month = Math.floor((h + l - 7 * m + 114) / 31)
  const day = ((h + l - 7 * m + 114) % 31) + 1
  return utc(year, month - 1, day)
}

/** The Sunday between 27 November and 3 December. */
export function adventOf(year) {
  const christmas = utc(year, 11, 25)
  const dow = christmas.getUTCDay()
  return add(add(christmas, -(dow === 0 ? 7 : dow)), -21)
}

/** Kept on the Sunday between 2 and 8 January in the United States. */
export function epiphanyOf(year) {
  const jan2 = utc(year, 0, 2)
  return add(jan2, (7 - jan2.getUTCDay()) % 7)
}

const ORD = {
  en: ['', 'First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth',
       'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth', 'Fourteenth', 'Fifteenth',
       'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first',
       'Twenty-second', 'Twenty-third', 'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth',
       'Twenty-seventh', 'Twenty-eighth', 'Twenty-ninth', 'Thirtieth', 'Thirty-first',
       'Thirty-second', 'Thirty-third', 'Thirty-fourth'],
  es: ['', 'Primera', 'Segunda', 'Tercera', 'Cuarta', 'Quinta', 'Sexta', 'Séptima', 'Octava',
       'Novena', 'Décima', 'Undécima', 'Duodécima', 'Decimotercera', 'Decimocuarta',
       'Decimoquinta', 'Decimosexta', 'Decimoséptima', 'Decimoctava', 'Decimonovena',
       'Vigésima', 'Vigésima primera', 'Vigésima segunda', 'Vigésima tercera',
       'Vigésima cuarta', 'Vigésima quinta', 'Vigésima sexta', 'Vigésima séptima',
       'Vigésima octava', 'Vigésima novena', 'Trigésima', 'Trigésima primera',
       'Trigésima segunda', 'Trigésima tercera', 'Trigésima cuarta'],
}

const SEASON = {
  advent: { en: 'Advent', es: 'Adviento', color: 'violet' },
  christmas: { en: 'Christmas', es: 'Navidad', color: 'white' },
  lent: { en: 'Lent', es: 'Cuaresma', color: 'violet' },
  easter: { en: 'Easter', es: 'Pascua', color: 'white' },
  ordinary: { en: 'Ordinary Time', es: 'Tiempo Ordinario', color: 'green' },
}

function specialDay(date, year, easter, advent) {
  const lentOne = add(easter, -42)
  const table = [
    [add(easter, -46), { en: 'Ash Wednesday', es: 'Miércoles de Ceniza' }, 'violet'],
    [add(lentOne, 21), { en: 'Lent · Fourth Week', es: 'Cuaresma · Cuarta semana' }, 'rose'],
    [add(easter, -7), { en: 'Palm Sunday', es: 'Domingo de Ramos' }, 'red'],
    [add(easter, -3), { en: 'Holy Thursday', es: 'Jueves Santo' }, 'white'],
    [add(easter, -2), { en: 'Good Friday', es: 'Viernes Santo' }, 'red'],
    [add(easter, -1), { en: 'Holy Saturday', es: 'Sábado Santo' }, 'violet'],
    [easter, { en: 'Easter Sunday', es: 'Domingo de Pascua' }, 'white'],
    [add(easter, 49), { en: 'Pentecost', es: 'Pentecostés' }, 'red'],
    [add(easter, 56), { en: 'The Most Holy Trinity', es: 'La Santísima Trinidad' }, 'white'],
    [add(advent, 14), { en: 'Advent · Third Week', es: 'Adviento · Tercera semana' }, 'rose'],
    [add(advent, -7), { en: 'Christ the King', es: 'Cristo Rey' }, 'white'],
    [utc(year, 11, 25), { en: 'The Nativity of the Lord', es: 'La Natividad del Señor' }, 'white'],
    [utc(year, 0, 1), { en: 'Mary, Mother of God', es: 'Santa María, Madre de Dios' }, 'white'],
    [epiphanyOf(year), { en: 'The Epiphany of the Lord', es: 'La Epifanía del Señor' }, 'white'],
    [add(epiphanyOf(year), 7), { en: 'The Baptism of the Lord', es: 'El Bautismo del Señor' }, 'white'],
    [utc(year, 10, 1), { en: 'All Saints', es: 'Todos los Santos' }, 'white'],
    [utc(year, 7, 15), { en: 'The Assumption', es: 'La Asunción' }, 'white'],
    [utc(year, 11, 8), { en: 'The Immaculate Conception', es: 'La Inmaculada Concepción' }, 'white'],
  ]
  for (const [when, name, color] of table) {
    if (date.getTime() === when.getTime()) return { name, color }
  }
  return null
}

/** liturgicalDay('2026-12-03', 'en') -> { label, color } */
export function liturgicalDay(key, lang = 'en') {
  const [y, m, d] = String(key).split('-').map(Number)
  const date = utc(y, m - 1, d)
  const year = date.getUTCFullYear()
  const easter = easterOf(year)
  const advent = adventOf(year)
  const pick = o => (lang === 'es' ? o.es : o.en)
  const ordinal = n => (ORD[lang] || ORD.en)[n] || String(n)
  const week = (k, n) => ({
    label: `${pick(SEASON[k])} · ${ordinal(n)} ${lang === 'es' ? 'semana' : 'Week'}`,
    color: SEASON[k].color,
  })

  const special = specialDay(date, year, easter, advent)
  if (special) return { label: pick(special.name), color: special.color }

  // Christmas first: its season runs past the start of the next Advent
  // in calendar order, and the octave would otherwise read as Advent.
  const baptism = add(epiphanyOf(year), 7)
  if (date >= utc(year, 11, 25) || date <= baptism) {
    return { label: pick(SEASON.christmas), color: 'white' }
  }

  if (date >= advent) return week('advent', weeksBetween(advent, date) + 1)

  const ash = add(easter, -46)
  if (date >= ash && date < easter) {
    const lentOne = add(easter, -42)
    if (date > add(easter, -7)) return { label: lang === 'es' ? 'Semana Santa' : 'Holy Week', color: 'violet' }
    if (date < lentOne) return { label: pick(SEASON.lent), color: 'violet' }
    return week('lent', weeksBetween(lentOne, date) + 1)
  }

  const pentecost = add(easter, 49)
  if (date >= easter && date <= pentecost) return week('easter', weeksBetween(easter, date) + 1)

  // Ordinary Time in two stretches: counted forward from the Baptism of
  // the Lord, and backwards from Christ the King, which is always the
  // thirty-fourth week.
  if (date < ash) return week('ordinary', weeksBetween(baptism, date) + 1)
  return week('ordinary', 34 - weeksBetween(add(date, -date.getUTCDay()), add(advent, -7)))
}

export default liturgicalDay

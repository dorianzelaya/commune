import { ARTWORK } from '../data/saintsArtwork.js'
import { compactArtworkCredit } from './saintsArtworkCredit.js'

// Reuse only reviewed CC0 paintings already distributed with Commune.
// These are seasonal illustrations, not claims about the day's Gospel,
// the exact Sunday or an unapproved celebration profile.
const SEASONS = {
  advent: {
    artwork: 'annunciation',
    en: 'Advent is a time of hope and preparation for the coming of Christ.',
    es: 'El Adviento es un tiempo de esperanza y preparación para la venida de Cristo.',
  },
  christmas: {
    artwork: 'christmas',
    en: 'In the Christmas season, the Church celebrates the birth of Jesus Christ and the mystery of God made man.',
    es: 'En el tiempo de Navidad, la Iglesia celebra el nacimiento de Jesucristo y el misterio de Dios hecho hombre.',
  },
  lent: {
    artwork: 'good-friday',
    en: 'Lent invites us to prayer, fasting and charity as we prepare to celebrate the Paschal mystery.',
    es: 'La Cuaresma nos invita a la oración, el ayuno y la caridad mientras nos preparamos para celebrar el misterio pascual.',
  },
  triduum: {
    artwork: 'good-friday',
    en: 'In the Paschal Triduum, the Church commemorates the Passion, death and Resurrection of Jesus Christ.',
    es: 'En el Triduo Pascual, la Iglesia conmemora la pasión, muerte y resurrección de Jesucristo.',
  },
  easter: {
    artwork: 'easter-sunday',
    en: 'The Easter season celebrates the Resurrection of Christ and the new life we receive through him.',
    es: 'El tiempo pascual celebra la resurrección de Cristo y la vida nueva que recibimos por medio de él.',
  },
  ordinary: {
    artwork: 'christ-the-king-sunday',
    en: 'In Ordinary Time, the Church reflects on the life and teachings of Jesus Christ and grows in discipleship.',
    es: 'En el Tiempo Ordinario, la Iglesia medita sobre la vida y las enseñanzas de Jesucristo y crece en el seguimiento del Señor.',
  },
  general: {
    artwork: 'christ-the-king-sunday',
    en: 'The liturgical year invites us to contemplate the mystery of Christ in the life of the Church.',
    es: 'El año litúrgico nos invita a contemplar el misterio de Cristo en la vida de la Iglesia.',
  },
}

function normalize(value) {
  return String(value ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[_-]/g, ' ').trim()
}

function seasonKey(day) {
  const label = normalize(day.season_label)
  if (/triduum|triduo/.test(label)) return 'triduum'
  if (/advent|adviento/.test(label)) return 'advent'
  if (/christmas|navidad/.test(label)) return 'christmas'
  if (/lent|cuaresma|holy week|semana santa/.test(label)) return 'lent'
  if (/easter|pascua|pascual/.test(label)) return 'easter'
  if (/ordinary|ordinario/.test(label)) return 'ordinary'
  return 'general'
}

export function seasonalLandingFeature(day, lang) {
  if (day?.meta?.visibility !== 'approved' || day.meta.lang !== lang ||
      !['en', 'es'].includes(lang) || day.featured_article) return null
  const principal = day.occurrences?.find(item => item.role === 'primary')
  if (!principal?.name) return null
  const season = seasonKey(day)
  const context = SEASONS[season]
  const gaudete = season === 'advent' && /third sunday|tercer domingo|3rd sunday|iii domingo|gaudete/.test(normalize(principal.name))
  const laetare = season === 'lent' && /fourth sunday|cuarto domingo|4th sunday|iv domingo|laetare/.test(normalize(principal.name))
  const special = gaudete ? {
    artwork: 'visitation-of-mary',
    subtitle: lang === 'es' ? 'Domingo de Gaudete' : 'Gaudete Sunday',
    description: lang === 'es'
      ? 'La Iglesia se alegra porque se acerca la celebración del nacimiento de Cristo.'
      : 'The Church rejoices as the celebration of Christ’s birth draws near.',
  } : laetare ? {
    artwork: 'good-friday',
    subtitle: lang === 'es' ? 'Domingo de Laetare' : 'Laetare Sunday',
    description: lang === 'es'
      ? 'En medio de la Cuaresma, la Iglesia se alegra ante la cercanía de la Pascua.'
      : 'In the midst of Lent, the Church rejoices as Easter draws near.',
  } : null
  return {
    principal,
    title: principal.name,
    subtitle: special && !normalize(principal.name).includes(gaudete ? 'gaudete' : 'laetare') ? special.subtitle : null,
    description: special?.description ?? context[lang],
    artworkKey: special?.artwork ?? context.artwork,
  }
}

export function seasonalLandingArtwork(day, lang) {
  const feature = seasonalLandingFeature(day, lang)
  if (!feature) return null
  const work = ARTWORK[feature.artworkKey]
  if (!work || work.license !== 'CC0 1.0') return null
  const credit = compactArtworkCredit(work, feature.artworkKey, lang)
  if (!credit) return null
  return {
    state: 'approved_asset',
    url: work.url,
    display_credit: credit,
    caption: (lang === 'es' ? 'Imagen de contexto litúrgico: ' : 'Liturgical context artwork: ') + credit,
    credit: work.credit_bilingual[lang],
    license_url: work.license_url,
    source_url: work.source_url,
    contextual: true,
  }
}

// The featured day already presents the principal observance and obligation.
// Preserve any additional observances and reading options, without repeating them.
export function seasonalLandingAdditional(day, feature) {
  if (!feature) return day
  const occurrences = day.occurrences.filter(item => item !== feature.principal && item.role !== 'primary')
  if (!occurrences.length && !day.reading_options?.length) return null
  return { ...day, occurrences, obligation: null }
}

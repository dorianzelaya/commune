import { ARTWORK, SHARED_ARTWORK, SHARED_ARTWORK_CONTEXT } from '../data/saintsArtwork.js'
import { compactArtworkCredit } from './saintsArtworkCredit.js'

// Sealed publication artwork takes precedence; only decorate approved profiles.
export function approvedCelebrationArtwork(article, lang) {
  if (!article || article.meta?.visibility !== 'approved' ||
      article.meta?.lang !== lang || !['en', 'es'].includes(lang) ||
      typeof article.id !== 'string' || typeof article.name !== 'string') return null
  const key = Object.hasOwn(SHARED_ARTWORK, article.id) ? SHARED_ARTWORK[article.id] : article.id
  if (!Object.hasOwn(ARTWORK, key)) return article.artwork ?? null
  const work = ARTWORK[key]
  const display_credit = compactArtworkCredit(work, key, lang)
  const attribution_url = work.license.startsWith('CC BY') ? `/saints-artwork/attribution-${lang}.html#${encodeURIComponent(key)}` : null
  // Keep sealed artwork authoritative; only add presentation metadata if its asset matches the catalog.
  if (article.artwork?.state === 'approved_asset') {
    return article.artwork.url === work.url ? { ...article.artwork, display_credit, attribution_url } : article.artwork
  }
  if (article.artwork?.state !== 'placeholder' && article.artwork != null) return article.artwork
  const context = Object.hasOwn(SHARED_ARTWORK_CONTEXT, article.id) ? SHARED_ARTWORK_CONTEXT[article.id] : null
  return {
    state: 'approved_asset', url: work.url,
    caption: (context?.caption ?? work.caption)[lang],
    credit: (context?.credit_bilingual ?? work.credit_bilingual)[lang],
    show_caption: true,
    display_credit,
    attribution_url,
    contextual: Boolean(context) || /contextual|not (?:a portrait|depicted|shown|identified)|not a depiction|no aparece|no representa|no es un retrato|no se identifica/i.test((context?.caption ?? work.caption)[lang]),
    license_url: work.license_url, source_url: work.source_url,
  }
}

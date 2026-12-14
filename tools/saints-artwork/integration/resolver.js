import { ARTWORK, SHARED_ARTWORK, SHARED_ARTWORK_CONTEXT } from '../data/saintsArtwork.js'

// Sealed publication artwork takes precedence; only decorate approved profiles.
export function approvedCelebrationArtwork(article, lang) {
  if (!article || article.meta?.visibility !== 'approved' ||
      article.meta?.lang !== lang || !['en', 'es'].includes(lang) ||
      typeof article.id !== 'string' || typeof article.name !== 'string') return null
  if (article.artwork?.state === 'approved_asset') return article.artwork
  if (article.artwork?.state !== 'placeholder' && article.artwork != null) return article.artwork
  const key = Object.hasOwn(SHARED_ARTWORK, article.id) ? SHARED_ARTWORK[article.id] : article.id
  if (!Object.hasOwn(ARTWORK, key)) return article.artwork ?? null
  const work = ARTWORK[key]
  const context = Object.hasOwn(SHARED_ARTWORK_CONTEXT, article.id) ? SHARED_ARTWORK_CONTEXT[article.id] : null
  return {
    state: 'approved_asset', url: work.url,
    caption: (context?.caption ?? work.caption)[lang],
    credit: (context?.credit_bilingual ?? work.credit_bilingual)[lang],
    show_caption: true,
    license_url: work.license_url, source_url: work.source_url,
  }
}

import { ARTWORK, SHARED_ARTWORK } from '../data/saintsArtwork.js'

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
  const es = lang === 'es'
  const title = work.title
  const license = work.license === 'Public domain' ? (es ? 'Dominio público' : 'Public domain') : work.license
  const change = es ? 'Redimensionada y convertida a WebP; sin recorte adicional.' : 'Resized and converted to WebP; no additional crop.'
  return {
    state: 'approved_asset', url: work.url,
    caption: es ? `Imagen para ${article.name}: ${title}` : `Artwork for ${article.name}: ${title}`,
    credit: `${title} — ${work.artist}. ${license}. ${change}`,
    license_url: work.license_url, source_url: work.source_url,
  }
}

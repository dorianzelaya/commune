// Only reviewed local thumbnails; retain attribution where required.
export function saintThumbnail(artwork) {
  if(artwork?.state!=='approved_asset') return null
  const url=artwork.url
  if(typeof url!=='string'||!/^\/saints-artwork\/[a-zA-Z0-9_-]+\.webp$/.test(url)) return null
  const creditUrl=typeof artwork.attribution_url==='string' && /^\/saints-artwork\/attribution-(en|es)\.html#[a-zA-Z0-9_%:-]+$/.test(artwork.attribution_url)?artwork.attribution_url:null
  const unrestricted=/^https?:\/\/creativecommons\.org\/publicdomain\/(?:zero|mark)\//i.test(artwork.license_url||'')
  if(!creditUrl && !unrestricted) return null
  return {url,creditUrl,contextual:!!artwork.contextual}
}

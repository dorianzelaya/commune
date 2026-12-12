// Do not display a known stale Judith passage while the corrected API deploys.
export function guadalupeJudithSelection(ref){return typeof ref==='string' && /^Judith\s+13\s*:\s*18\s*bcde\s*,\s*19\.?$/i.test(ref.trim())}

export function currentReadingSnapshot(data){return Boolean(data && (!['first_reading_ref','psalm_ref','second_reading_ref','gospel_ref'].some(key=>guadalupeJudithSelection(data[key])) || data.scripture_revision===2))}

export function resolvedReadingLocation(locations, slot, ref, books){
  const loc=locations?.find(item=>item.slot===slot && item.ref===ref);
  if(!loc || !loc.book_slug || !Number.isInteger(loc.chapter) || !Number.isInteger(loc.verse))return null;
  return {slug:loc.book_slug,chapter:loc.chapter,verse:loc.verse,verseEnd:loc.verse_end??loc.verse,testament:books.OT.some(book=>book.slug===loc.book_slug)?'OT':'NT'};
}

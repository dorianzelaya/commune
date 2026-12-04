// Turning a lectionary psalm reference into stanzas of the app's own
// Douay-Rheims text.
//
// Two separate problems. The reference is in NAB numbering and the
// Bible is Vulgate, so the psalm number and sometimes the verse number
// shift; this mirrors backend/psalm_converter.py exactly. And the
// reference's own punctuation carries the stanza divisions: in
// "118:1 and 8-9, 19-21, 25-27a" the commas separate stanzas and "and"
// joins verses inside one.
//
// A partial verse like 27a is taken whole. The Douay text has no
// half-verses to cut at, and inventing a split point would be editing
// Scripture.

/** Mirrors convert_psalm_reference in the backend. */
export function vulgateFor(nab, verse) {
  if (nab <= 8) return { chapter: nab, offset: 0 }
  if (nab === 9 || nab === 10) return { chapter: 9, offset: 0 }
  if (nab <= 113) return { chapter: nab - 1, offset: 0 }
  if (nab === 114) return { chapter: 113, offset: 0 }
  if (nab === 115) return { chapter: 113, offset: 8 }
  if (nab === 116) return verse >= 10 ? { chapter: 115, offset: -9 } : { chapter: 114, offset: 0 }
  if (nab <= 146) return { chapter: nab - 1, offset: 0 }
  if (nab === 147) return verse >= 12 ? { chapter: 147, offset: -11 } : { chapter: 146, offset: 0 }
  if (nab <= 150) return { chapter: nab, offset: 0 }
  return null
}

/** "Psalm 118:1 and 8-9, 19-21, 25-27a" -> { nab: 118, stanzas: [[1,8,9],[19,20,21],[25,26,27]] } */
export function parsePsalmRef(ref) {
  const m = /(\d+)\s*:\s*(.+)$/.exec(ref || '')
  if (!m) return null
  const stanzas = m[2]
    .split(',')
    .map(part => part.split(/\band\b/i).flatMap(range => {
      const r = /(\d+)[a-z]*(?:\s*[-–]\s*(\d+)[a-z]*)?/.exec(range.trim())
      if (!r) return []
      const from = parseInt(r[1], 10)
      const to = r[2] ? parseInt(r[2], 10) : from
      const out = []
      for (let i = from; i <= to && i - from < 40; i++) out.push(i)
      return out
    }))
    .filter(g => g.length)
  if (!stanzas.length) return null
  return { nab: parseInt(m[1], 10), stanzas }
}

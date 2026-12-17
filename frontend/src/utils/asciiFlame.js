// The approved Daily Walk prototype: four nested flame silhouettes, with
// animated tips and rising embers. All visible marks are ASCII characters.
export const FLAME_WIDTH = 28
export const FLAME_HEIGHT = 24
export const FLAME_FRAME_COUNT = 24
export const FLAME_FRAME_MS = 85
export const FLAME_PALETTE = ['#9c7036','#bb8b46','#d6a75b','#e6bd76','#f3d394','#fff0c4']
const GLYPHS = ['.',':','+','*','#','@']
const SHAPES = [
  [[12,1],[14,3],[17,5],[18.5,8],[18,11],[20.5,10],[22,7],[24,10],[26,14],[26,17],[24,20],[21,22],[17,23],[10,23],[6,22],[3,20],[1.5,17],[2,13],[4,10],[4.5,13],[6.5,14],[8,11],[8,8],[9,5],[11,3]],
  [[12.5,5],[15.5,8],[16.5,11],[16,14],[19,13],[22,11],[24,15],[24,18],[21,21],[17,22.5],[10,22.5],[6,21],[4,18],[4,15],[7,17],[10,13],[10,10],[11,7]],
  [[13,11],[15,14],[17,16],[19,14],[21,17],[20,20],[17,22],[11,22],[8,20],[8,17],[10,15],[12,13]],
  [[13,15],[15,17],[16,18],[18,17],[18.5,20],[16,21.8],[12,21.8],[10,20],[11,18]],
]

function inside(x, y, polygon) {
  let hit = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[i], b = polygon[j]
    if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) hit = !hit
  }
  return hit
}

function move(polygon, t) {
  return polygon.map(([x, y]) => {
    const a = Math.pow(Math.max(0, 1 - y / 23), 1.4)
    return [x + a * (1.7 * Math.sin(t + y * .32) + .7 * Math.sin(t * 2 + x)), y + a * .8 * Math.cos(t + x * .4)]
  })
}

export function flameFrame(frame) {
  const f = ((frame % FLAME_FRAME_COUNT) + FLAME_FRAME_COUNT) % FLAME_FRAME_COUNT
  const t = f / FLAME_FRAME_COUNT * Math.PI * 2
  const shapes = SHAPES.map(p => move(p, t))
  const rows = []
  for (let y = 0; y < FLAME_HEIGHT; y++) {
    let row = ''
    for (let x = 0; x < FLAME_WIDTH; x++) {
      let layer = -1
      for (let k = 0; k < 4; k++) if (inside(x + .5, y + .5, shapes[k])) layer = k
      let n = -1
      if (layer >= 0) {
        const edge = !inside(x - .4, y + .5, shapes[0]) || !inside(x + 1.4, y + .5, shapes[0]) || !inside(x + .5, y - .2, shapes[0])
        n = edge ? 1 : layer === 0 ? 2 : layer === 1 ? 3 : layer === 2 ? 4 : 5
        if (!edge && layer < 2 && Math.sin(x * 1.7 + y * 2.3 + t * 2) > .65) n = Math.max(1, n - 1)
      }
      for (let k = 0; k < 3; k++) {
        const age = ((f + k * 9) % FLAME_FRAME_COUNT) / FLAME_FRAME_COUNT
        const sx = Math.round(13 + k * 3 + Math.sin(t + k * 2) * 2)
        const sy = Math.round(8 - age * 8)
        if (layer < 0 && x === sx && y === sy) n = age > .65 ? 0 : 2
      }
      row += n < 0 ? ' ' : GLYPHS[n]
    }
    rows.push(row)
  }
  return rows.join('\n')
}

// Icon-size version of the same animation. Pool each 2x2 cell rather than
// shrinking 672 tiny glyphs until they are unreadable. Preserve sparse
// embers and the bright inner flame.
export const COMPACT_FLAME_WIDTH = FLAME_WIDTH / 2
export const COMPACT_FLAME_HEIGHT = FLAME_HEIGHT / 2
export function compactFlameFrame(frame) {
  const source = flameFrame(frame).split('\n')
  const rows = []
  for (let y = 0; y < FLAME_HEIGHT; y += 2) {
    let row = ''
    for (let x = 0; x < FLAME_WIDTH; x += 2) {
      const cells = [source[y][x], source[y][x + 1], source[y + 1][x], source[y + 1][x + 1]]
      const levels = cells.map(glyph => GLYPHS.indexOf(glyph)).filter(n => n >= 0)
      if (!levels.length) row += ' '
      else if (levels.length === 1) row += GLYPHS[Math.min(levels[0], 1)]
      else row += GLYPHS[Math.max(...levels)]
    }
    rows.push(row)
  }
  return rows.join('\n')
}

// Group adjacent equal glyphs so React updates runs, not individual cells.
export function flameRuns(frame) {
  return (frame.match(/([.:+*#@])\1*|[ \n]+/g) || []).map(text => ({
    text,
    color: FLAME_PALETTE[GLYPHS.indexOf(text[0])] || null,
  }))
}

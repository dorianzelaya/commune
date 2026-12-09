// A five-decade rosary, drawn the way a prayer book would print it.
//
// The bead count is the thing to get right, so none of it is drawn by
// hand: the loop is generated from the sequence below and the pendant
// from a list of offsets, which makes the diagram 59 beads by
// construction — 6 large and 53 small, the traditional count.
//
//   pendant   crucifix, 1 large, 3 small, 1 large        2 large,  3 small
//   loop      (10 small + 1 large) x4, then 10 small     4 large, 50 small
//
// The loop's four large beads carry the Our Father of the second
// through fifth decades; the first decade's Our Father is the large
// bead below the centerpiece, which is also where the Glory Be is said.

// The drawing is deliberately narrow: the viewBox is only as wide as it
// has to be, so that on a 320px screen the labels still scale up to
// around ten pixels instead of shrinking into decoration.
const CX = 180
const CY = 104
const RX = 62
const RY = 84

// Where the centerpiece sits, and the beads after it, evenly spaced all
// the way round. 54 beads plus the centerpiece share 55 positions.
const LOOP_SLOTS = 55

function buildLoop() {
  const beads = []
  for (let decade = 0; decade < 5; decade++) {
    for (let i = 0; i < 10; i++) beads.push('small')
    if (decade < 4) beads.push('large')
  }
  return beads.map((size, i) => {
    const angle = ((i + 1) * 2 * Math.PI) / LOOP_SLOTS
    return {
      size,
      x: CX + RX * Math.sin(angle),
      y: CY + RY * Math.cos(angle),
    }
  })
}

const LOOP = buildLoop()

// Indices of the two loop beads a label points at. 17 is a Hail Mary
// bead high on the right; 43 is the large bead on the left, the fifth
// decade's Our Father.
const HAIL_MARY_BEAD = LOOP[17]
const OUR_FATHER_BEAD = LOOP[43]

const CENTER_Y = CY + RY
const PENDANT = {
  gloryBe: CENTER_Y + 26,
  hailMarys: [CENTER_Y + 48, CENTER_Y + 63, CENTER_Y + 78],
  ourFather: CENTER_Y + 102,
  crossTop: CENTER_Y + 118,
  crossArm: CENTER_Y + 136,
  crossBottom: CENTER_Y + 176,
}

// Where a leader line ends and its label begins, on either side.
const LEFT_EDGE = 112
const RIGHT_EDGE = 248
const LABEL_GAP = 8
const LINE_HEIGHT = 14

function RosaryDiagram({ t }) {
  // Each label is one string in the table with its line breaks marked,
  // so a translator controls the wrapping and nothing has to be measured
  // at runtime.
  const label = (key, side, y, target) => {
    const lines = t(key).split('|')
    const anchorX = side === 'left' ? LEFT_EDGE : RIGHT_EDGE
    const textX = side === 'left' ? anchorX - LABEL_GAP : anchorX + LABEL_GAP
    // The bend sits halfway between the bead and the label, which keeps
    // the leader moving in one direction and so never doubling back on
    // itself, wherever the bead happens to be.
    const elbowX = (target.x + anchorX) / 2
    const first = y - ((lines.length - 1) * LINE_HEIGHT) / 2
    return (
      <g key={key}>
        <polyline
          className="rosary-diagram-leader"
          points={`${target.x},${target.y} ${elbowX},${y} ${anchorX},${y}`}
        />
        <text
          className="rosary-diagram-label"
          x={textX}
          y={first}
          textAnchor={side === 'left' ? 'end' : 'start'}
        >
          {lines.map((line, i) => (
            <tspan key={i} x={textX} dy={i === 0 ? 0 : LINE_HEIGHT}>
              {line}
            </tspan>
          ))}
        </text>
      </g>
    )
  }

  return (
    <svg
      className="rosary-diagram-svg"
      viewBox="0 0 360 384"
      role="img"
      aria-label={t('rosary.diagram.alt')}
    >
      {/* The cord: the loop, then the length down to the crucifix. */}
      <ellipse className="rosary-diagram-cord" cx={CX} cy={CY} rx={RX} ry={RY} />
      <line
        className="rosary-diagram-cord"
        x1={CX}
        y1={CENTER_Y}
        x2={CX}
        y2={PENDANT.crossTop}
      />

      {LOOP.map((bead, i) => (
        <circle
          key={i}
          className={`rosary-diagram-bead is-${bead.size}`}
          cx={bead.x}
          cy={bead.y}
          r={bead.size === 'large' ? 5.5 : 3.2}
        />
      ))}

      {/* Centerpiece, set on its point the way a medal hangs. */}
      <rect
        className="rosary-diagram-center"
        x={CX - 6.5}
        y={CENTER_Y - 6.5}
        width="13"
        height="13"
        transform={`rotate(45 ${CX} ${CENTER_Y})`}
      />

      <circle className="rosary-diagram-bead is-large" cx={CX} cy={PENDANT.gloryBe} r="5.5" />
      {PENDANT.hailMarys.map(y => (
        <circle key={y} className="rosary-diagram-bead is-small" cx={CX} cy={y} r="3.2" />
      ))}
      <circle className="rosary-diagram-bead is-large" cx={CX} cy={PENDANT.ourFather} r="5.5" />

      <line
        className="rosary-diagram-cross"
        x1={CX}
        y1={PENDANT.crossTop}
        x2={CX}
        y2={PENDANT.crossBottom}
      />
      <line
        className="rosary-diagram-cross"
        x1={CX - 17}
        y1={PENDANT.crossArm}
        x2={CX + 17}
        y2={PENDANT.crossArm}
      />

      {label('rosary.diagram.hailMarys', 'right', 48, HAIL_MARY_BEAD)}
      {label('rosary.diagram.ourFatherBead', 'left', 128, OUR_FATHER_BEAD)}
      {label('rosary.diagram.center', 'left', 196, { x: CX - 10, y: CENTER_Y })}
      {label('rosary.diagram.gloryBe', 'right', PENDANT.gloryBe, { x: CX + 7, y: PENDANT.gloryBe })}
      {label('rosary.diagram.threeHailMarys', 'left', PENDANT.hailMarys[1], {
        x: CX - 6,
        y: PENDANT.hailMarys[1],
      })}
      {label('rosary.diagram.ourFather', 'right', PENDANT.ourFather, {
        x: CX + 7,
        y: PENDANT.ourFather,
      })}
      {label('rosary.diagram.cross', 'left', PENDANT.crossArm + 6, {
        x: CX - 17,
        y: PENDANT.crossArm,
      })}
    </svg>
  )
}

export default RosaryDiagram

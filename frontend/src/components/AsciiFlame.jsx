import { useEffect, useState } from 'react'
import { compactFlameFrame, flameRuns, FLAME_FRAME_COUNT, FLAME_FRAME_MS } from '../utils/asciiFlame.js'

// Calculate once per module load, never on each animation tick.
const FRAMES = Array.from({ length: FLAME_FRAME_COUNT }, (_, i) => flameRuns(compactFlameFrame(i)))

export default function AsciiFlame() {
  const [frame, setFrame] = useState(0)

  useEffect(() => {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    let timer = null

    function stop() {
      if (timer !== null) window.clearInterval(timer)
      timer = null
    }

    function sync() {
      stop()
      if (motion.matches) {
        setFrame(0)
        return
      }
      if (!document.hidden) {
        timer = window.setInterval(() => setFrame(i => (i + 1) % FLAME_FRAME_COUNT), FLAME_FRAME_MS)
      }
    }

    sync()
    motion.addEventListener('change', sync)
    document.addEventListener('visibilitychange', sync)
    return () => {
      stop()
      motion.removeEventListener('change', sync)
      document.removeEventListener('visibilitychange', sync)
    }
  }, [])

  // Decorative only: the adjacent localized streak count is the accessible text.
  return (
    <div className="daily-walk-flame" aria-hidden="true">
      <pre className="daily-walk-flame-ascii">{FRAMES[frame].map((run, i) =>
        run.color ? <span key={i} style={{ color: run.color }}>{run.text}</span> : run.text
      )}</pre>
    </div>
  )
}

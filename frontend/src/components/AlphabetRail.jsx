import { useLayoutEffect, useRef, useState } from 'react'

const LETTER_REST = 10
const LETTER_REACH = 18

// Shared Glossary / Saints & Feasts rail. Measure the real scrollport and
// header rather than assuming a fixed header height: Glossary overlays
// its header while Saints keeps the header in normal document flow.
export default function AlphabetRail({ alphabet, present, label = 'A to Z' }) {
  const [active, setActive] = useState(null)
  const [top, setTop] = useState(null)
  const railRef = useRef(null)
  const dragging = useRef(null)

  function layout() {
    const page = railRef.current?.closest('.page')
    const box = page?.querySelector('.page-content')
    if (!box) return null
    const header = page.querySelector('.page-header')
    const scrollTop = box.getBoundingClientRect().top
    const edge = Math.max(scrollTop, header?.getBoundingClientRect().bottom ?? scrollTop)
    return { box, edge, header }
  }

  useLayoutEffect(() => {
    const initial = layout()
    if (!initial) return
    const read = () => {
      const current = layout()
      if (!current) return
      const { box, edge } = current
      setTop(edge + LETTER_REST)
      let letter = null
      for (const section of box.querySelectorAll('[data-index-letter]')) {
        if (section.getBoundingClientRect().top <= edge + LETTER_REACH) {
          letter = section.dataset.indexLetter
        } else break
      }
      const scrollable = box.scrollHeight > box.clientHeight + 2
      if (scrollable && box.scrollTop + box.clientHeight >= box.scrollHeight - 2) {
        letter = [...alphabet].reverse().find(l => present.has(l)) ?? letter
      }
      setActive(letter || alphabet.find(l => present.has(l)) || null)
    }
    read()
    initial.box.addEventListener('scroll', read, { passive: true })
    window.addEventListener('resize', read)
    const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(read)
    observer?.observe(initial.box)
    if (initial.header) observer?.observe(initial.header)
    return () => {
      initial.box.removeEventListener('scroll', read)
      window.removeEventListener('resize', read)
      observer?.disconnect()
    }
  }, [alphabet, present])

  function jumpTo(letter, focus = false) {
    if (!present.has(letter)) return
    const current = layout()
    const section = current && [...current.box.querySelectorAll('[data-index-letter]')]
      .find(node => node.dataset.indexLetter === letter)
    if (!section) return
    const { box, edge } = current
    box.scrollTo({ top: Math.max(0, box.scrollTop + section.getBoundingClientRect().top -
      edge - LETTER_REST), behavior: 'auto' })
    setActive(letter)
    if (focus) section.querySelector('h2')?.focus({ preventScroll: true })
  }

  function letterAt(clientY) {
    const rail = railRef.current
    if (!rail) return null
    const y = clientY - rail.getBoundingClientRect().top
    for (const el of rail.querySelectorAll('.glossary-rail-letter')) {
      if (y >= el.offsetTop && y <= el.offsetTop + el.offsetHeight) return el.dataset.letter
    }
    return null
  }

  function onPointerDown(event) {
    if (event.button !== 0) return
    dragging.current = event.pointerId
    railRef.current?.setPointerCapture?.(event.pointerId)
    const letter = letterAt(event.clientY)
    if (letter) jumpTo(letter)
  }

  function onPointerMove(event) {
    if (dragging.current !== event.pointerId) return
    const letter = letterAt(event.clientY)
    if (letter && letter !== active) jumpTo(letter)
  }

  function onPointerEnd(event) {
    if (dragging.current === event.pointerId) dragging.current = null
  }

  return (
    <nav className="glossary-rail" ref={railRef} aria-label={label}
         onPointerDown={onPointerDown} onPointerMove={onPointerMove}
         onPointerUp={onPointerEnd} onPointerCancel={onPointerEnd}
         onLostPointerCapture={onPointerEnd}
         style={{ touchAction: 'none', ...(top == null ? {} : { top }) }}>
      {alphabet.map(letter => {
        const has = present.has(letter)
        return (
          <button type="button" key={letter} data-letter={letter}
                  className={'glossary-rail-letter' + (has ? '' : ' is-empty') +
                    (active === letter ? ' is-active' : '')}
                  tabIndex={has ? 0 : -1} disabled={!has}
                  aria-current={active === letter ? 'true' : undefined}
                  onClick={event => jumpTo(letter, event.detail === 0)}>
            {letter}
          </button>
        )
      })}
    </nav>
  )
}

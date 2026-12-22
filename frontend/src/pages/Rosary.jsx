import { useState, useEffect, useRef, useLayoutEffect } from 'react'
import { useLang } from '../i18n/LanguageContext'
import BackButton from '../components/BackButton'
import RosaryDiagram from '../components/RosaryDiagram'
import { recordPrayerToday } from '../utils/prayerHistoryStore'
import { recordRosaryRoutineCompletion } from '../utils/dailyRoutineApi'
import { getTodaysMysteries, buildRosarySteps } from '../data/rosary'
import { getMysteries, getRosaryPrayers, setLabelKey } from '../data/rosaryIndex'

// The ten steps keep their own numbers, which run unbroken across the
// three parts of the rosary they are grouped into. Their text lives in
// the string table as rosary.how.N.title / .desc, so the guide reads in
// whichever language is current.
const HOW_TO_SECTIONS = [
  { key: 'rosary.stage.opening', steps: [1, 2, 3, 4] },
  { key: 'rosary.guide.decades', steps: [5, 6, 7, 8, 9] },
  { key: 'rosary.stage.closing', steps: [10] },
]

// A prayer short enough to sit in the middle of the screen with nothing
// to scroll. Measured in characters because that is what the layout
// actually depends on, and because it has to hold in Spanish too, where
// the same prayer runs longer. The Sign of the Cross, the Our Father,
// the Hail Mary, the Glory Be and the Fatima Prayer fall under it in
// both languages; the Creed and the Hail Holy Queen do not, and stay
// left-aligned and scrollable, as do the mystery meditations.
const CENTER_MAX_CHARS = 340

// Where you were, so an interrupted rosary can be picked up. Only the
// mystery name and step index are stored; the steps themselves are rebuilt,
// so a change to the step data can never leave someone resuming into a
// position that no longer exists.
function readSaved(mysteries) {
  try {
    const name = localStorage.getItem('rosary_mystery')
    const step = parseInt(localStorage.getItem('rosary_step'), 10)
    if (!name || !mysteries[name] || Number.isNaN(step)) return null
    return { name, step }
  } catch {
    return null
  }
}

function clearSaved() {
  try {
    localStorage.removeItem('rosary_mystery')
    localStorage.removeItem('rosary_step')
  } catch {
    // Storage blocked. Nothing to clear.
  }
}

// Which of the seven stages of the rosary a step belongs to: 0 for the
// opening prayers, 1..5 for the five decades, 6 for the closing prayers.
//
// Read off the sequence buildRosarySteps actually produced rather than
// assumed from step numbers, so adding or removing a prayer inside a
// decade moves the markers with it. A decade begins at its mystery step;
// the closing begins at the Hail Holy Queen after the last one.
function buildStageMap(steps) {
  const map = new Array(steps.length).fill(0)
  let stage = 0
  let lastMystery = -1

  steps.forEach((step, i) => {
    if (step.type === 'mystery') {
      stage = Math.min(stage + 1, 5)
      lastMystery = i
    }
    map[i] = stage
  })

  const closing = steps.findIndex(
    (step, i) => i > lastMystery && step.type === 'prayer' && step.prayer === 'hailHolyQueen'
  )
  const from = closing === -1 ? Math.max(steps.length - 2, 0) : closing
  for (let i = from; i < steps.length; i++) map[i] = 6

  return map
}

function Rosary() {
  const { t, lang } = useLang()
  const MYSTERIES = getMysteries(lang)
  const PRAYERS = getRosaryPrayers(lang)
  const todaysMysteries = getTodaysMysteries()

  const [selectedMystery, setSelectedMystery] = useState(null)
  const [steps, setSteps] = useState([])
  const [currentStep, setCurrentStep] = useState(0)
  const [finished, setFinished] = useState(false)
  const [prayerSaveFailed, setPrayerSaveFailed] = useState(false)
  const [routineResult, setRoutineResult] = useState(null)
  const finishAttempt = useRef(null)
  const [showGuide, setShowGuide] = useState(false)
  const [showDiagram, setShowDiagram] = useState(false)

  const praying = Boolean(selectedMystery) && !finished
  const scrollRef = useRef(null)
  const screenKey = showGuide ? 'guide' : !selectedMystery ? 'menu' : finished ? 'finished' : 'step:' + selectedMystery.name + ':' + currentStep

  function startRosary(mysteryName, atStep = 0) {
    const mysterySet = { name: mysteryName, ...MYSTERIES[mysteryName] }
    const rosarySteps = buildRosarySteps(mysterySet)
    setSelectedMystery(mysterySet)
    setSteps(rosarySteps)
    setCurrentStep(Math.min(Math.max(atStep, 0), rosarySteps.length - 1))
    setFinished(false)
    setPrayerSaveFailed(false)
    setRoutineResult(null)
    finishAttempt.current = null

    mysterySet.mysteries.forEach(mystery => {
      if (mystery.image) {
        const img = new Image()
        img.src = mystery.image
      }
    })
  }

  function handleNext() {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1)
    } else {
      // Completed, so there is nothing left to resume. The same explicit
      // finish records prayer and checks the selected Rosary practice.
      if (finishAttempt.current) return
      const attempt = {}
      finishAttempt.current = attempt
      clearSaved()
      setPrayerSaveFailed(!recordPrayerToday())
      setFinished(true)
      setRoutineResult('saving')
      void recordRosaryRoutineCompletion().catch(() => 'unavailable').then(result => {
        if (finishAttempt.current === attempt) setRoutineResult(result)
      })
    }
  }

  // Leaves the praying view but keeps the saved position. Being interrupted
  // partway through is the normal case, so Exit should not throw the rosary
  // away.
  function exitToMenu() {
    finishAttempt.current = null
    setRoutineResult(null)
    setSelectedMystery(null)
    setSteps([])
    setCurrentStep(0)
    setFinished(false)
    setShowGuide(false)
  }

  function startOver() {
    clearSaved()
    exitToMenu()
  }

  useEffect(() => {
    if (!selectedMystery || finished) return
    try {
      localStorage.setItem('rosary_mystery', selectedMystery.name)
      localStorage.setItem('rosary_step', String(currentStep))
    } catch {
      // Storage blocked. Resuming just will not be offered.
    }
  }, [selectedMystery, currentStep, finished])

  // The navbar belongs to the app shell, which has no idea a rosary is
  // under way: the session is state inside this page, not a route. A class
  // on <body> is the one channel both can see. It goes on only while
  // praying and comes off on exit, on completion and on unmount, so no
  // other section of Commune can ever be left without its navigation.
  useEffect(() => {
    if (!praying) return
    document.body.classList.add('rosary-immersive')
    return () => document.body.classList.remove('rosary-immersive')
  }, [praying])

  // Each step starts at its top. The step swaps inside the same scroll
  // container, so without this, scrolling down to see the whole of one
  // mystery's image leaves the next step already scrolled past its own
  // opening line.
  useLayoutEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = 0
  }, [screenKey])

  // Fired by NavBar when the Rosary tab is tapped while already on /rosary.
  useEffect(() => {
    window.addEventListener('rosary:reset', exitToMenu)
    return () => window.removeEventListener('rosary:reset', exitToMenu)
  }, [])

  function renderStep(step) {
    if (step.type === 'prayer') {
      const prayer = PRAYERS[step.prayer]
      const short = (prayer.text || '').length <= CENTER_MAX_CHARS
      return (
        <div className={`rosary-step${short ? ' is-centered' : ''}`}>
          <p className="rosary-step-label">{prayer.name}</p>
          <p className="rosary-step-text">{prayer.text}</p>
        </div>
      )
    }

    if (step.type === 'hailMary') {
      const prayer = PRAYERS.hailMary
      const short = (prayer.text || '').length <= CENTER_MAX_CHARS
      return (
        <div className={`rosary-step${short ? ' is-centered' : ''}`}>
          <p className="rosary-step-label">
            {step.total === 3
              ? `Hail Mary — for ${step.intention}`
              : `Hail Mary (10×)`
            }
          </p>
          <p className="rosary-step-text">{prayer.text}</p>
        </div>
      )
    }

    if (step.type === 'mystery') {
      return (
        <div className="rosary-step">
          <p className="rosary-step-eyebrow">
            {t('rosary.nthMystery', { ord: t(`rosary.ord.${step.decadeNum}`) })}
          </p>
          <p className="rosary-step-mystery-name">{step.mystery.name}</p>
          <p className="rosary-step-meditation">{step.mystery.meditation}</p>
          {step.mystery.scripture && (
            <p className="rosary-step-scripture">{step.mystery.scripture}</p>
          )}
          {step.mystery.image && (
            <div className="rosary-mystery-image-block">
              <img
                src={step.mystery.image}
                alt={step.mystery.name}
                className="rosary-mystery-image"
              />
              {step.mystery.imageCaption && (
                <p className="rosary-mystery-image-caption">{step.mystery.imageCaption}</p>
              )}
            </div>
          )}
        </div>
      )
    }
  }

  // Crucifix, then the five decades as beads on a thread. The thread
  // before a bead is drawn gold once that decade has been reached, so the
  // line fills in behind you the way the beads do.
  function renderBeads(stage) {
    return (
      <div className="rosary-beads" aria-hidden="true">
        <span className="rosary-bead-cross">
          <svg viewBox="0 0 16 16" width="15" height="15" fill="none"
               stroke="currentColor" strokeWidth="1.9" strokeLinecap="round">
            <line x1="8" y1="1.8" x2="8" y2="14.2" />
            <line x1="3.2" y1="5.8" x2="12.8" y2="5.8" />
          </svg>
        </span>
        {[1, 2, 3, 4, 5].map(n => {
          const done = stage > n || stage === 6
          const current = stage === n
          const state = done ? 'is-done' : current ? 'is-current' : 'is-todo'
          return (
            <span key={n} className="rosary-bead-pair">
              <span className={`rosary-bead-thread ${done || current ? 'is-lit' : ''}`} />
              <span className={`rosary-bead ${state}`} />
            </span>
          )
        })}
      </div>
    )
  }

  function stageLabel(stage) {
    if (stage === 0) return t('rosary.stage.opening')
    if (stage === 6) return t('rosary.stage.closing')
    return t(`rosary.stage.${stage}`)
  }

  // How to pray guide
  if (showGuide) {
    return (
      <div className="page rosary-page">
        <div className="page-header">
          <BackButton onClick={() => setShowGuide(false)} />
          <p className="readings-eyebrow">{t('rosary.title')}</p>
          <h1 className="rosary-title">{t('rosary.howToTitle')}</h1>
        </div>
        <div key={screenKey} ref={scrollRef} className="page-content">
          {/* The diagram is for anyone holding a rosary for the first
              time. It stays shut so that everyone else meets the
              instructions straight away. */}
          <button
            className="rosary-diagram-toggle"
            onClick={() => setShowDiagram(!showDiagram)}
            aria-expanded={showDiagram}
          >
            <span className="rosary-diagram-toggle-name">{t('rosary.diagram.toggle')}</span>
            <span className="rosary-diagram-toggle-chevron">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none"
                   stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
                   strokeLinejoin="round">
                <polyline points={showDiagram ? '5 15 12 8 19 15' : '5 9 12 16 19 9'} />
              </svg>
            </span>
          </button>

          {showDiagram && (
            <div className="rosary-diagram">
              <RosaryDiagram t={t} />
              <p className="rosary-diagram-caption">{t('rosary.diagram.caption')}</p>
            </div>
          )}

          {HOW_TO_SECTIONS.map(section => (
            <section key={section.key} className="rosary-guide-section">
              <div className="learn-head">
                <span className="learn-head-name">{t(section.key)}</span>
                <span className="learn-head-rule" />
              </div>
              <div className="rosary-guide-list">
                {section.steps.map(n => (
                  <div key={n} className="rosary-guide-item">
                    <div className="rosary-guide-step-num">{n}</div>
                    <div className="rosary-guide-step-body">
                      <p className="rosary-guide-step-title">{t(`rosary.how.${n}.title`)}</p>
                      <p className="rosary-guide-step-desc">{t(`rosary.how.${n}.desc`)}</p>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      </div>
    )
  }

  // Mystery selection
  if (!selectedMystery) {
    const resume = readSaved(MYSTERIES)
    const resumeTotal = resume
      ? buildRosarySteps({ name: resume.name, ...MYSTERIES[resume.name] }).length
      : 0

    // Today's set is already offered above in its own panel. Listing it
    // again under "Other mysteries" would make the same choice twice.
    const others = Object.keys(MYSTERIES).filter(name => name !== todaysMysteries.name)

    return (
      <div className="page rosary-page">
        <div className="page-header">
          <BackButton />
          <p className="readings-eyebrow">{t('rosary.title')}</p>
          <h1 className="rosary-title">{t('rosary.choose')}</h1>
        </div>

        <div key={screenKey} ref={scrollRef} className="page-content">
          {resume && (
            <button
              className="rosary-continue-btn"
              onClick={() => startRosary(resume.name, resume.step)}
            >
              <span className="rosary-continue-text">
                <span className="rosary-continue-label">{t('common.continue')}</span>
                <span className="rosary-continue-value">
                  {t('rosary.resumeValue', {
                    set: t(setLabelKey(resume.name)),
                    n: resume.step + 1,
                    total: resumeTotal,
                  })}
                </span>
              </span>
              <span className="rosary-continue-arrow">&rarr;</span>
            </button>
          )}

          <div className="rosary-today">
            <p className="rosary-today-label">{t('rosary.suggested')}</p>
            <p className="rosary-today-name">{t(setLabelKey(todaysMysteries.name))}</p>
            <p className="rosary-today-days">
              {t(`rosary.daysLong.${todaysMysteries.name.toLowerCase()}`)}
            </p>
            <button
              className="rosary-today-btn"
              onClick={() => startRosary(todaysMysteries.name)}
            >
              {`${t('rosary.begin')} →`}
            </button>
          </div>

          <div className="learn-head rosary-other-head">
            <span className="learn-head-name">{t('rosary.other')}</span>
            <span className="learn-head-rule" />
          </div>

          <div className="rosary-mystery-list">
            {others.map(name => (
              <button
                key={name}
                className="rosary-mystery-btn"
                onClick={() => startRosary(name)}
              >
                <span className="rosary-mystery-name">{t(setLabelKey(name))}</span>
                <span className="rosary-mystery-right">
                  <span className="rosary-mystery-days">
                    {t(`rosary.days.${name.toLowerCase()}`)}
                  </span>
                  <span className="rosary-mystery-chevron">
                    <svg viewBox="0 0 24 24" width="15" height="15" fill="none"
                         stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
                         strokeLinejoin="round">
                      <polyline points="9 5 16 12 9 19" />
                    </svg>
                  </span>
                </span>
              </button>
            ))}
          </div>

          <button className="rosary-guide-link" onClick={() => setShowGuide(true)}>
            <span className="rosary-guide-book">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none"
                   stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"
                   strokeLinejoin="round">
                <path d="M2 6s1.5-2 5-2 5 2 5 2v14s-1.5-1-5-1-5 1-5 1V6z" />
                <path d="M12 6s1.5-2 5-2 5 2 5 2v14s-1.5-1-5-1-5 1-5 1V6z" />
              </svg>
            </span>
            <span className="rosary-guide-link-name">{t('rosary.howToLink')}</span>
            <span className="rosary-guide-chevron">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none"
                   stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
                   strokeLinejoin="round">
                <polyline points="9 5 16 12 9 19" />
              </svg>
            </span>
          </button>
        </div>
      </div>
    )
  }

  // Finished
  if (finished) {
    return (
      <div className="page rosary-page">
        <div className="page-header">
          <BackButton onClick={() => setSelectedMystery(null)} />
          <p className="readings-eyebrow">{t('rosary.title')}</p>
          <h1 className="rosary-title">{t(setLabelKey(selectedMystery.name))}</h1>
        </div>

        <div key={screenKey} ref={scrollRef} className="page-content rosary-finished-content">
          <div className="rosary-finished">
            {/* An SVG rather than U+271D. macOS renders that character as a
                text glyph, iOS substitutes Apple Color Emoji and you get a
                sticker instead of the gold cross. No font, no substitution. */}
            <div className="rosary-finished-title" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="56" height="56" fill="none"
                   stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
                <line x1="12" y1="2" x2="12" y2="22" />
                <line x1="6" y1="8" x2="18" y2="8" />
              </svg>
            </div>
            <h2 className="rosary-finished-heading">{t('rosary.completeHeading')}</h2>
            <p className="rosary-finished-text">
              {t('rosary.completed', { set: t(setLabelKey(selectedMystery.name)) })}
            </p>
            <p className="rosary-finished-sub">{t('rosary.closing')}</p>
            {prayerSaveFailed && <p role="alert" className="walk-streak-note">{t('walk.rosarySaveError')}</p>}
            {routineResult === 'saving' && <p role="status" className="walk-streak-note">{t('routine.rosarySaving')}</p>}
            {routineResult === 'completed' && <p role="status" className="walk-streak-note">{t('routine.rosaryCompleted')}</p>}
            {routineResult === 'unavailable' && <p role="status" className="walk-streak-note">{t('routine.rosaryUnavailable')}</p>}
            <button className="rosary-restart-btn" onClick={startOver}>{t('rosary.back')}</button>
          </div>
        </div>
      </div>
    )
  }

  const step = steps[currentStep]
  const stage = buildStageMap(steps)[currentStep]

  return (
    <div className="page rosary-page rosary-session">
      <div className="page-header">
        <div className="rosary-header-row">
          <p className="readings-eyebrow">{t(setLabelKey(selectedMystery.name))}</p>
          <button className="rosary-exit-btn" onClick={exitToMenu}>{`✕ ${t('rosary.exit')}`}</button>
        </div>
        {renderBeads(stage)}
        <p className="rosary-stage-label">{stageLabel(stage)}</p>
      </div>

      <div key={screenKey} ref={scrollRef} className="page-content">
        {renderStep(step)}
      </div>

      <div className="rosary-next-container">
        <div className="rosary-btn-row">
          <p className="rosary-progress-text">
            {t('rosary.stepOf', { n: currentStep + 1, total: steps.length })}
          </p>
          <div className="rosary-btn-group">
            {currentStep > 0 && (
              <button className="rosary-prev-btn" onClick={() => setCurrentStep(currentStep - 1)}>
                {`← ${t('rosary.prev')}`}
              </button>
            )}
            <button className="rosary-next-btn" onClick={handleNext}>
              {currentStep < steps.length - 1
                ? `${t('rosary.next')} →`
                : `${t('rosary.complete')} ✝`}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Rosary

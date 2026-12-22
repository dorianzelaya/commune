import { useState, useLayoutEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import BackButton from '../components/BackButton'
import { getExamination } from '../data/examinationIndex'

// The prayer the opening reflection tells the reader to begin with. It
// already exists in the Prayers section; the examination links to it
// rather than printing a second copy that could drift from the first.
const HOLY_SPIRIT_PRAYER = 'prayer-to-the-holy-spirit'


const ACT_OF_CONTRITION = "O My God, I am heartily sorry for having offended you, and I detest all my sins, because of your just punishments, but most of all, because they offend you, my God, who are all good and deserving of all my love. I firmly resolve, with the help of your grace, to sin no more, and to avoid the near occasions of sin. Amen."
// The same prayer as prayers.es.js carries under act-of-contrition,
// so the examination and the prayer page never disagree.
const ACT_OF_CONTRITION_ES = "Dios mío, me arrepiento de todo corazón de todos mis pecados y los aborrezco, por el castigo que merecen, pero sobre todo porque te ofenden a ti, que eres todo bondad y digno de todo mi amor. Propongo firmemente, con el auxilio de tu gracia, no volver a pecar y evitar las ocasiones próximas de pecado. Amén."

// The numeral and the words it introduces. Both languages store them in
// one string, "I. ...", because that is how a decalogue is written out;
// the page needs them apart so the numerals can line up in a column of
// their own. The id is the same numeral and stands in if the prefix is
// ever dropped from the text.
function splitNumeral(text, id) {
  const m = /^([IVXLC]+)\.\s*(.*)$/s.exec((text || '').trim())
  if (m) return [m[1], m[2]]
  return [(id || '').toUpperCase(), text || '']
}

function ExaminationOfConscience() {
  const scrollRef = useRef(null)
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const location = useLocation()
  const EXAMINATION = getExamination(lang)

  // Coming back from the Holy Spirit prayer, the page reopens where it
  // was left: the commandment in ?open= and the offset in ?y=. Arriving
  // any other way finds neither and starts at the top, collapsed.
  const params = new URLSearchParams(location.search)
  const openParam = params.get('open')
  const [expanded, setExpanded] = useState(
    openParam != null && openParam !== '' ? Number(openParam) : null
  )

  useLayoutEffect(() => {
    const y = new URLSearchParams(location.search).get('y')
    const el = scrollRef.current
    const top = Number(y)
    if (el) el.scrollTop = Number.isFinite(top) ? Math.max(0, top) : 0
  }, [])

  function toggleExpanded(index) {
    setExpanded(expanded === index ? null : index)
  }

  // Out to the prayer, carrying the way back: which commandment was
  // open and how far down the page the reader had got.
  function openHolySpiritPrayer() {
    const el = scrollRef.current
    const back = '/examination?open=' + (expanded == null ? '' : expanded)
      + '&y=' + Math.round(el ? el.scrollTop : 0)
    navigate('/prayers', { state: { openPrayerId: HOLY_SPIRIT_PRAYER, returnTo: back } })
  }

  return (
    <div className="page">
      {/* The instruction has left the header. It is read once, at the
          start, and does not need to follow the reader down ten
          commandments from a bar fixed to the top of the screen. */}
      <div className="page-header">
        <BackButton />
        <p className="readings-eyebrow">{t('exam.eyebrow')}</p>
        <h1 className="examination-title">{t('exam.title')}</h1>
      </div>
      <div ref={scrollRef} className="page-content examination-page">
        {/* Three stages of one sitting, not three screens: the page
            runs straight through from the prayer before to the prayer
            after, and nothing here has to be completed to reach the
            next part. */}
        <section className="examination-stage">
          <h2 className="learn-head">
            <span className="learn-head-name">{t('exam.stage.preparation')}</span>
            <span className="learn-head-rule" aria-hidden="true" />
          </h2>
          <h3 className="examination-sub">{t('exam.invoke')}</h3>
          <p className="examination-intro-text">{t('exam.opening')}</p>
          <button
            type="button"
            className="examination-prayer-link"
            onClick={openHolySpiritPrayer}
          >
            <span className="examination-prayer-book" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none"
                   stroke="currentColor" strokeWidth="1.7"
                   strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 6.5S10 5 6.5 5H3v12.5h3.5c3.5 0 5.5 1.5 5.5 1.5s2-1.5 5.5-1.5H21V5h-3.5C14 5 12 6.5 12 6.5z" />
                <line x1="12" y1="6.5" x2="12" y2="19" />
              </svg>
            </span>
            <span className="examination-prayer-name">{t('exam.openPrayer')}</span>
            <span className="examination-prayer-chevron" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="14" height="14" fill="none"
                   stroke="currentColor" strokeWidth="1.8"
                   strokeLinecap="round" strokeLinejoin="round">
                <polyline points="9 18 15 12 9 6" />
              </svg>
            </span>
          </button>
        </section>

        <section className="examination-stage">
          <h2 className="learn-head">
            <span className="learn-head-name">{t('exam.stage.examination')}</span>
            <span className="learn-head-rule" aria-hidden="true" />
          </h2>
          <p className="examination-subtitle">{t('exam.instructions')}</p>

        <div className="examination-list">
          {EXAMINATION.map((item, index) => {
            const [numeral, words] = splitNumeral(item.commandment, item.id)
            const open = expanded === index
            return (
              <div
                key={item.id || index}
                className={'examination-item' + (open ? ' is-open' : '')}
              >
                <button
                  className="examination-commandment"
                  onClick={() => toggleExpanded(index)}
                  aria-expanded={open}
                >
                  <span className="examination-numeral">{numeral}.</span>
                  <span className="examination-words">{words}</span>
                  <span className="examination-chevron" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="16" height="16" fill="none"
                         stroke="currentColor" strokeWidth="1.8"
                         strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="6 9 12 15 18 9" />
                    </svg>
                  </span>
                </button>
                {open && (
                  /* In the flow, under its own commandment, behind one
                     gold rule: the questions belong to the line above
                     them and not to a panel of their own. */
                  <ul className="examination-questions">
                    {item.questions.map((q, qi) => (
                      <li key={qi} className="examination-question">{q}</li>
                    ))}
                  </ul>
                )}
              </div>
            )
          })}
        </div>

        </section>

        <section className="examination-stage examination-act">
          <h2 className="learn-head">
            <span className="learn-head-name">{t('exam.stage.contrition')}</span>
            <span className="learn-head-rule" aria-hidden="true" />
          </h2>
          <p className="examination-closing-text">{t('exam.closing')}</p>
          <h3 className="examination-sub">{t('exam.contrition')}</h3>
          <p className="examination-act-text">
            {lang === 'es' ? ACT_OF_CONTRITION_ES : ACT_OF_CONTRITION}
          </p>
        </section>
      </div>
    </div>
  )
}

export default ExaminationOfConscience

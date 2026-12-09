import { useState } from 'react'
import { useLang } from '../i18n/LanguageContext'
import BackButton from '../components/BackButton'
import { getExamination } from '../data/examinationIndex'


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
  const { t, lang } = useLang()
  const EXAMINATION = getExamination(lang)
  const [expanded, setExpanded] = useState(null)

  function toggleExpanded(index) {
    setExpanded(expanded === index ? null : index)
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
      <div className="page-content examination-page">
        <p className="examination-subtitle">{t('exam.instructions')}</p>
        <p className="examination-intro-text">{t('exam.opening')}</p>

        <h2 className="learn-head examination-head">
          <span className="learn-head-name">{t('exam.commandments')}</span>
          <span className="learn-head-rule" aria-hidden="true" />
        </h2>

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

        <p className="examination-closing-text">{t('exam.closing')}</p>

        <section className="examination-act">
          <h2 className="learn-head">
            <span className="learn-head-name">{t('exam.contrition')}</span>
            <span className="learn-head-rule" aria-hidden="true" />
          </h2>
          <p className="examination-act-text">
            {lang === 'es' ? ACT_OF_CONTRITION_ES : ACT_OF_CONTRITION}
          </p>
        </section>
      </div>
    </div>
  )
}

export default ExaminationOfConscience

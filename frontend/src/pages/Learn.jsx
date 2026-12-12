import { Fragment, useState, useEffect, useRef, useLayoutEffect } from 'react'
import { POPE_IMAGES } from '../data/popeImages'
import { POPE_SUMMARIES_EXTRA } from '../data/popeSummariesExtra'
import { POPE_PLACES_ES } from '../data/popePlacesEs'
import { POPE_SUMMARIES_ES } from '../data/popeSummariesEs'
import { POPE_SUMMARIES } from '../data/popeSummaries'
import { POPE_NOTES } from '../data/popeNotes'
import { motion } from 'framer-motion'
import { useLocation } from 'react-router-dom'
import { useNavigate } from 'react-router-dom'
import { useLang } from '../i18n/LanguageContext'
import BackButton from '../components/BackButton'
import { searchGlossary } from '../data/glossaryIndex'
import { getTopics } from '../data/learn'
import BIBLE_BOOKS from '../data/bible'

/**
 * The Scripture indexes: the parables, the teachings and the miracles.
 *
 * One job between them. Each is a set of themed lists of passages whose
 * rows open the reader, so they get one implementation, the index
 * variant of ParableList, rather than three that drift apart.
 *
 * Named rather than inferred. The popes and the dogmas render through
 * the same component and are not indexes of Scripture: they have no
 * Bible to open and no theme to come back to, so widening the test to
 * everything that shares the code would hand them a control they have
 * no use for.
 */
const SCRIPTURE_INDEXES = ['parables', 'teachings', 'miracles']

/**
 * The letter a term files under.
 *
 * Accents fold into their base letter, so "Ángel" belongs with the A's,
 * which is also where the Spanish collation has already sorted it. The
 * one exception is ñ: in Spanish that is a letter of its own and not an
 * n wearing a tilde, so it is pulled out before the folding happens.
 */
function initialOf(term) {
  const first = (term || '').trim().charAt(0).toUpperCase()
  if (first === '\u00d1') return '\u00d1'
  return first.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
}

const ALPHABET_EN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')
// Spanish keeps Ñ between N and O. It earns its place on the rail even
// in an edition that has no term under it: a reader looking for one
// should find the letter there and see that it is empty, rather than
// wonder whether the rail is broken.
const ALPHABET_ES = 'ABCDEFGHIJKLMN\u00d1OPQRSTUVWXYZ'.split('')

function alphabetFor(lang) {
  return lang === 'es' ? ALPHABET_ES : ALPHABET_EN
}

/**
 * The Learn section: what the faith is, rather than what today asks of you.
 *
 * Two kinds of thing live here. Reference, which you look something up in,
 * and topics, which you read. The glossary used to sit in Profile, where
 * settings live; this is where it belongs.
 *
 * Views are local state rather than routes, the same as Prayers and Seek,
 * so the whole section is one entry in the navigation.
 */
function Learn() {
  const { t, lang } = useLang()
  const navigate = useNavigate()
  const location = useLocation()
  // The open topic is in the URL so the reader's back link can return
  // here rather than to the index.
  const initialView = (() => {
    const q = new URLSearchParams(location.search)
    const pope = location.state?.openPope
    if (Number.isInteger(pope) && getTopics(lang).find(topic => topic.id === 'popes')
      ?.parables.some(group => group.items.some(entry => entry.num === pope))) return 'pope:' + pope
    // ?doc= reopens one teaching, so the reader's back button returns to
    // the dogma you were reading and not to the list it sits in.
    const doc = q.get('doc')
    if (doc) return 'doc:' + doc
    const t = q.get('topic')
    return t ? 'topic:' + t : null
  })()
  const [view, setView] = useState(initialView)
  // Coming back from a pope should land where you left, not at the top.
  const listState = useRef({ active: 0 })
  // One pending return, put here by the url the Bible sent us back
  // with. Not a memory of where you have been: nothing writes to it as
  // you browse, so the only theme it can ever hold is the one you were
  // reading when you opened a passage, and it is dropped the moment you
  // step back out to Learn. Entering a section any other way finds it
  // empty and starts at the first theme.
  //
  // Keyed by topic, because the three indexes are three separate places
  // and returning from a miracle should not land you in a parable.
  //
  // A ref of its own rather than a field on listState, which belongs to
  // the popes: those restore on different rules and sharing the slot
  // would let one overwrite the other's place.
  const themeMem = useRef((() => {
    const q = new URLSearchParams(location.search)
    const c = q.get('c')
    const t = q.get('topic')
    return c != null && t ? { [t]: Number(c) || 0 } : {}
  })())
  // Back from a pope returns to wherever he was opened from.
  const popeFrom = useRef('topic:popes')
  // Where each view was scrolled to, so leaving and coming back lands there.
  // Coming back from the reader carries ?at=<entry>, which seeds the
  // same anchor the in-page navigation uses.
  const scrollMem = useRef((() => {
    const y = new URLSearchParams(location.search).get('y')
    // Under the view the url actually opens, which is the dogma itself
    // when ?doc= is present and the index otherwise. Filing a dogma's
    // offset under the index would have scrolled the list of
    // categories to wherever that one dogma had been read to.
    return initialView && y ? { [initialView]: [Number(y), 0] } : {}
  })())

  // Returning from the reader restores the exact offset the page was at,
  // carried in the url as ?y=. Before paint, otherwise the page draws at
  // the top and then jumps. An entry index was not enough: you tap Read
  // the passage from the bottom of an entry, and landing with that entry
  // centred is not where you were.
  useLayoutEffect(() => {
    const y = new URLSearchParams(location.search).get('y')
    if (!y) return
    const el = document.querySelector('.page-content')
    if (el) el.scrollTop = Number(y)
  }, [])
  // Fetch the timeline artwork once on arrival so opening the topic does
  // not stutter while each picture is requested.
  const warmImages = useRef(false)
  useEffect(() => {
    if (warmImages.current) return
    warmImages.current = true
    // Every topic built as a timeline, not just the Church one, so the
    // life of Jesus is warmed on arrival as well. The service worker
    // keeps them, so this only costs anything the first time.
    getTopics(lang).forEach(t => (t.events || []).forEach(e => {
      if (e.img) { const i = new Image(); i.src = e.img }
    }))
  }, [lang])
  // Stepping back out to the Learn index spends whatever the Bible left
  // behind, the theme and the offset together: they are one return trip
  // and they expire at the same moment. Without this, opening a passage
  // and then going out to Learn would still reopen the section on that
  // theme, at that offset, which is the stale state the reader has just
  // walked away from. Leaving Learn by any other route unmounts it and
  // takes both refs with it.
  //
  // Only the Scripture indexes. The timeline and the popes keep their
  // own places by their own rules, and neither is being changed here.
  function dropPendingReturn() {
    themeMem.current = {}
    for (const id of SCRIPTURE_INDEXES) delete scrollMem.current['topic:' + id]
    // Dogmas keeps more of a visit than the indexes do: which category
    // is open, what was typed in the search, how far down the list and
    // how far into the dogma you had read. All of it belongs to the
    // visit, so all of it goes at the same moment.
    listState.current.open = null
    listState.current.openTopic = null
    listState.current.query = ''
    listState.current.queryTopic = null
    // The papacy keeps a period, a direction, a search and a place in
    // the line. Like the rest, they belong to the visit.
    listState.current.active = 0
    listState.current.newestFirst = true
    delete scrollMem.current['topic:popes']
    delete scrollMem.current['topic:doctrine']
    for (const k of Object.keys(scrollMem.current)) {
      if (k.startsWith('doc:')) delete scrollMem.current[k]
    }
  }
  function goFrom(current, next) {
    const el = document.querySelector('.page-content')
    scrollMem.current[current] = [el ? el.scrollTop : 0, window.scrollY || 0]
    setView(next)
  }
  useLayoutEffect(() => {
    const saved = scrollMem.current[view]
    if (!saved) return
    let cancelled = false
    const put = () => {
      if (cancelled) return
      if (saved.anchor != null) {
        const el = document.querySelector('[data-entry="' + saved.anchor + '"]')
        if (el) el.scrollIntoView({ block: 'center' })
        return
      }
      const [top, win] = saved
      const el = document.querySelector('.page-content')
      if (el && top) el.scrollTop = top
      if (win) window.scrollTo(0, win)
    }
    // Retries are only there to beat images loading underneath. The moment
    // the reader touches the screen they stop, or they yank the page back
    // from wherever that person just scrolled to.
    const stop = () => { cancelled = true }
    const opts = { passive: true, capture: true }
    window.addEventListener('wheel', stop, opts)
    window.addEventListener('touchstart', stop, opts)
    window.addEventListener('keydown', stop, true)
    put()
    const r = requestAnimationFrame(put)
    const t1 = setTimeout(put, 90)
    const t2 = setTimeout(put, 300)
    const t3 = setTimeout(() => { put(); stop() }, 700)
    return () => {
      cancelled = true
      cancelAnimationFrame(r); clearTimeout(t1); clearTimeout(t2); clearTimeout(t3)
      window.removeEventListener('wheel', stop, opts)
      window.removeEventListener('touchstart', stop, opts)
      window.removeEventListener('keydown', stop, true)
    }
  }, [view])
  const [query, setQuery] = useState('')

  const topics = getTopics(lang)
  const topic = view && view.startsWith('topic:')
    ? topics.find(x => x.id === view.slice(6))
    : null

  // A new view starts at the top, unless something already knows where
  // this one belongs: an in-page return, or ?at= coming back from the
  // reader. Resetting those to zero first is what made the page flash at
  // the top and then slide down to the saved position.
  useEffect(() => {
    if (scrollMem.current[view]) return
    const el = document.querySelector('.page-content')
    if (el) el.scrollTop = 0
  }, [view])

  // ---------- Glossary ----------
  // ---------- One teaching ----------
  if (view && view.startsWith('doc:')) {
    const id = view.slice(4)
    const all = (topics.find(x => x.id === 'doctrine')?.parables || [])
      .flatMap(g => g.items.map(i => ({ ...i, article: g.kind })))
    const d = all.find(x => x.id === id)
    const L = (en, es) => (lang === 'es' ? es : en)
    if (!d) return null
    function openScripture() {
      if (!d.scripture) return
      // The reference carries the range, so "Philippians 2:6-7" lights up
      // both verses instead of landing on 6 alone.
      const m = /(\d+):(\d+)(?:-(\d+))?/.exec(d.scripture.ref) || []
      const ch = m[1] ? parseInt(m[1], 10) : d.scripture.chapter
      const start = m[2] ? parseInt(m[2], 10) : d.scripture.verse
      const end = m[3] ? parseInt(m[3], 10) : start
      navigate('/bible', {
        state: {
          preview: {
            slug: d.scripture.slug,
            chapter: ch,
            verse: start,
            verseEnd: end,
            land: true,
            testament: testamentFor(d.scripture.slug),
          },
          // The offset too, so coming back lands on the line you
          // were reading rather than at the top of the dogma.
          returnTo: '/learn?topic=doctrine&doc=' + d.id
            + '&y=' + Math.round(document.querySelector('.page-content')?.scrollTop || 0),
        },
      })
    }
    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={() => setView('topic:doctrine')} />
          <p className="readings-eyebrow">{d.article}</p>
          <h1 className="struggle-category-title">{d.title}</h1>
        </div>
        <div className="page-content doctrine-page">
          {/* What the Church holds comes first, before the picture of
              it. The painting illustrates the dogma; it is not the
              thing being taught, and leading with it pushed the one
              paragraph that matters below the fold. */}
          <p className="doctrine-label">{L('The dogma', 'El dogma')}</p>
          <p className="doctrine-statement">{d.statement}</p>

          {d.img ? (
            <figure className="doctrine-plate">
              {/* The frame is fitted to the picture rather than to the
                  column: these are mostly portrait paintings, and a
                  full-width box left them stranded in empty space. */}
              <span className="doctrine-plate-frame">
                <img src={d.img} alt="" decoding="async" loading="lazy" />
              </span>
              {d.caption
                ? <figcaption className="doctrine-plate-caption">{d.caption}</figcaption>
                : null}
            </figure>
          ) : null}

          {d.when || d.where ? (
            <section className="doctrine-section">
              <h2 className="learn-head">
                <span className="learn-head-name">
                  {L('Historical definition', 'Definición histórica')}
                </span>
                <span className="learn-head-rule" aria-hidden="true" />
              </h2>
              <dl className="doctrine-facts">
                {d.when ? (
                  <div className="doctrine-fact">
                    <dt>{L('Defined in', 'Definido en')}</dt>
                    <dd>{d.when}</dd>
                  </div>
                ) : null}
                {d.where ? (
                  <div className="doctrine-fact">
                    <dt>{L('Defined by', 'Definido por')}</dt>
                    <dd>{d.where}</dd>
                  </div>
                ) : null}
              </dl>
            </section>
          ) : null}

          {d.scripture ? (
            <section className="doctrine-section">
              <h2 className="learn-head">
                <span className="learn-head-name">{L('Scripture', 'Escritura')}</span>
                <span className="learn-head-rule" aria-hidden="true" />
              </h2>
              <button type="button" className="doctrine-ref" onClick={openScripture}>
                <span className="doctrine-ref-book" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="17" height="17" fill="none"
                       stroke="currentColor" strokeWidth="1.7"
                       strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 6.5S10 5 6.5 5H3v12.5h3.5c3.5 0 5.5 1.5 5.5 1.5s2-1.5 5.5-1.5H21V5h-3.5C14 5 12 6.5 12 6.5z" />
                    <line x1="12" y1="6.5" x2="12" y2="19" />
                  </svg>
                </span>
                <span className="doctrine-ref-text">{d.scripture.ref}</span>
                <span className="doctrine-ref-chevron" aria-hidden="true">
                  <svg viewBox="0 0 24 24" width="15" height="15" fill="none"
                       stroke="currentColor" strokeWidth="1.8"
                       strokeLinecap="round" strokeLinejoin="round">
                    <polyline points="9 18 15 12 9 6" />
                  </svg>
                </span>
              </button>
            </section>
          ) : null}
        </div>
      </div>
    )
  }

  // ---------- One pope ----------
  if (view && view.startsWith('pope:')) {
    const num = parseInt(view.slice(5), 10)
    const all = (topics.find(x => x.id === 'popes')?.parables || [])
      .flatMap(g => g.items.map(i => ({ ...i, era: g.kind })))
    const idx = all.findIndex(x => x.num === num)
    const pope = idx >= 0 ? all[idx] : null
    const L = (en, es) => (lang === 'es' ? es : en)
    const entry = pope ? POPE_NOTES[pope.key] : null
    const note = entry ? (entry[lang] || entry.en) : ''
    const summary = (lang === 'es' && POPE_SUMMARIES_ES[pope.num]) ||
      POPE_SUMMARIES[pope.num] || POPE_SUMMARIES_EXTRA[pope.num] || ''
    const reign = (() => {
      const m = /(\d{1,4})\D+(\d{1,4})?/.exec(pope.ref || '')
      if (!m) return null
      return [parseInt(m[1], 10), m[2] ? parseInt(m[2], 10) : new Date().getFullYear()]
    })()
    const during = reign
      ? ((topics.find(x => x.id === 'timeline') || {}).events || [])
          .filter(e => e.year >= reign[0] && e.year <= reign[1])
      : []
    // the note leads the paragraph rather than sitting above it as its own line
    const body = [note, summary].filter(Boolean).join(' ')
    const span = (() => {
      const m = /(\d{1,4})\D+(\d{1,4})?/.exec(pope.ref || '')
      if (!m) return ''
      const from = parseInt(m[1], 10)
      const to = m[2] ? parseInt(m[2], 10) : new Date().getFullYear()
      const years = to - from
      if (years < 1) return L('under a year', 'menos de un año')
      return years === 1 ? L('1 year', '1 año') : `${years} ${L('years', 'años')}`
    })()
    // "249th pope". English needs the suffix; Spanish sets the number
    // after the noun and takes none.
    const ordinal = (() => {
      const n = pope.num
      if (lang === 'es') return `${n}.º papa`
      const t2 = n % 100, t1 = n % 10
      const suf = t2 >= 11 && t2 <= 13 ? 'th'
        : t1 === 1 ? 'st' : t1 === 2 ? 'nd' : t1 === 3 ? 'rd' : 'th'
      return `${n}${suf} pope`
    })()
    // One field holds the birth date and the birthplace run together,
    // as "31 October 1705 Sant' Arcangelo di Romagna, Papal States".
    // Split only when it really does open with a date, so the many
    // early popes whose field is a place alone keep it whole.
    const placeText = (lang === 'es' && POPE_PLACES_ES[pope.num]) || pope.place || ''
    const bornParts = (() => {
      const m = /^(\d{1,2}\s+\S+\s+\d{3,4})\s+(.+)$/.exec(placeText.trim())
      return m ? [m[1], m[2]] : [null, placeText.trim() || null]
    })()
    const hasDetails = !!(pope.born || bornParts[0] || bornParts[1] || pope.feast || pope.saint)
    if (!pope) return null
    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={() => location.state?.openPope ? navigate(-1) : setView(popeFrom.current)} />
          <p className="readings-eyebrow">{pope.era}</p>
          <h1 className="struggle-category-title">{pope.title}</h1>
        </div>
        <div className="page-content pope-page">
          {/* Framed to the portrait rather than cropped to a disc: most
              of these are paintings in their own proportions, and a
              circle took a bite out of every one of them. */}
          {POPE_IMAGES[pope.num] ? (
            <figure className="pope-plate">
              <span className="pope-plate-frame">
                <img src={POPE_IMAGES[pope.num]} alt="" loading="lazy" decoding="async" />
              </span>
            </figure>
          ) : null}
          {pope.ref ? <p className="pope-dates">{pope.ref}</p> : null}
          {ordinal || span ? (
            <p className="pope-standing">
              {[ordinal, span].filter(Boolean).join(' · ')}
            </p>
          ) : null}

          {hasDetails ? (
            <section className="pope-section">
              <h2 className="learn-head">
                <span className="learn-head-name">{t('learn.biographicalDetails')}</span>
                <span className="learn-head-rule" aria-hidden="true" />
              </h2>
              <dl className="pope-facts">
                {pope.born ? (
                  <div className="pope-fact">
                    <dt>{L('Birth name', 'Nombre de pila')}</dt>
                    <dd>{pope.born}</dd>
                  </div>
                ) : null}
                {bornParts[0] || bornParts[1] ? (
                  <div className="pope-fact">
                    <dt>{L('Born', 'Nacimiento')}</dt>
                    <dd>
                      {bornParts[0] ? <span className="pope-fact-line">{bornParts[0]}</span> : null}
                      {bornParts[1] ? <span className="pope-fact-line">{bornParts[1]}</span> : null}
                    </dd>
                  </div>
                ) : null}
                {pope.feast ? (
                  <div className="pope-fact">
                    <dt>{L('Feast day', 'Fiesta')}</dt>
                    <dd><span className="pope-fact-line">{pope.feast}</span></dd>
                  </div>
                ) : null}
                {pope.saint ? (
                  <div className="pope-fact">
                    <dt>{L('Honoured as', 'Veneración')}</dt>
                    <dd><span className="pope-fact-line">{L('Saint', 'Santo')}</span></dd>
                  </div>
                ) : null}
              </dl>
            </section>
          ) : null}
          {during.length > 0 ? (
            <div className="pope-during">
              <h2 className="pope-during-heading">
                {L('During his reign', 'Durante su pontificado')}
              </h2>
              {during.map(e => (
                <button
                  type="button"
                  className="parable-row"
                  key={e.label + e.title}
                  onClick={() => setView('topic:timeline')}
                >
                  <span className="parable-name">{e.title}</span>
                  <span className="parable-ref">{e.label}</span>
                </button>
              ))}
            </div>
          ) : null}
          {/* Only when there is something to print. For much of the
              first three centuries there is nothing but a name and an
              approximate decade, and an empty heading would suggest
              otherwise. */}
          {body ? (
            <section className="pope-section">
              <h2 className="learn-head">
                <span className="learn-head-name">{t('learn.biography')}</span>
                <span className="learn-head-rule" aria-hidden="true" />
              </h2>
              <p className="pope-bio">{body}</p>
              {POPE_SUMMARIES[pope.num] ? (
                <p className="pope-source">
                  {L('Catholic Encyclopedia, 1913', 'Enciclopedia Católica, 1913')}
                </p>
              ) : null}
            </section>
          ) : null}
          {/* `all` is the line in its own order, never the directory's.
              Reading the papacy newest first does not make Pius VI the
              predecessor of Clement XIV. Peter has no predecessor and
              the reigning pope no successor, so each side stands empty
              rather than wrapping round. */}
          <nav className="pope-nav">
            {idx > 0 ? (
              <button
                type="button"
                className="pope-nav-link is-prev"
                onClick={() => setView('pope:' + all[idx - 1].num)}
              >
                <span className="pope-nav-label">{t('learn.predecessor')}</span>
                <span className="pope-nav-name">
                  <span className="pope-nav-arrow" aria-hidden="true">{'\u2190'}</span>
                  {all[idx - 1].title}
                </span>
              </button>
            ) : <span />}
            {idx >= 0 && idx < all.length - 1 ? (
              <button
                type="button"
                className="pope-nav-link is-next"
                onClick={() => setView('pope:' + all[idx + 1].num)}
              >
                <span className="pope-nav-label">{t('learn.successor')}</span>
                <span className="pope-nav-name">
                  {all[idx + 1].title}
                  <span className="pope-nav-arrow" aria-hidden="true">{'\u2192'}</span>
                </span>
              </button>
            ) : <span />}
          </nav>
        </div>
      </div>
    )
  }

  if (view === 'glossary') {
    const results = searchGlossary(query, lang)
    const searching = query.trim().length > 0
    // Terms gathered under their initial. The list arrives sorted by
    // the displayed language already, so this only has to notice where
    // one letter stops and the next begins.
    const letters = []
    if (!searching) {
      for (const entry of results) {
        const k = initialOf(entry.term)
        const last = letters[letters.length - 1]
        if (last && last.letter === k) last.entries.push(entry)
        else letters.push({ letter: k, entries: [entry] })
      }
    }
    const present = new Set(letters.map(l => l.letter))
    return (
      <div className="page">
        <div className="page-header">
          <BackButton onClick={() => { setView(null); setQuery('') }} />
          <p className="readings-eyebrow">{t('learn.eyebrow')}</p>
          <h1 className="struggle-category-title">{t('profile.glossary')}</h1>
        </div>
        <div className="page-content glossary-page">
          <div className="learn-find">
            <div className="learn-search">
              <span className="learn-search-glass" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="17" height="17" fill="none"
                     stroke="currentColor" strokeWidth="1.8"
                     strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="11" cy="11" r="7" />
                  <line x1="16.5" y1="16.5" x2="21" y2="21" />
                </svg>
              </span>
              <input
                className="parable-search learn-search-input"
                type="search"
                value={query}
                onChange={e => setQuery(e.target.value)}
                placeholder={t('learn.searchTerms')}
                aria-label={t('learn.searchTerms')}
                autoComplete="off"
                autoCorrect="off"
                spellCheck={false}
              />
            </div>
          </div>
          {results.length === 0 ? (
            <p className="profile-empty-text">{t('profile.noTerms', { query })}</p>
          ) : searching ? (
            /* A search is already an answer to "where is it": the
               letters would be rail for a list that no longer runs
               A to Z. */
            <div className="glossary-list">
              {results.map(entry => (
                <div key={entry.term} className="glossary-entry">
                  <p className="glossary-term">{entry.term}</p>
                  <p className="glossary-def">{entry.definition}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="glossary-list">
              {letters.map(group => (
                <section
                  className="glossary-letter-group"
                  key={group.letter}
                  id={'letter-' + group.letter}
                >
                  <h2 className="glossary-letter">
                    <span className="glossary-letter-mark">{group.letter}</span>
                    <span className="glossary-letter-rule" aria-hidden="true" />
                  </h2>
                  {group.entries.map(entry => (
                    <div key={entry.term} className="glossary-entry">
                      <p className="glossary-term">{entry.term}</p>
                      <p className="glossary-def">{entry.definition}</p>
                    </div>
                  ))}
                </section>
              ))}
            </div>
          )}
        </div>
        {!searching && results.length > 0 && (
          <GlossaryIndex alphabet={alphabetFor(lang)} present={present} />
        )}
      </div>
    )
  }

  // ---------- A topic ----------
  if (topic) {
    // A timeline that declares chapters gets the chaptered treatment;
    // one that does not renders exactly as it did before.
    const chaptered = topic.kind === 'timeline' && (topic.chapters || []).length > 0
    const chapterAt = {}
    if (chaptered) for (const c of topic.chapters) chapterAt[c.at] = c

    // Scroll the chapter under the sticky contents bar rather than under
    // the top of the scroller, or the heading lands behind it. Measured
    // from the bar itself, so changing its height cannot put this out.
    const goToChapter = at => {
      // After the next paint, because the list is still open in the DOM
      // at the moment the chapter is tapped. Measuring then gave the
      // open height and the scroll overshot by the length of the list.
      requestAnimationFrame(() => {
        const box = document.querySelector('.page-content')
        const head = document.getElementById('chapter-' + at)
        if (!box || !head) return
        // Both sheets of chrome, not just one. The header is absolute
        // and the bar sticks underneath it, so a heading has to clear
        // the two of them or it lands behind the title. The header
        // publishes its own measured height; the bar's is the toggle
        // plus its hairline, measured rather than assumed because a
        // translated label can wrap it onto a second line.
        const page = document.querySelector('.page')
        const headerH = parseFloat(
          page ? getComputedStyle(page).getPropertyValue('--header-h') : ''
        ) || 96
        const tog = document.querySelector('.timeline-contents-toggle')
        const clear = headerH
          + (tog ? tog.getBoundingClientRect().height : 44) + 1 + 14
        const top = head.getBoundingClientRect().top
          - box.getBoundingClientRect().top + box.scrollTop - clear
        // A jump, not a glide. The last chapter is twelve thousand
        // pixels down; animating that takes seconds and throws the
        // whole life of Christ past the reader on the way. Landing
        // there is also what a table of contents is for, and it costs
        // nothing under reduced motion because there is no motion.
        box.scrollTo({ top: Math.max(0, top), behavior: 'auto' })
      })
    }

    return (
      <div className="page">
        <div className={'page-header' + (chaptered ? ' timeline-header' : '')}>
          <BackButton onClick={() => { dropPendingReturn(); setView(null) }} />
          <p className="readings-eyebrow">{t('learn.eyebrow')}</p>
          <h1 className="struggle-category-title">{topic.title}</h1>
        </div>
        <div className="page-content">
          {topic.kind === 'parables' ? (
            <ParableList
              key={topic.id}
              groups={topic.parables}
              topicId={topic.id}
              searchable={topic.searchable}
              accordion={topic.accordion}
              initialOpen={listState.current.openTopic === topic.id ? listState.current.open : null}
              onOpenChange={v => { listState.current.openTopic = topic.id; listState.current.open = v }}
              allLabel={topic.id === 'popes' ? (lang === 'es' ? 'Todos' : 'All') : undefined}
              onPick={topic.id === 'popes'
                ? (item => {
                    popeFrom.current = 'topic:popes'
                    goFrom('topic:popes', 'pope:' + item.num)
                  })
                : topic.id === 'doctrine'
                ? (item => goFrom('topic:doctrine', 'doc:' + item.id))
                : undefined}
              variant={SCRIPTURE_INDEXES.includes(topic.id)
                ? 'index'
                : topic.id === 'doctrine'
                ? 'reference'
                : topic.id === 'popes'
                ? 'directory'
                : undefined}
              browseLabel={SCRIPTURE_INDEXES.includes(topic.id)
                ? t('learn.browseByTheme')
                : topic.id === 'popes'
                ? t('learn.browseByPeriod')
                : undefined}
              searchLabel={topic.id === 'doctrine'
                ? t('learn.searchDogmas')
                : topic.id === 'popes'
                ? t('learn.searchPopes')
                : undefined}
              sortLabels={topic.id === 'popes' ? {
                count: t('learn.popeCount'),
                newest: t('learn.newestFirst'),
                oldest: t('learn.oldestFirst'),
              } : undefined}
              // Which end the line is read from survives the trip into
              // one pope, the same as the period and the search do.
              initialNewestFirst={topic.id === 'popes'
                ? listState.current.newestFirst !== false
                : undefined}
              onSortChange={topic.id === 'popes'
                ? (v => { listState.current.newestFirst = v })
                : undefined}
              // The dogmas keep their search across the trip into one
              // of them, the way they keep the open category. Only the
              // dogmas: the popes are searchable through this same
              // component and are not being changed here.
              initialQuery={(topic.id === 'doctrine' || topic.id === 'popes')
                && listState.current.queryTopic === topic.id
                ? (listState.current.query || '')
                : ''}
              onQueryChange={topic.id === 'doctrine' || topic.id === 'popes'
                ? (v => { listState.current.queryTopic = topic.id; listState.current.query = v })
                : undefined}
              initialActive={topic.id === 'popes'
                ? listState.current.active
                : SCRIPTURE_INDEXES.includes(topic.id)
                ? (themeMem.current[topic.id] || 0)
                : 0}
              // The indexes record nothing as you browse. Choosing a
              // theme used to write it to themeMem, which made the
              // choice outlive the visit: step out to Learn, come back,
              // and the section opened on wherever you had been rather
              // than at its first theme. The only thing that should
              // bring you back to a theme is the trip to the Bible, and
              // that carries the theme itself, in ?c=.
              onActiveChange={topic.id === 'popes'
                ? (i => { listState.current.active = i; scrollMem.current['topic:popes'] = null })
                : undefined}
            />
          ) : topic.kind === 'timeline' ? (
            <>
              {/* Outside the timeline, so the rail begins at the first
                  marker instead of running up behind this bar. */}
              {chaptered && (
                <Contents
                  chapters={topic.chapters}
                  label={t('learn.contents')}
                  onPick={goToChapter}
                />
              )}
            <div className={'timeline' + (chaptered ? ' timeline-life' : '')}>
              {topic.events.map((event, ei) => (
                <Fragment key={event.label + event.title}>
                {/* A sibling of the entries rather than the first thing
                    inside one, so the entry keeps its own spacing and
                    the marker stays level with the title however many
                    lines a translated chapter name runs to. */}
                {chapterAt[ei] && (
                  <h2
                    className="timeline-chapter"
                    id={'chapter-' + chapterAt[ei].at}
                  >
                    <span className="timeline-chapter-num">
                      {chapterAt[ei].numeral}
                    </span>
                    <span className="timeline-chapter-name">
                      {chapterAt[ei].title}
                    </span>
                    <span className="timeline-chapter-rule" aria-hidden="true" />
                  </h2>
                )}
                <div className="timeline-entry" data-entry={ei}>
                  <span className="timeline-node" aria-hidden="true" />
                  {/* A dated timeline keeps its date above the title
                      even under chapters: on the life of Jesus this
                      field holds a chapter-and-verse and belongs on
                      the button that opens the reader, but here it is
                      the year, and a year with nothing above it is
                      the one thing a history cannot do without. */}
                  {(!chaptered || topic.datedLabels) && (
                    <span className="timeline-year">{event.label}</span>
                  )}
                  {/* Under a chapter the event is a level down; without
                      chapters it is the first heading after the page
                      title, so the level moves with the structure. */}
                  {chaptered
                    ? <h3 className="timeline-title">{event.title}</h3>
                    : <h2 className="timeline-title">{event.title}</h2>}
                  <p className="timeline-body">{event.body}</p>
                  {(() => {
                    const all = ((topics.find(x => x.id === 'popes') || {}).parables || [])
                      .flatMap(g => g.items)
                    const who = all.find(pp => {
                      const m = /(\d{1,4})\D+(\d{1,4})?/.exec(pp.ref || '')
                      if (!m) return false
                      const a = parseInt(m[1], 10)
                      const b = m[2] ? parseInt(m[2], 10) : new Date().getFullYear()
                      return event.year >= a && event.year <= b
                    })
                    return who && topic.id === 'timeline' ? (
                      <button
                        type="button"
                        className="timeline-pope"
                        onClick={() => {
                          popeFrom.current = 'topic:timeline'
                          scrollMem.current['topic:timeline'] = { anchor: ei }
                          setView('pope:' + who.num)
                        }}
                      >
                        {(lang === 'es' ? 'Papa: ' : 'Pope: ') + who.title}
                      </button>
                    ) : null
                  })()}
                  {event.scripture ? (
                    <button
                      type="button"
                      className={chaptered ? 'timeline-ref' : 'timeline-read'}
                      onClick={() => {
                        // The entry index rides along in the URL so the
                        // reader's back button returns to this entry and
                        // not to the top of the timeline.
                        navigate('/bible', {
                          state: {
                            preview: {
                              slug: event.scripture.slug,
                              chapter: event.scripture.chapter,
                              verse: event.scripture.verse,
                              verseEnd: event.scripture.verseEnd,
                              land: true,
                              testament: testamentFor(event.scripture.slug),
                            },
                            returnTo: '/learn?topic=' + topic.id + '&y=' +
                              Math.round(document.querySelector('.page-content')?.scrollTop || 0),
                          },
                        })
                      }}
                    >
                      {/* One tappable thing where there used to be two:
                          the reference, which the filled box above used
                          to print, and the action, which said the same
                          in words. The citation is the label now. */}
                      {chaptered ? (
                        <>
                          <svg className="timeline-ref-book" viewBox="0 0 24 24"
                               width="15" height="15" fill="none"
                               stroke="currentColor" strokeWidth="1.6"
                               strokeLinecap="round" strokeLinejoin="round"
                               aria-hidden="true">
                            <path d="M12 6.5C10.5 5 8.5 4.5 3 4.5v13c5.5 0 7.5.5 9 2 1.5-1.5 3.5-2 9-2v-13c-5.5 0-7.5.5-9 2Z" />
                            <path d="M12 6.5v13" />
                          </svg>
                          <span className="timeline-ref-label">{event.label}</span>
                          <svg className="timeline-ref-chevron" viewBox="0 0 24 24"
                               width="14" height="14" fill="none"
                               stroke="currentColor" strokeWidth="2"
                               strokeLinecap="round" strokeLinejoin="round"
                               aria-hidden="true">
                            <path d="M9 18l6-6-6-6" />
                          </svg>
                        </>
                      ) : (
                        <>
                          <span>{lang === 'es' ? 'Leer el pasaje' : 'Read the passage'}</span>
                          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <path d="M9 18l6-6-6-6" />
                          </svg>
                        </>
                      )}
                    </button>
                  ) : null}
                  {event.img ? (
                    <figure className="timeline-figure">
                      <img className="timeline-img" width={event.imgW || undefined} height={event.imgH || undefined} src={event.img} alt="" decoding="async" />
                      {event.caption ? <figcaption className="timeline-caption">{event.caption}</figcaption> : null}
                    </figure>
                  ) : null}
                </div>
                </Fragment>
              ))}
            </div>
            </>
          ) : (
            topic.sections.map(section => (
              <div className="learn-block" key={section.heading}>
                <h2 className="learn-block-heading">{section.heading}</h2>
                {/* The colours the season is kept in, named as well as
                    shown: a swatch alone asks the reader to know the
                    scheme already, and these are the real liturgical
                    colours, not whichever one the app is wearing. */}
                {section.colours.length > 0 ? (
                  <p className="learn-colours">
                    {section.colours.map(c => (
                      <span className="learn-colour" key={c}>
                        <span
                          className={'learn-colour-dot is-' + c}
                          aria-hidden="true"
                        />
                        <span className="learn-colour-name">
                          {t('learn.colour.' + c)}
                        </span>
                      </span>
                    ))}
                  </p>
                ) : null}
                <p className="learn-block-body">{section.body}</p>
              </div>
            ))
          )}
        </div>
      </div>
    )
  }

  // ---------- Index ----------
  // Short labels for the four links beside the painting, by topic id.
  // Everything else about those topics -- their titles, their content,
  // where they go -- is untouched; this is only how they are named in a
  // column under one heading that already says Jesus Christ.
  const gospelLabel = {
    'life-of-jesus': t('learn.jesus.life'),
    parables: t('learn.jesus.parables'),
    teachings: t('learn.jesus.teachings'),
    miracles: t('learn.jesus.miracles'),
  }
  const gospels = ordered(topics, 'topics',
    ['life-of-jesus', 'parables', 'teachings', 'miracles'])
  const church = ordered(topics, 'history', ['doctrine', 'timeline', 'popes'])
  const liturgical = topics.find(x => x.group === 'reference')

  return (
    <div className="page">
      <div className="page-header learn-header">
        <BackButton />
        <p className="readings-eyebrow">{t('learn.eyebrow')}</p>
        <h1 className="struggle-category-title">{t('learn.title')}</h1>
      </div>
      <div className="page-content">
        <div className="learn-measure">

          {/* One plate, and the four ways into the gospels beside it. */}
          <section className="learn-section">
            <SectionHead>{t('learn.topics')}</SectionHead>
            <div className="learn-plate-row">
              <figure className="learn-plate">
                <span className="learn-plate-frame">
                  <img
                    src="/learn/christ.jpg"
                    alt=""
                    width="520"
                    height="650"
                    decoding="async"
                  />
                </span>
                <figcaption className="learn-plate-caption">
                  {t('learn.plateCaption')}
                </figcaption>
              </figure>
              <div className="learn-gospel-links">
                {gospels.map(x => (
                  <Entry
                    key={x.id}
                    name={gospelLabel[x.id] || x.title}
                    onClick={() => setView('topic:' + x.id)}
                  />
                ))}
              </div>
            </div>
          </section>

          {/* The Church, set as a contents list: hairlines, no box. */}
          <section className="learn-section">
            <SectionHead>{t('learn.history')}</SectionHead>
            <div className="learn-list">
              {church.map(x => (
                <Entry
                  key={x.id}
                  name={x.title}
                  note={x.blurb}
                  onClick={() => setView('topic:' + x.id)}
                />
              ))}
            </div>
          </section>

          {/* The two things you look something up in, side by side. */}
          <section className="learn-section">
            <SectionHead>{t('learn.reference')}</SectionHead>
            <div className="learn-pair">
              <button
                className="learn-pair-item"
                onClick={() => setView('glossary')}
              >
                <span className="learn-pair-icon" aria-hidden="true">
                  <GlossaryMark />
                </span>
                <span className="learn-pair-name">{t('profile.glossary')}</span>
              </button>
              {liturgical && (
                <button
                  className="learn-pair-item"
                  onClick={() => setView('topic:' + liturgical.id)}
                >
                  <span className="learn-pair-icon" aria-hidden="true">
                    <YearMark />
                  </span>
                  <span className="learn-pair-name">{liturgical.title}</span>
                </button>
              )}
            </div>
          </section>

        </div>
      </div>
    </div>
  )
}

/* The five chapters, behind one line. Closed to begin with, because the
   page is a story and a table of contents across the top of it would be
   the first thing a reader meets instead of the Annunciation.
   Sticky, so it stays in reach forty events down without the header
   itself having to grow. */
function Contents({ chapters, label, onPick }) {
  const [open, setOpen] = useState(false)
  return (
    <div className={'timeline-contents' + (open ? ' is-open' : '')}>
      <button
        type="button"
        className="timeline-contents-toggle"
        aria-expanded={open}
        onClick={() => setOpen(v => !v)}
      >
        <span className="timeline-contents-label">{label}</span>
        <svg className="timeline-contents-caret" viewBox="0 0 24 24"
             width="15" height="15" fill="none" stroke="currentColor"
             strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
             aria-hidden="true">
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {open && (
        <ul className="timeline-contents-list">
          {chapters.map(c => (
            <li key={c.at}>
              <button
                type="button"
                className="timeline-contents-item"
                onClick={() => { setOpen(false); onPick(c.at) }}
              >
                <span className="timeline-contents-num">{c.numeral}</span>
                <span className="timeline-contents-name">{c.title}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/* The same heading on all three sections: the name, then a thin gold
   rule running out beside it. Gold, where the rules between the links
   are the neutral border colour, so the eye can tell a new section
   from the next line of one. */
function SectionHead({ children }) {
  return (
    <h2 className="learn-section-head">
      <span className="learn-section-title">{children}</span>
      <span className="learn-section-rule" aria-hidden="true" />
    </h2>
  )
}

function GlossaryMark() {
  // An open book, for the thing you look a word up in.
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
         strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 6.5C10.5 5 8.5 4.5 3 4.5v13c5.5 0 7.5.5 9 2 1.5-1.5 3.5-2 9-2v-13c-5.5 0-7.5.5-9 2Z" />
      <path d="M12 6.5v13" />
    </svg>
  )
}

function YearMark() {
  // The year as a ring, with the point of the year marked on it.
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
         strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3" />
      <circle cx="12" cy="12" r="2" fill="currentColor" stroke="none" />
    </svg>
  )
}

// Section order is declared here rather than inherited from the order of
// the data file, so moving a topic between sections does not depend on
// where its object happens to sit in the array. Anything unlisted keeps
// its existing place, after the listed ones.
function ordered(topics, group, first) {
  const rank = id => (first.indexOf(id) === -1 ? first.length : first.indexOf(id))
  return topics.filter(x => x.group === group).sort((a, b) => rank(a.id) - rank(b.id))
}

function Section({ label, children }) {
  return (
    <section className="home-section">
      <h2 className="home-section-head">
        <span className="home-section-label">{label}</span>
        <span className="home-section-rule" aria-hidden="true" />
      </h2>
      <div className="home-panel">{children}</div>
    </section>
  )
}

function Row({ name, value, onClick }) {
  return (
    <button className="home-row" onClick={onClick}>
      <span className="home-row-text">
        <span className="home-row-name">{name}</span>
        {value && <span className="home-row-value">{value}</span>}
      </span>
      <span className="home-row-chevron" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
             strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="9 18 15 12 9 6" />
        </svg>
      </span>
    </button>
  )
}

/* One destination: a line of type over a hairline, with the chevron
   the rest of the app uses. No fill, no box. */
function Entry({ name, note, onClick }) {
  return (
    <button className="learn-entry" onClick={onClick}>
      <span className="learn-entry-text">
        <span className="learn-entry-name">{name}</span>
        {note && <span className="learn-entry-note">{note}</span>}
      </span>
      <span className="learn-entry-chevron" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
             strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="9 18 15 12 9 6" />
        </svg>
      </span>
    </button>
  )
}

export default Learn


// Which half of the book list a slug lives in. Hardcoding 'NT' sent
// Genesis, Malachi and 2 Machabees to the testament picker instead.
function testamentFor(slug) {
  return BIBLE_BOOKS.OT.some(b => b.slug === slug) ? 'OT' : 'NT'
}

/**
 * The alphabet down the right edge.
 *
 * A rail rather than a control panel: no box around it, nothing to
 * open. Pressing a letter goes to it, and so does sliding a finger
 * down the rail, which is the whole point of the thing on a list this
 * long. The letter you are reading lights up as you scroll.
 *
 * It lives outside .page-content, fixed between the header and the
 * floating bar, because it has to stay put while the glossary moves
 * underneath it.
 */
// Where a letter comes to rest under the header, and how far past it a
// heading may drift and still count as the one being read. The second
// has to be the larger of the two, or a letter you have just jumped to
// reports the letter above it.
const LETTER_REST = 10
const LETTER_REACH = 18

function GlossaryIndex({ alphabet, present }) {
  const [active, setActive] = useState(null)
  const railRef = useRef(null)

  // Which letter is being read. The heading that has most recently
  // passed under the header is the one you are in.
  useEffect(() => {
    const box = document.querySelector('.page-content')
    if (!box) return
    const read = () => {
      const page = document.querySelector('.page')
      const headerH = parseFloat(
        page ? getComputedStyle(page).getPropertyValue('--header-h') : ''
      ) || 96
      let current = null
      for (const h of document.querySelectorAll('.glossary-letter-group')) {
        if (h.getBoundingClientRect().top - headerH <= LETTER_REACH) current = h.id.slice(7)
        else break
      }
      setActive(current || (alphabet.find(l => present.has(l)) ?? null))
    }
    read()
    box.addEventListener('scroll', read, { passive: true })
    return () => box.removeEventListener('scroll', read)
  }, [alphabet, present])

  function jumpTo(letter) {
    if (!present.has(letter)) return
    const box = document.querySelector('.page-content')
    const head = document.getElementById('letter-' + letter)
    if (!box || !head) return
    const page = document.querySelector('.page')
    const headerH = parseFloat(
      page ? getComputedStyle(page).getPropertyValue('--header-h') : ''
    ) || 96
    const top = head.getBoundingClientRect().top - box.getBoundingClientRect().top
      + box.scrollTop - headerH - LETTER_REST
    // A jump, not a glide. Sliding down the rail fires this many times
    // a second, and an animation for each would fight every one after
    // it; it also costs nothing under reduced motion, there being no
    // motion to reduce.
    box.scrollTo({ top: Math.max(0, top), behavior: 'auto' })
    setActive(letter)
  }

  // Dragging: the finger leaves the button it started on almost at
  // once, so the rail follows the pointer itself rather than waiting
  // for each letter to be pressed in turn.
  // By offsetTop, not by the painted box. The letter being read is
  // scaled up to mark it, and a transform grows the rect it reports,
  // so measuring that way let the marked letter swallow part of its
  // neighbour and a finger sliding past landed one letter short.
  function letterAt(clientY) {
    const rail = railRef.current
    if (!rail) return null
    const y = clientY - rail.getBoundingClientRect().top
    for (const el of rail.querySelectorAll('.glossary-rail-letter')) {
      if (y >= el.offsetTop && y <= el.offsetTop + el.offsetHeight) return el.dataset.letter
    }
    return null
  }
  function onPointerDown(e) {
    railRef.current?.setPointerCapture?.(e.pointerId)
    const l = letterAt(e.clientY)
    if (l) jumpTo(l)
  }
  function onPointerMove(e) {
    if (e.buttons === 0) return
    const l = letterAt(e.clientY)
    if (l && l !== active) jumpTo(l)
  }

  return (
    <nav
      className="glossary-rail"
      ref={railRef}
      aria-label="A to Z"
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      // The rail swallows vertical panning so a drag down it scrolls
      // the glossary to a letter instead of scrolling the page.
      style={{ touchAction: 'none' }}
    >
      {alphabet.map(letter => {
        const has = present.has(letter)
        return (
          <button
            type="button"
            key={letter}
            data-letter={letter}
            className={'glossary-rail-letter'
              + (has ? '' : ' is-empty')
              + (active === letter ? ' is-active' : '')}
            tabIndex={has ? 0 : -1}
            disabled={!has}
            aria-current={active === letter ? 'true' : undefined}
            onClick={() => jumpTo(letter)}
          >
            {letter}
          </button>
        )
      })}
    </nav>
  )
}

function ParableList({ groups, topicId, searchable, onPick, allLabel, initialActive, onActiveChange, accordion, initialOpen, onOpenChange, variant, browseLabel, searchLabel, initialQuery, onQueryChange, sortLabels, initialNewestFirst, onSortChange }) {
  const navigate = useNavigate()

  // A unit is a kind for the miracles and a gospel for the parables. They
  // become the chips, so the page shows one set at a time and is never a
  // screen of headings with nothing under them.
  const units = []
  groups.forEach(g => {
    const name = g.kind || g.gospel
    let u = units.find(x => x.name === name)
    if (!u) {
      u = { name, sub: [], count: 0 }
      units.push(u)
    }
    u.sub.push({ gospel: g.gospel, items: g.items })
    u.count += g.items.length
  })

  // "All" first, in the line's own order. Which end it is read from is
  // the sort control's business now, so it is decided once, below, for
  // every period rather than baked into this one unit.
  if (allLabel) {
    const everything = units.flatMap(u => u.sub.flatMap(sg => sg.items))
    units.unshift({ name: allLabel, all: true, sub: [{ gospel: null, items: everything }], count: everything.length })
  }

  const [active, setActive] = useState(initialActive || 0)
  const [openUnit, setOpenUnit] = useState(initialOpen || null)
  // The index's theme selector. Shut on arrival: the reader came for a
  // theme's parables, not for the list of themes.
  const [themeOpen, setThemeOpen] = useState(false)
  // Newest first by default: the directory opens on the reigning pope,
  // which is the one a reader is most often looking for.
  const [newestFirst, setNewestFirstState] = useState(initialNewestFirst !== false)
  const setNewestFirst = v => { setNewestFirstState(v); if (onSortChange) onSortChange(v) }
  const directory = variant === 'directory'
  const themePickerRef = useRef(null)
  useLayoutEffect(() => {
    if ((variant !== 'index' && !directory) || !themeOpen) return
    const picker = themePickerRef.current
    const toggle = picker?.querySelector('.parable-themes-toggle')
    const menu = picker?.querySelector('.parable-themes-list')
    const scroller = picker?.closest('.page-content')
    if (!toggle || !menu || !scroller) return

    // Keep the floating menu above the bottom navigation. On a short
    // screen its options scroll independently, not the Scripture list.
    const viewport = window.visualViewport
    function fitMenu() {
      const bottom = Math.min(scroller.getBoundingClientRect().bottom,
        viewport ? viewport.offsetTop + viewport.height : window.innerHeight)
      const reserve = Math.max(96, parseFloat(getComputedStyle(scroller).paddingBottom) || 0)
      const available = bottom - reserve - toggle.getBoundingClientRect().bottom - 6
      menu.style.maxHeight = Math.max(0, Math.floor(available)) + 'px'
    }
    function dismissOutside(event) {
      if (!picker.contains(event.target)) setThemeOpen(false)
    }
    function dismissEscape(event) {
      if (event.key !== 'Escape') return
      event.preventDefault()
      event.stopPropagation()
      setThemeOpen(false)
      toggle.focus({ preventScroll: true })
    }
    fitMenu()
    document.addEventListener('pointerdown', dismissOutside, true)
    document.addEventListener('keydown', dismissEscape, true)
    scroller.addEventListener('scroll', fitMenu, { passive: true })
    window.addEventListener('resize', fitMenu)
    viewport?.addEventListener('resize', fitMenu)
    viewport?.addEventListener('scroll', fitMenu)
    return () => {
      document.removeEventListener('pointerdown', dismissOutside, true)
      document.removeEventListener('keydown', dismissEscape, true)
      scroller.removeEventListener('scroll', fitMenu)
      window.removeEventListener('resize', fitMenu)
      viewport?.removeEventListener('resize', fitMenu)
      viewport?.removeEventListener('scroll', fitMenu)
    }
  }, [variant, themeOpen])
  // Seeded from above and reported back, so a search survives the
  // trip into a dogma and out again. The list itself still owns the
  // live value; only the page remembers it across the visit.
  const [query, setQueryState] = useState(initialQuery || '')
  const setQuery = v => { setQueryState(v); if (onQueryChange) onQueryChange(v) }
  // One pill, moved with a transform between measured chip boxes. Letting
  // framer-motion animate layout here meant re-measuring a horizontal
  // scroller and the whole list under it on every frame.
  const chipRefs = useRef([])
  const [pill, setPill] = useState(null)
  useLayoutEffect(() => {
    const el = chipRefs.current[active]
    if (!el) return
    const place = () => setPill({
      x: el.offsetLeft, y: el.offsetTop,
      w: el.offsetWidth, h: el.offsetHeight,
    })
    place()
    window.addEventListener('resize', place)
    return () => window.removeEventListener('resize', place)
  }, [active, topicId, units.length])
  const unit = units[active] || units[0]

  function openVerse(item) {
    // The reference carries the passage, so the whole thing lights up rather
    // than one verse out of the middle of it. "Matthew 13:1-23" lands on 1
    // and marks through 23.
    const m = /(\d+):(\d+)(?:-(\d+))?/.exec(item.ref) || []
    const start = m[2] ? parseInt(m[2], 10) : item.verse
    const end = m[3] ? parseInt(m[3], 10) : start
    // Where to come back to. The index carries the theme it was reading
    // and the offset it was at, the way the timeline already carries
    // ?y=, so returning from the Bible lands on the same row rather
    // than at the top of the first theme. Only the index: the other
    // lists that share this component return exactly as they did.
    let back = '/learn?topic=' + topicId
    if (variant === 'index') {
      const box = document.querySelector('.page-content')
      back += '&y=' + Math.round(box ? box.scrollTop : 0) + '&c=' + active
    }
    navigate('/bible', {
      state: {
        preview: {
          slug: item.slug,
          chapter: m[1] ? parseInt(m[1], 10) : item.chapter,
          verse: start,
          verseEnd: end,
          land: true,
          testament: testamentFor(item.slug),
        },
        returnTo: back,
      },
    })
  }

  // Picking a theme replaces the whole list under the selector, so the
  // reader starts at the top of it. Without this a tap from halfway
  // down one theme drops you into the middle of the next.
  function pickTheme(i) {
    setThemeOpen(false)
    themePickerRef.current?.querySelector('.parable-themes-toggle')?.focus({ preventScroll: true })
    setActive(i)
    if (onActiveChange) onActiveChange(i)
    const box = document.querySelector('.page-content')
    if (box) box.scrollTop = 0
  }

  const q = query.trim().toLowerCase()
  // Skipping the synthetic "All", which holds the same popes a second
  // time: searching across it and the periods together listed every
  // match twice, once under each.
  const results = q
    ? units.filter(u => !u.all).flatMap(u => u.sub.flatMap(sg => sg.items
        .filter(it => it.title.toLowerCase().includes(q) ||
                      String(it.ref).toLowerCase().includes(q) ||
                      String(it.num || '') === q)
        .map(it => ({ it, era: u.name, gospel: sg.gospel }))))
        // Results are read from the same end as the list behind them.
        .sort((a, b) => directory
          ? (newestFirst ? (b.it.num || 0) - (a.it.num || 0) : (a.it.num || 0) - (b.it.num || 0))
          : 0)
    : []

  if (!unit) return null

  return (
    <div className={'parables'
      + (variant === 'index' ? ' parable-index' : '')
      + (variant === 'reference' ? ' doctrine-index' : '')
      + (directory ? ' parable-directory' : '')
      // The period picker and the search field are the ones already
      // built for the Scripture indexes and the dogmas. They are shared
      // by scope rather than copied, so there is one of each.
      + (variant === 'index' || directory ? ' parable-picker' : '')
      + (searchLabel ? ' learn-find' : '')}>
      {searchable && (searchLabel ? (
        /* The glass sits in the field rather than beside it, so the
           field reads as one thing to press. Decorative: the input
           keeps its own label. */
        <div className="learn-search">
          <span className="learn-search-glass" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="17" height="17" fill="none"
                 stroke="currentColor" strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round">
              <circle cx="11" cy="11" r="7" />
              <line x1="16.5" y1="16.5" x2="21" y2="21" />
            </svg>
          </span>
          <input
            type="search"
            className="parable-search learn-search-input"
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder={searchLabel}
            aria-label={searchLabel}
          />
        </div>
      ) : (
        <input
          type="search"
          className="parable-search"
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Search"
          aria-label="Search"
        />
      ))}

      {directory && (
        /* The count and the direction on one line: the count answers
           how big the thing you are looking at is, and the control
           beside it is the only decision there is to make about it. */
        <div className="parable-tools">
          <p className="parable-count">
            {(sortLabels?.count || '{n}').replace('{n}', String(q ? results.length : unit.count))}
          </p>
          <button
            type="button"
            className="parable-sort"
            onClick={() => setNewestFirst(!newestFirst)}
            aria-label={newestFirst ? sortLabels?.newest : sortLabels?.oldest}
          >
            <span className="parable-sort-text">
              {newestFirst ? sortLabels?.newest : sortLabels?.oldest}
            </span>
            <svg viewBox="0 0 24 24" width="15" height="15" fill="none"
                 stroke="currentColor" strokeWidth="1.8"
                 strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <line x1="4" y1="7" x2="14" y2="7" />
              <line x1="4" y1="12" x2="11" y2="12" />
              <line x1="4" y1="17" x2="8" y2="17" />
              <polyline points="17 9 20 6 23 9" />
              <line x1="20" y1="6" x2="20" y2="18" />
            </svg>
          </button>
        </div>
      )}

      {q ? (
        <div className="parable-group">
          {results.length === 0 ? (
            <p className="parable-empty">Nothing found</p>
          ) : results.map(({ it, era }) => (
            <button
              type="button"
              className="parable-row"
              key={era + it.title + it.ref}
              onClick={() => (onPick ? onPick(it) : it.slug && openVerse(it))}
              disabled={!onPick && !it.slug}
            >
              {it.num ? <span className="parable-num">{it.num}</span> : null}
              {POPE_IMAGES[it.num] ? (
                <img className="parable-thumb" src={POPE_IMAGES[it.num]} alt="" loading="lazy" />
              ) : it.num ? <span className="parable-thumb blank" /> : null}
              <span className="parable-name">{it.title}</span>
              {directory ? (
                <span className="parable-row-end">
                  <span className="parable-ref">{it.ref}</span>
                  <span className="parable-row-chevron" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="14" height="14" fill="none"
                         stroke="currentColor" strokeWidth="1.8"
                         strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="9 18 15 12 9 6" />
                    </svg>
                  </span>
                </span>
              ) : (
                <span className="parable-ref">{it.ref}</span>
              )}
            </button>
          ))}
        </div>
      ) : (
      <>
      {accordion ? (
        <div className="prayers-panel">
          {units.map(unit => {
            const isOpen = openUnit === unit.name
            const rows = unit.sub.flatMap(sg => sg.items)
            const sub = rows.slice(0, 3).map(r => r.title).join(', ')
            return (
              <div className={`prayers-group ${isOpen ? 'is-open' : ''}`} key={unit.name}>
                <button
                  className="prayers-row"
                  onClick={() => { const v = isOpen ? null : unit.name; setOpenUnit(v); if (onOpenChange) onOpenChange(v) }}
                  aria-expanded={isOpen}
                >
                  <span className="prayers-row-text">
                    <span className="prayers-row-name">{unit.name}</span>
                    <span className="prayers-row-sub">{sub}</span>
                  </span>
                  <span className="prayers-row-chevron prayers-row-toggle" aria-hidden="true">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                         strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="9 18 15 12 9 6" />
                    </svg>
                  </span>
                </button>
                {isOpen && (
                  /* The rule down the left belongs to the whole opened
                     block rather than to each row, so the entries read
                     as one thing hanging off their category. */
                  <div className="prayers-sublist">
                    {rows.map(item => (
                      <button
                        key={item.id || item.ref + item.title}
                        className="prayers-subrow"
                        onClick={() => (onPick ? onPick(item) : item.slug && openVerse(item))}
                      >
                        <span className="prayers-subrow-name">{item.title}</span>
                        <span className="prayers-subrow-chevron" aria-hidden="true">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor"
                               strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <polyline points="9 18 15 12 9 6" />
                          </svg>
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      ) : (
      <>
      {variant === 'index' || directory ? (
        /* One control instead of a row of chips that ran off the right
           edge. It names the theme you are in, counts it, and opens to
           the rest. Nothing scrolls sideways. */
        <div
          ref={themePickerRef}
          className={'parable-themes' + (themeOpen ? ' is-open' : '')}
          onBlur={event => {
            if (event.relatedTarget && !event.currentTarget.contains(event.relatedTarget)) {
              setThemeOpen(false)
            }
          }}
        >
          <p className="parable-themes-label">{browseLabel}</p>
          <button
            type="button"
            className="parable-themes-toggle"
            aria-expanded={themeOpen}
            onClick={() => setThemeOpen(o => !o)}
          >
            {/* The name alone. The count belongs to the menu, where the
                themes are being compared with each other; on the shut
                control it was a loose number beside the chevron. */}
            <span className="parable-themes-current">{unit.name}</span>
            <span className="parable-themes-caret" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="15" height="15" fill="none"
                   stroke="currentColor" strokeWidth="1.8"
                   strokeLinecap="round" strokeLinejoin="round">
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </span>
          </button>
          {themeOpen && (
            <div className="parable-themes-list">
              {units.map((u, i) => (
                <button
                  type="button"
                  key={u.name}
                  className={'parable-themes-item' + (i === active ? ' is-active' : '')}
                  aria-current={i === active ? 'true' : undefined}
                  onClick={() => pickTheme(i)}
                >
                  <span className="parable-themes-name">{u.name}</span>
                  <span className="parable-themes-n">{u.count}</span>
                  {/* Always rendered, hidden unless this is the one, so
                      the counts stay in a single column instead of
                      shifting sideways on the marked row. */}
                  <span className="parable-themes-tick" aria-hidden="true">
                    <svg viewBox="0 0 24 24" width="13" height="13" fill="none"
                         stroke="currentColor" strokeWidth="2.4"
                         strokeLinecap="round" strokeLinejoin="round">
                      <polyline points="4 12.5 9.5 18 20 6" />
                    </svg>
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      ) : (
      <div className="parable-chips">
        {pill && (
          <span
            className="parable-chip-pill"
            style={{
              transform: `translate3d(${pill.x}px, ${pill.y}px, 0)`,
              width: pill.w,
              height: pill.h,
            }}
          />
        )}
        {units.map((u, i) => (
          <button
            type="button"
            key={u.name}
            ref={el => { chipRefs.current[i] = el }}
            className={`parable-chip ${i === active ? 'active' : ''}`}
            onClick={() => { setActive(i); if (onActiveChange) onActiveChange(i) }}
          >
            {u.name}
            <span className="parable-chip-count">{u.count}</span>
          </button>
        ))}
      </div>
      )}

      {unit.sub.map(sg => (
        <div className="parable-group" key={sg.gospel}>
          {sg.gospel && unit.name !== sg.gospel
              ? <h4 className="parable-group-heading">
                  {variant === 'index' ? (
                    <>
                      <span className="parable-group-name">{sg.gospel}</span>
                      <span className="parable-group-rule" aria-hidden="true" />
                    </>
                  ) : sg.gospel}
                </h4>
              : null}
          {(directory
            ? [...sg.items].sort((a, b) => newestFirst
                ? (b.num || 0) - (a.num || 0)
                : (a.num || 0) - (b.num || 0))
            : sg.items).map(item => (
            item.slug ? (
              <button
                type="button"
                className="parable-row"
                key={item.ref + item.title}
                onClick={() => openVerse(item)}
              >
                {item.num ? <span className="parable-num">{item.num}</span> : null}
                <span className="parable-name">{item.title}</span>
                {variant === 'index' ? (
                  /* Reference and chevron travel together, so a title
                     that wraps to two lines pushes the pair as one and
                     the chevron never drifts away from the address it
                     belongs to. */
                  <span className="parable-row-end">
                    <span className="parable-ref">
                      {sg.gospel ? item.ref.replace(sg.gospel + ' ', '') : item.ref}
                    </span>
                    <span className="parable-row-chevron" aria-hidden="true">
                      <svg viewBox="0 0 24 24" width="14" height="14" fill="none"
                           stroke="currentColor" strokeWidth="1.8"
                           strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="9 18 15 12 9 6" />
                      </svg>
                    </span>
                  </span>
                ) : (
                  <span className="parable-ref">
                    {sg.gospel ? item.ref.replace(sg.gospel + ' ', '') : item.ref}
                  </span>
                )}
              </button>
            ) : (
              <button
                type="button"
                className="parable-row"
                key={item.ref + item.title}
                onClick={() => onPick && onPick(item)}
                disabled={!onPick}
              >
                {item.num ? <span className="parable-num">{item.num}</span> : null}
                {POPE_IMAGES[item.num] ? (
                  <img className="parable-thumb" src={POPE_IMAGES[item.num]} alt="" loading="lazy" />
                ) : item.num ? <span className="parable-thumb blank" /> : null}
                <span className="parable-name">{item.title}</span>
                {directory ? (
                  <span className="parable-row-end">
                    <span className="parable-ref">{item.ref}</span>
                    <span className="parable-row-chevron" aria-hidden="true">
                      <svg viewBox="0 0 24 24" width="14" height="14" fill="none"
                           stroke="currentColor" strokeWidth="1.8"
                           strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="9 18 15 12 9 6" />
                      </svg>
                    </span>
                  </span>
                ) : (
                  <span className="parable-ref">{item.ref}</span>
                )}
              </button>
            )
          ))}
        </div>
      ))}
      </>
      )}
      </>
      )}
    </div>
  )
}

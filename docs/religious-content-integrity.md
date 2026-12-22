# Religious content integrity — mandatory

Owner decision, December 21, 2026: No AI-generated religious content in Commune. This applies to existing and future content, in every language, including prayers, novenas, Rosary mysteries and meditations, Scripture and verses, readings, saints and feast biographies, Church history, teachings, glossary, devotional reflections, and religious artwork. AI may implement software, locate sources, compare editions, organize metadata and test provenance. It may not compose, paraphrase, modernize, summarize for publication, translate, invent missing passages, or generate religious illustrations. UI labels and engineering/research notes are not religious content.

## Admission requirements
- Every published religious text must be a faithful reproduction of an identifiable human-authored source. Existing published human translations only; no machine translation, even when the original is public domain.
- Record stable content ID, language, source title, author/translator, publisher, edition/year, exact page/section or verse, source URL, rights and any applicable attribution. Retain a source snapshot or immutable reference and SHA-256 of the exact approved text.
- Compare the complete text with the source, including punctuation, verse boundaries, repeated prayers and headings. Only documented mechanical formatting changes are allowed. Do not silently fill gaps or modernize wording.
- Verify rights for the exact edition, translation, source country and US distribution; permission or license where necessary. Public availability, age of the original and ecclesiastical approval do not establish rights in a later translation.
- English and Spanish must each have their own evidence. Different historical devotional forms are not translations of one another; do not silently switch a user's active prayer sequence.
- Missing, disputed, unverified, generated or rights-held content is not eligible for new publication. Preserve existing sealed publication gates. Do not infer provenance from an existing runtime file or mark content approved just because a structural test passes.
- Require explicit owner approval of a reviewed content release. No production imports, release activation or service configuration changes without authorization.

## Existing content audit
Inventory the live content by stable ID and language, record evidence and compare exact text. Distinguish source-verified, mismatch, unknown provenance, generated, and rights-held. Never certify the entire app based on a sample. Report confirmed problems and prepare reviewed replacements or an explicit removal plan; do not silently rewrite or delete production content.

Initial inspection targets: `frontend/src/data/prayers.js`, `prayers.es.js`, `prayerIndex.js`, `rosary.js` and `rosaryIndex.js`; Bible edition data and address mapping; readings sources; Learn/history/teaching and Seek content; Saints & Feasts sealed localized publication records and artwork manifest. Existing audit evidence: the Spanish Come, Holy Spirit prayer omits the English concluding collect, and the accompanying historical note conflates the invocation with the Pentecost sequence. Both versions need exact source comparison. No claim that either is AI-generated based solely on that mismatch.

## Novenas
The four prior AI-written research drafts are withdrawn, including their common prayer renderings. Their historical source references may be retained as research leads, but their text may not be reused. The current source-only manifest is not a runtime catalog. No generated content may be restored from earlier commits.

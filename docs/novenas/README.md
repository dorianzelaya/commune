# Novenas — first-stage content research

Status: research only, not visible in the app. No production database, route, navigation, or prayer library changes.

## Existing implementation audit
- `frontend/src/data/prayers.js` and `prayers.es.js` contain individual Holy Spirit, St. Joseph and St. Jude prayers, but no dedicated nine-day novena content. Existing inclusion is not evidence of rights for a particular edition or translation.
- `prayerIndex.js` provides stable bilingual IDs. Its field-by-field English fallback is not suitable for a novena release: require complete Spanish content.
- The Spanish Come, Holy Spirit entry is shorter than the English version, and the history currently conflates the invocation with the Pentecost sequence. Do not copy these discrepancies into novenas.
- `DailyWalk.jsx`, prayer history, guided Rosary and account-scoped routine endpoints provide useful patterns, not an existing novena tracker.

## Initial source inventory
See [candidates.json](candidates.json) for five bilingual titles, edition-level sources, two short draft daily forms, and three held/source-only entries. The 1910 Raccolta permits a variety of approved prayers for the Holy Spirit and Sacred Heart novenas (nos. 36 and 152); the draft daily forms use documented traditional invocations, with new editorial instructions. They are not transcriptions of a full historical nine-day sequence. No historic indulgence amounts are carried forward.

For St. Joseph, the 1883 Moran collection is a promising nine-day source. For St. Jude, the 1929 Chicago Dominican booklet is a promising repeated form. Divine Mercy remains held: the Marian Fathers explicitly require permission for app distribution of their texts. A link is not permission.

## Publication gate
Before exposing any novena:
1. Inspect the exact original pages, identify edition and author/translator, transcribe and proofread all required text and repetitions.
2. Document US and source-country rights, translation rights, and any distribution restrictions. Do not infer clearance from an imprimatur or free download.
3. Review the complete English and Spanish text, Catholic theology, and instructions. Identify editorial translations and adaptations; do not imply ecclesiastical approval of new text.
4. Record content revision, sources and credits; mark approved only after review. No partial language fallback. No copied modern prayers or unapproved artwork.
5. Add a runtime catalog only after at least one complete form passes these gates. Keep this research manifest outside the application bundle.

## Implementation sequence after content approval
- Prayers: compact Novenas directory, details and explicit Start. Daily Walk: active novenas and Continue. No new navbar item or home tile.
- Track per-account run ID, catalog ID/revision, start date, ordered completed civil dates and status. One explicit completion per run per local date, idempotent server writes, no invented history.
- If a day is missed, explain the gap and allow the user to continue or explicitly restart. Never declare prayers invalid. Distinguish nine recorded days from nine consecutive days.
- Reuse prayer history only on confirmed completion. Do not silently add routine practices or prayer intentions. No reminders, scoring, or automatic completion on opening.
- New screens own their scrollports per docs/scroll-navigation-contract.md. Use existing themes, section headings, bilingual labels and compact layouts.
- Verify account isolation, duplicate requests, midnight/time zone changes, missed days, restart, completion, language switch, cold navigation and mobile rendering before launch.

Run `node frontend/scripts/check-novena-research.mjs` to validate the initial research inventory. This is a structural check, not rights or pastoral approval.

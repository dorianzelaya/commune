# Novenas — first-stage content research

Status: research only, not visible in the app. No production database, route, navigation, or prayer library changes.

## Existing implementation audit
- `frontend/src/data/prayers.js` and `prayers.es.js` contain individual Holy Spirit, St. Joseph and St. Jude prayers, but no dedicated nine-day novena content. Existing inclusion is not evidence of rights for a particular edition or translation.
- `prayerIndex.js` provides stable bilingual IDs. Its field-by-field English fallback is not suitable for a novena release: require complete Spanish content.
- The Spanish Come, Holy Spirit entry is shorter than the English version, and the history currently conflates the invocation with the Pentecost sequence. Do not copy these discrepancies into novenas.
- `DailyWalk.jsx`, prayer history, guided Rosary and account-scoped routine endpoints provide useful patterns, not an existing novena tracker.

## Current source inventory

The earlier AI-written drafts have been withdrawn. See [candidates.json](candidates.json) for historical edition leads and [religious content policy](../religious-content-integrity.md). No prayers are stored in this inventory. Four candidates have English and Spanish historical leads; none has a verified matching bilingual form. Divine Mercy remains held for permission.

## Publication gate

Follow the mandatory religious content integrity policy. Exact historical source pages, complete faithful transcription, existing human-authored translations, rights and explicit reviewed publication approval are required. No AI-written religious text or translations, including adaptations of authentic historical material. No partial language fallback or invented missing passages.

## Implementation sequence after content approval
- Prayers: compact Novenas directory, details and explicit Start. Daily Walk: active novenas and Continue. No new navbar item or home tile.
- Track per-account run ID, catalog ID/revision, start date, ordered completed civil dates and status. One explicit completion per run per local date, idempotent server writes, no invented history.
- If a day is missed, explain the gap and allow the user to continue or explicitly restart. Never declare prayers invalid. Distinguish nine recorded days from nine consecutive days.
- Reuse prayer history only on confirmed completion. Do not silently add routine practices or prayer intentions. No reminders, scoring, or automatic completion on opening.
- New screens own their scrollports per docs/scroll-navigation-contract.md. Use existing themes, section headings, bilingual labels and compact layouts.
- Verify account isolation, duplicate requests, midnight/time zone changes, missed days, restart, completion, language switch, cold navigation and mobile rendering before launch.

Run `node frontend/scripts/check-novena-research.mjs` to validate the initial research inventory. This is a structural check, not rights or pastoral approval.

See [matched-source review](matched-source-review-2026-12-22.md) and run `node frontend/scripts/check-novena-matched-sources.mjs` for the held pairing inventory.

## Parallel implementation

The initial launch is limited to Holy Spirit, St Joseph and Sacred Heart. Isolated engineering can proceed without publishing any religious content. See [launch implementation checkpoint](launch-implementation-checkpoint.md).

## First complete historical prayer pair

See [Holy Spirit source acquisition](holy-spirit-source-acquired.md). Complete scan-compared historical hymns stored in research only; publication remains closed.

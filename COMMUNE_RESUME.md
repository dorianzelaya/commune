# Commune — start here (December 25, 2026)

This is a short working handoff, not a substitute for code or historical evidence. Read [AGENTS.md](AGENTS.md) and the [religious content policy](docs/religious-content-integrity.md) before changes. Read only relevant sections of the [master checkpoint](COMMUNE_MASTER_DEVELOPMENT_CHECKPOINT.md); its older resume sections are historical where later entries supersede them.

## Current verified repository baseline

- GitHub repository: dorianzelaya/commune; latest inspected main change: ca955cbe9fcdc6193b86f321563a9439e39eead9 (Dec 23, 2026), acquired-source regression tests.
- Main's master checkpoint confirms staged progress, account persistence, reader/directory and gated app integration. Do not rebuild these features.
- Six English/Spanish historical source files are present for the three proposed launch devotions, held for research only. No prayer content or release gates may be changed without required source verification and authorization.
- Earlier connector-only checks are superseded by the native novena and selected existing-feature CI suites, which passed in run 51903399344. This is not exhaustive application coverage. Production deployment status in earlier notes is reported, not independently verified in this recovery.
- Repository connector access verified. Local container could not resolve GitHub DNS; local checkout and live production verification remain outstanding; native CI ran in a complete hosted checkout.

## Next work, in order (item 1 completed)

December 25: [release review and isolated verification workflow](docs/novenas/release-review-2026-12-25.md) recorded. Native GitHub Actions frontend suite/build and SQLite/PostgreSQL novena integration passed at 5cbf36b5769affaf3be34e77363ba51e9b26321b; see [verified run and acceptance checklist](docs/novenas/native-integration-verification-2026-12-25.md).

1. Completed: owner supplied the English Sacred Heart facsimile screenshot, printed p. 139 (PDF page 168). AI-assisted visual comparison matches stored text exactly. See [visual review](docs/novenas/sacred-heart-visual-review-2026-12-23.md). Independent human review remains pending.
2. Independently review all acquired text, edition/rights evidence and proposed nine-day cadence. See the [independent review checklist](docs/novenas/independent-review-checklist.md) and [bibliographic/rights research follow-up](docs/novenas/bibliographic-rights-followup.md). A [proposed St Joseph first-release intake record](docs/novenas/proposed-first-release.json) pins the two existing research text blobs and remaining decisions; it is not a runtime catalog. Additional [Spanish edition corroboration](docs/novenas/st-joseph-spanish-corroboration.md) confirms attribution and cadence in searchable text but does not constitute independent clearance. Keep all holds intact. The St Joseph daily form is attested; Holy Spirit repeated hymn and Sacred Heart repeated offering require form review. Never invent prayers, translations or religious facts.
3. Novena-specific native frontend tests/build and isolated backend route tests passed. Browser acceptance passed on Chromium in GitHub Actions run 51902303170; see [browser and schema review](docs/novenas/browser-verification-2026-12-25.md). SQLite and PostgreSQL lifecycle passed in run 51902773947; see [results](docs/novenas/lifecycle-verification-2026-12-25.md). Existing-feature regression steps added to CI: 12 frontend scripts, Daily Walk/Rosary browser test on the closed build, five SQLite and three PostgreSQL test scripts. Run 51903103760 passed all backend tests and novena frontend checks, but failed the grouped existing-feature frontend step. Two stale static assertions expecting a prop-less PrayerStreak were corrected to require the existing history callback; individual CI steps now identify failures. Corrected run 51903399344 passed all frontend and backend jobs, including existing Daily Walk/Rosary browser acceptance. See [regression results](docs/novenas/existing-feature-regression-results.md). Owner-supplied screenshot archive reviewed; no blocking visual issue in captured reader states. See [visual review](docs/novenas/visual-review-2026-12-25.md). Actual content, uncaptured states and real device testing remain outstanding.
4. Only after required content and testing gates and explicit release authorization, implement any necessary reviewed promotion. No production database imports, publication, activation or configuration changes without approval.

## Session protocol

- Start fresh sessions by reading this file, AGENTS.md, relevant feature docs and current Git status/log. Reconcile against current HEAD; this dated baseline is not a reason to revert newer work.
- One bounded task per session: inspect, implement, test, review diff, commit when authorized. Never force-push or overwrite uncommitted work.
- Before finishing any meaningful milestone, refresh the current handoff with exact commit, changed files, actual tests, unresolved blockers, and one next action. Keep the master checkpoint as history; move detailed evidence to feature-specific docs. Do not depend on a chat transcript to preserve project state.
- Preserve the established editorial design, bilingual behavior and source-only policy. Do not broaden scope to unrelated features.

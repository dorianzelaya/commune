# Commune — start here (December 23, 2026)

This is a short working handoff, not a substitute for code or historical evidence. Read [AGENTS.md](AGENTS.md) and the [religious content policy](docs/religious-content-integrity.md) before changes. Read only relevant sections of the [master checkpoint](COMMUNE_MASTER_DEVELOPMENT_CHECKPOINT.md); its older resume sections are historical where later entries supersede them.

## Current verified repository baseline

- GitHub repository: dorianzelaya/commune; latest inspected main change: ca955cbe9fcdc6193b86f321563a9439e39eead9 (Dec 23, 2026), acquired-source regression tests.
- Main's master checkpoint confirms staged progress, account persistence, reader/directory and gated app integration. Do not rebuild these features.
- Six English/Spanish historical source files are present for the three proposed launch devotions, held for research only. No prayer content or release gates may be changed without required source verification and authorization.
- Latest commit reports 73 adapted connector-runtime assertions, not native execution. A previous native source-integrity test passed; do not conflate that with the full suite. Production deployment status in earlier notes is reported, not independently verified in this recovery.
- Repository connector access verified. Local container could not resolve GitHub DNS; a full checkout, native tests and live production verification were not performed in this recovery.

## Next work, in order

1. Acquire and visually compare the English Sacred Heart offering in the 1857 Raccolta, printed p. 139 (PDF page 168). The [source acquisition checkpoint](docs/novenas/initial-source-acquisition-checkpoint.md) records the exact source and unresolved checks. Alternate facsimile catalog: https://en.wikisource.org/wiki/Index:Raccoltaorcolle00raccgoog.djvu ; its printed p. 139 links to DJVU page 167, but the page is not transcribed and direct page access failed in this recovery. Do not mark it visually verified.
2. Independently review all acquired text, edition/rights evidence and proposed nine-day cadence. Keep all holds intact. The St Joseph daily form is attested; Holy Spirit repeated hymn and Sacred Heart repeated offering require form review. Never invent prayers, translations or religious facts.
3. Run native `npm run test:novenas` and `npm run build` in frontend, and isolated backend tests per AGENTS.md. Record exact commands/results. Review mobile behavior and account synchronization in a safe environment.
4. Only after required content and testing gates and explicit release authorization, implement any necessary reviewed promotion. No production database imports, publication, activation or configuration changes without approval.

## Session protocol

- Start fresh sessions by reading this file, AGENTS.md, relevant feature docs and current Git status/log. Reconcile against current HEAD; this dated baseline is not a reason to revert newer work.
- One bounded task per session: inspect, implement, test, review diff, commit when authorized. Never force-push or overwrite uncommitted work.
- Before finishing any meaningful milestone, refresh the current handoff with exact commit, changed files, actual tests, unresolved blockers, and one next action. Keep the master checkpoint as history; move detailed evidence to feature-specific docs. Do not depend on a chat transcript to preserve project state.
- Preserve the established editorial design, bilingual behavior and source-only policy. Do not broaden scope to unrelated features.

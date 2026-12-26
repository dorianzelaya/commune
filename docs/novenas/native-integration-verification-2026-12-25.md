# Native novena integration verification — December 25, 2026

Verified GitHub Actions push run 51901964488, exact head 5cbf36b5769affaf3be34e77363ba51e9b26321b:
https://github.com/dorianzelaya/commune/actions/runs/51901964488

- Frontend job 160467276952: success. npm ci, npm run test:novenas, npm run build against loopback mock API all successful. Full repository checkout, Node 22 configured.
- Backend job 160467277355: success. Installed requirements, SQLite novena route integration and PostgreSQL novena route integration both successful. Python 3.12 configured and disposable PostgreSQL 16 service.
- Test coverage includes closed catalog, auth/account isolation, idempotent completion, stale revision rejection, concurrent duplicate completion, gap confirmation, restart, ninth-day completion, prayer-history deduplication and abandonment. Frontend tests include closed catalog, source integrity and snapshot/reader/progress logic.
- This verifies the existing novena-specific automated suite and frontend build, not every Commune backend regression, real device behavior, production migration, or a released end-to-end flow. The catalog and release flags remain closed. No live deployment or production data changes.

## Remaining release acceptance
- Independent human review of all six source texts, exact edition/rights and proposed repeated forms; confirm how St Joseph recurring common-prayer rubrics will be presented using verified sources only.
- In an isolated test harness, use synthetic TEST labels (not religious content) and mock account API; verify reader/directory on mobile viewports and all seven themes, English/Spanish, same-account reload and second-session progress, account change isolation, no optimistic/offline completion, confirmation dialogs, stale/conflicting response and navigation. Verify closed production route cannot show the reader or send novena requests. Real iPhone installed-PWA acceptance remains separate.
- Review guarded migration and account deletion before activation. Confirm identical approved revision IDs on client/server and source hashes; obtain explicit release approval.
- Run broader relevant regression checks before merging implementation/release changes. No automatic approval or activation from a green CI result.

Next bounded implementation task: isolated browser acceptance harness for the staged reader and closed route. Keep all religious content and authorization flags unchanged.

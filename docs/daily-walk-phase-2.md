# Daily Walk phase 2 — prayer streak

- One recorded local date per day; explicit manual check-in or guided Rosary completion. App visits do not count.
- Rolling seven days, current and longest streak. Yesterday's streak remains active until today ends. No backdating or deletion UI initially; old visit count remains stored for compatibility but is not displayed or counted as prayer.
- New additive prayer_days table with composite key. Existing /auth/state untouched. Existing startup create_all creates the table on backend deployment. No production data changes on feature branch.
- Offline queue must be scoped to account and date, retained until acknowledged; no overwrite of other device's history.
- Release: verify isolated backend and frontend tests, deploy backend first, then frontend, review live mobile layout and both languages. No routines, intentions, reminders or general sync rewrite.

## Verification

Branch-only CI runs the Vite build, five focused regression scripts, and authenticated endpoint tests against disposable SQLite and PostgreSQL. No production credentials or database URLs are used. Pending offline records remain in account-scoped browser storage after logout until the same account syncs; browser storage is not encrypted, and clearing it loses unsent dates. Live mobile and browser integration review remain release gates.

Browser CI uses a localhost mock API and blocks every external request. It exercises actual UI clicks, offline retry, reload, all seven themes at 320px, interrupted/resumed guided Rosary completion, and Spanish localization. Screenshots are retained for seven days. It does not replace physical-device testing.

Browser setup retry: run 50223954815 passed the build, regression scripts and both database tests, but failed at browser installation before executing UI tests. The connector does not expose job logs, so the exact installation error is unknown. The retry uses hosted Chrome with an isolated playwright-core driver, avoiding app dependency changes and browser/apt downloads.

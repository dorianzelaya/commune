# Novena database lifecycle results — December 25, 2026

GitHub Actions push run 51902773947 at 5b4b8a04fba6d4a0d084e7628c57fad7a8ce3498:
https://github.com/dorianzelaya/commune/actions/runs/51902773947

Frontend job 160469863030 completed successfully (native novena tests, build and closed/fixture Chromium acceptance). Backend job 160469863260 completed successfully (SQLite/PostgreSQL route tests and both new database lifecycle steps).

The lifecycle script exercises actual main.py startup in separate processes across seed, enable, reenable, disable and cascade phases. Existing two-account fixture records for User, UserState (language/theme), JournalEntry, PrayerDay, DailyRoutine, PrayerIntention and SavedSaint remain intact. Recorded novena progress survives reinitialization and disablement. Database-level deletion of one fixture account cascades without deleting the other account's records. PostgreSQL uses a unique schema in the disposable loopback test service; SQLite cascade is explicitly tested with foreign_keys=ON on that connection.

Scope: test account data, not a production migration; no account deletion endpoint added. UserState fixture does not separately verify saved-prayer or saved-verse keys. SQLite production connection policy is unchanged. Real iPhone, screenshot visual review, broader feature regression and independent source/cadence/rights approval remain open.

No production changes. Next: relevant existing-feature regressions and source-review handoff.

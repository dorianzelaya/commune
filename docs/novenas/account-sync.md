# Staged novena account synchronization

Implemented separate schema and authenticated API factory. Neither is imported by production startup. No live route or database table activation. The approved catalog is empty by default; only an explicit server-owned set of reviewed immutable edition IDs may enable starts and completions. No content is provided here.

- GET /auth/novenas lists account active runs and 50 recent inactive runs; no shared browser cache.
- POST starts a UUID v4 run for a specific approved edition and local civil date. A partial unique index prevents simultaneous active runs for the same account/catalog.
- PUT /{id}/completion confirms an ordered day with the expected revision. Same day/date retries are idempotent. One completion per local civil date; gaps require explicit confirmation. PrayerDay write and run update share one transaction.
- PUT /{id}/abandon stops an active run without deleting completed dates. POST /{id}/restart atomically abandons the old run and starts a new one pinned to the same edition; exact retry returns the same child.
- Dates are UTC-adjacent civil dates (same existing routine convention, not a verified timezone assertion). Account ID is checked on every mutation. No background completion, automatic routines, reminders, or scores.

Run separately from backend with python -m unittest discover -s tests -p test_novena_routes.py. Test fixture identifiers contain no religious content. Tests cover auth, cross-account isolation, closed catalog, date bounds, concurrent duplicate completion, gap confirmation, restart, prayer history deduplication, ninth-day completion and abandonment. Tests are authored but not executed in the connector environment. PostgreSQL concurrency and actual application integration remain unverified. Before activation review migration/account deletion behavior, API/client integration and full regression suite; obtain approved source editions and explicit release authorization.

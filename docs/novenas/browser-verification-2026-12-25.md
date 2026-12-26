# Novena browser verification — December 25, 2026

GitHub Actions push run 51902303170 completed successfully at 6581e6e8c073e8cf3822bd65b0d14a3128f77900.
https://github.com/dorianzelaya/commune/actions/runs/51902303170

- Frontend job 160468353158: native novena suite, closed build, Chromium closed-route and synthetic-fixture acceptance all passed. Browser step includes restoration of committed catalog and authorization files and removal of temporary build. No production API calls.
- Backend job 160468353417: SQLite and PostgreSQL integration passed again.
- Browser tests exercise directory, reader, start, offline disablement, rejected completion/reconciliation, refresh and successful completion, reload, same-account second session in Spanish, restart/cancel/confirm, abandonment, separate account and gap confirmation. Nine-day strip fits 320px and 390px in seven themes. These are mocked API browser flows, not real-device or live-network synchronization.
- Artifact 17893289030, novena-browser-screenshots, exists (2599353 bytes; expiry reported January 2, 2027). Images not visually inspected in this session; connector cannot return binary archive. Automated fit assertion covers the progress strip, not the entire interface.

## Schema and account lifecycle inspection

- backend/main.py conditionally imports the model/router and registers the route only when novenas_enabled() is true. Base.metadata.create_all creates missing tables; current gate false and catalog empty. No new production schema or endpoint is authorized.
- NovenaRun has composite account/run key, partial unique active-catalog index, status/revision checks and user foreign key ON DELETE CASCADE. PostgreSQL enforces the foreign key; current SQLite engine does not explicitly enable foreign_keys. Existing route tests do not exercise account deletion or schema upgrade.
- No account deletion route was found in inspected auth_routes.py/user_routes.py; Profile inspected has logout, not deletion. Do not equate logout with account erasure. A complete account deletion product workflow is separate; verify novena rows are covered before adding one.
- Before release, test idempotent schema creation against a preexisting database, foreign-key cascade in isolated PostgreSQL, and rollback/disable behavior. Do not drop progress tables on disable or run production migrations without explicit authorization.

Next: schema lifecycle regression coverage and screenshot review (download artifact through GitHub or owner-provided images if needed), independent content/rights and form review, installed iPhone acceptance. No religious content, runtime flags, or production changed.

## Follow-up: owner-supplied artifact

The later successful run 51903399344 screenshot ZIP was supplied and all 24 PNGs were visually inspected. See [visual review](visual-review-2026-12-25.md) for exact scope and limitations. This supersedes the earlier inability to inspect screenshot captures; no real-device acceptance is claimed.

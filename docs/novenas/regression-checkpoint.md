# Novena regression checkpoint

Parent df925106111615fef29b933ab932175bfcd0e341: both Railway deployment statuses successful. No novena edition is approved. Source-only and empty-catalog gates remain closed.

Regression fixes: confirmations now bind to run ID, server revision and local civil date. A stale gap/restart/stop confirmation is discarded after midnight or remote progress updates. Reject conflicting equal-revision snapshots and invalid transitions out of terminal status.

Re-ran the actual repository's five pure/inventory test suites with module loading/assertions/JSON reads adapted to the connector JS runtime: progress 34; reader 24; sync 22; research 70; matched sources 66 (216 assertions). All passed. Added npm run test:novenas as a single Node entry point, including the cryptographic source integrity suite; the latter was not executed here because the connector has no Node crypto/filesystem. Git checkout from the local execution environment fails DNS resolution; no claim of real Node, full browser or database integration tests. No new dependencies, service changes or paid CI. Backend release configuration and conditional registration inspected closed.

Next release gate: acquire complete authentic published bilingual texts and validate exact bytes and provenance; actual backend tests (SQLite and PostgreSQL), Node suite and real device regression must run before activation. No new prayer text or content approval.

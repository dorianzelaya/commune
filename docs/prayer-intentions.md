# Daily Walk — Prayer Intentions

A private personal list in Daily Walk, separate from the prayer journal, routine and streak. Users can add, edit, mark answered, reopen and delete their own intentions. No public sharing, reminders, schedules, automatic prayer recording or AI processing. Answered status is entirely user-selected; it is not an assessment of prayer.

Storage: additive account-scoped table, UUID per entry, revision checks for conflicting edits, no persistent browser cache. Text limit 1,000 characters. Online writes initially. Server stores text in the existing database, not end-to-end encrypted. No production database changes until release.

Release: verify frontend build and isolated SQLite/PostgreSQL tests; then review interface. 

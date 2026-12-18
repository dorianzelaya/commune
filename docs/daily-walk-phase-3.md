# Daily Walk Phase 3: Daily Routine

Scope: optional manual daily checklist below prayer streak. Presets plus custom text, order, remove, check and uncheck. No scheduling, reminders, notifications, automatic routine completion, or changes to prayer streak.

Data: dedicated account-scoped configuration with optimistic revision, and completion rows keyed by account, date and practice. Removing a practice does not erase past completion records. Presets have stable language-neutral IDs; custom labels remain as entered. A fresh day uses the same routine and an empty checklist. Config conflicts require reloading rather than silently overwriting another device's edits. Initial limit 30 practices, 120 characters per custom label.

Initial release uses authenticated online writes, with clear retry/error behavior. Offline editing and completion queue are not included in this first increment; the existing prayer streak offline behavior is unchanged. This avoids adding a second complex conflict-resolution engine before the basic checklist is reviewed. No production changes until branch verification and release.

The Daily Routine card is placed below the streak. All 42 interface/preset keys are available in English and Spanish; custom labels are not translated. Online edits use explicit save and server-confirmed checkmarks. No new background or notification functionality.

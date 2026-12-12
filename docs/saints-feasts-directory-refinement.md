# Saints & Feasts directory refinement

Proposed on branch `review/saints-directory-index` from main at `989e50ee2fabdc578c6137c07f674cae0a672182`. The live production calendar and approved release are not changed by this branch. The most recent operational checkpoint may be newer than main; reconcile it separately rather than overwrite it from this branch.

- Search on every category, with matching approved aliases routed only to eligible articles.
- Continuous index built from all approved API pages, bound to one release; stale cursors restart once, malformed or mixed pages fail closed.
- Global locale-aware grouping; plural honorifics do not change display names; Spanish Ñ is preserved.
- Sticky search and compact letter jumps, open editorial rows, approved subtitles, existing back restoration and bottom safe-area spacing.
- Pure JavaScript checks for grouping, a 264-row synthetic data set, cursor continuity, stale-release restart and bad pagination ran in the implementation session. The equivalent Node script is `node frontend/scripts/check-saints-directory.mjs`. A scoped alias/subtitle regression was added to the existing backend test.
- Full Vite build, PostgreSQL tests, full-data mobile browser review and actual 320/390/430px screenshots are still required before merge. No live production data or release was accessed or changed.

## Visual review refinement

The first preview exposed a boxed sticky control that covered scrolling rows and a mismatched search field. Replaced it with the actual Learn/Glossary search and right-edge alphabet rail, extracted into shared components. The rail measures the real header/scrollport boundary, reserves space beside the list, supports drag and active-letter tracking, and hides during search as in Glossary. Search is in the normal scroll flow, matching Glossary. Production and main remain untouched. The original pure-helper checks are unaffected; full build and visual review of this revision remain pending.

## Landing refinement

User approved a devotional editorial landing with artwork-free treatment, date/season, approved article excerpt, and two Explore destinations. Removed the duplicate calendar shortcut and landing-only Daily Mass Readings row. The liturgy section excludes the featured celebration, but preserves distinct occurrences, obligations and reading options; Calendar and profile reading navigation remain intact. Pure helper cases passed in the implementation session; repeat with `node frontend/scripts/check-saints-landing.mjs`. Full build and mobile visual review still pending. No production data or approved artwork changed.

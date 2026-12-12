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

## Calendar refinement

The user approved larger, brighter 7px markers; a meaning-only visible legend; compact month controls; month-level season labels derived from the approved dates; and a clearer selected date/obligation section. The legend retains hidden accessible color names. The marker edges provide contrast on themes with similar fills. Pure helper checks for localized seasons, legend/grid agreement and empty data passed in the implementation session; `node frontend/scripts/check-saints-calendar.mjs` reproduces them. Calculated fill contrast at all seven theme gradient stops showed some same-color pairs below 3:1, so a light/dark double edge is included; real-device and all-theme visual validation remain pending. No calendar records, releases or data were changed.

## Selected-day hierarchy

User approved compact date/season context, one dominant principal celebration, a separate Mass-obligation panel and ruled secondary observances. SelectedDay reuses DayObservances with a scoped presentation variant; landing and profile behavior remain unchanged. The selected color is the actual approved day color, not a presumed season color. The obligation note appears only for an explicit obligatory status; a dispensation is labeled without the note. Single confirmed optional memorials avoid repeating the rank. Five pure obligation-key cases passed; full build and mobile visual review remain pending. No calendar or publication data changed.

## Selected-day contextual typography

Visual review showed the gold date competed with the principal celebration label and the day's color dot next to the season could be misread as the season color. Replaced the date/season header with one muted contextual line, removed its extra divider and kept gold for the celebration eyebrow. Calendar grid and legend retain their actual day color indicators. No data or behavior changes. Build and visual review pending.

## Celebration profile refinement

User approved the editorial profile treatment. The title appears once in the article, with approved artwork or cross fallback, grouped feast/life metadata, ruled section headings, existing prose preserved, a lighter reflection, and optional sections only when supplied. The feast link uses the published occurrence date and preserves the calendar profile. Ordinary saint-related profiles omit a redundant readings section; major non-saint celebrations retain it when the approved rank qualifies. No publication content or historical dates changed. Helper checks passed in the implementation session; `node frontend/scripts/check-saints-profile.mjs` reproduces them. Full build and visual verification pending. The preceding six design commits are already on main; this refinement is on a review branch until visually accepted.

## Saint identity and celebration distinction

Secondary saint celebrations retain their own approved article and calendar dates. The approved read API now exposes primary biography links when a primary subject has a matching approved biography with that same primary subject. The directory labels celebration articles, and profile pages distinguish celebration history from biography and display direct links to the corresponding approved biography. No data or release changes. Added a synthetic bilingual Joseph/Worker regression, including the missing-approved-biography case; execution of backend tests and visual verification remain pending. This change builds on the profile review branch.

## Landing loading consistency

On-device screenshots showed the calendar name and Explore links before the featured article completed, then a title/description layout jump. The landing resource now resolves the day and featured article as one snapshot, validates article ID and release, retries one release mismatch, and prefetches that same snapshot from Home with the stored profile. Pending requests show a localized loading message rather than a title-only feature; article failures use existing retry feedback. Five asynchronous helper checks passed during implementation; the checked-in landing script includes an additional wrong-ID assertion. Full build and real-device verification remain pending. No approved content changed.

## iPhone external reference return viewport

User reported the global navigation bar remaining raised after dismissing an external saint reference. The app shell height was based solely on 100dvh; the navbar is positioned relative to it. This matches WebKit bug 244264 (external links changing the standalone app viewport). External references and artwork links now open in a separate browsing context. A standalone iPhone/iPod-only guard captures the usable shell height before external navigation, preserves it for the same screen geometry, and rechecks on resume/resize without changing the navigation design. It suspends the override while editing and drops the baseline on orientation/width change. Six pure retention checks passed. Actual iOS WebKit behavior, including any OS-level clipping outside the DOM, requires real-device verification; full build pending. No content or database changes.

## Landing scroll reset

On returning from Calendar or Directory the history-based scroll restoration reused the landing's saved Explore position. The landing now bypasses saved position/focus restoration on re-entry, resets immediately even while loading and once the complete snapshot is ready, and discards that history entry's old saved offset. Calendar, directory and detail restoration and explicit anchors retain their existing behavior. Source checks passed; full frontend build and iPhone back-navigation testing remain pending.

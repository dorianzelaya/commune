# Commune — Master Development Checkpoint

**Checkpoint version:** 1.19

**Consolidated:** December 11, 2026 (Pacific time)

**Latest verified development work:** December 12, 2026 UTC

**Active feature:** Saints and Feasts — approved editorial rollout

**Next action:** Release the approved editorial changes through the existing GitHub-to-Railway rollout and verify production. Use the separate publication review workflow for expanded calendar coverage and optional profile fields.

> This is a cumulative development reference, not a new product specification or a certification that all described features are deployed. Preserve completed work. Reconcile this file against the latest verified repository before modifying code. Update this document at every meaningful development checkpoint.

## 0. How to use this checkpoint

Read sections 1–3 first to resume work; use the remainder as persistent design, technical and editorial context. Do not reconstruct old chat history unless an unresolved decision genuinely requires it.

### Evidence and status vocabulary

| Label | Meaning |
|---|---|
| **VERIFIED — decision** | Explicit user instruction or preference recovered from the conversation or current project instructions. This verifies the decision, not code implementation. |
| **REPORTED** | Earlier development report, test result, artifact description or assistant reconstruction. Not independently reproduced in this checkpoint session. |
| **UNCONFIRMED** | Not enough evidence to establish current implementation, approval, source-code state or exact detail. |
| **PROPOSED** | An idea, candidate design, planned change or pending instruction, not an implemented feature. |
| **VERIFIED — repository** | Direct inspection of an identified checkout or executed tests. Section 12 records the branch, base commit, local changes and test evidence. |

Sources: current project instructions; December 9 continuation conversation excerpt; December 4, 8 and 10 recovered conversation excerpts; December 11 project reconstruction and follow-up corroboration. Earlier design and technical facts for which exact original messages were not recovered are labeled REPORTED (reconstruction). Version 1.0 preceded inspection of the archive and checkout. Its earlier reports remain historical evidence. Where reports conflict, use the latest dated evidence and record the discrepancy; if actual code differs, inspect it and reconcile rather than automatically reverting it.

## 1. Current resume point (read first)

### Latest override — December 21, 2026: source-only religious content

Verified owner decision: no AI-generated religious content or translations anywhere in Commune. The novena research drafts at base `8b567ca0cd46bc38eb04091230141cae0519c502` are withdrawn; current inventory contains source leads only. See [mandatory policy](docs/religious-content-integrity.md) and [novena checkpoint](docs/novenas/source-only-checkpoint.md). Existing content audit required; no claim of app-wide verification. Next: exact historical source acquisition, matching published bilingual forms and rights review before implementation. Structural inventory checks executed in the connector's JS runtime; no production content or database changes. Earlier resume details below are historical where superseded.

The December release is active per the user's earlier local Codex verification. Railway deployed the startup and typography fixes, recorded in section 12. On December 12, the user approved the editorial redesign and refinements for code rollout. Calendar publication and production data changes still require separate approval.

| Item | Verified status |
|---|---|
| Checkout | `/workspace/commune`, branch `work`. The editorial release is based on the previously deployed commit `3bffb9a7781ec05e36e3de87ac77ea916040f4cf`. |
| Archive | `commune-saints-final-handoff (1).zip`. All 50 listed files and all 17 historical archives matched their expected SHA-256 digests. |
| Candidate data | 264 celebrations, 528 localized records, 695 identities, 745 celebration links, 485 group memberships and 350 devotional associations. |
| Calendar | 4,384 localized profile-days across 1,096 dates in 2026–2028. Both U.S. Ascension profiles match reviewed totals of 167 Sunday-transfer and 170 Thursday-retention obligation dates in each language. Manifest 06 is applied in the private projection. |
| Storage | The importer created and verified a private draft on disposable PostgreSQL 16. Each row is scoped to the archive digest. The schema currently accepts draft releases only. |
| API | FastAPI routes are mounted at `/api/v1/saints-feasts`. The feature defaults to disabled. Enabled routes read an explicitly sealed active publication snapshot. The real candidate archive remains private. |
| Frontend | Home always shows Saints & Feasts. The local redesign uses an editorial landing page, dedicated Calendar, four Directory indexes and continuous profiles. Old bookmarks redirect and unavailable dates stay within the section. Content requires an active approved release. |
| Review candidate | December 2026, both U.S. Ascension profiles, six celebrations, five identities, and 124 localized calendar rows. Review revision SHA-256 `f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d`. |
| Approval | User approved the exact December candidate and authorized its initial deployment and activation. Production activation was reported by local Codex. The user also approved the deployed layout update. Production acceptance remains pending. The archive records 90 prior consolidation checks and 176 historical prototype checks. The final baseline has 96 artwork candidates, 168 proposed unsourced slots and zero approved assets. |
| Scripture | The uploaded `commune-english-bible.csv` matches the handoff SHA-256. All 246 archived passage digests matched both edition datasets, including all eight Matthew 5 associations. Five devotional associations remain held. Live edition verification is pending. |

Use `READ-ME-FIRST.md`, `HANDOFF-INDEX.json`, `ACCEPTANCE.json` and `current/commune-open-issues-12.json`. The top-level archive has `CLAUDE-START.md` in place of the earlier resume files. Its quoted handoff remains historical with Codex now implementing under the current user's request. Use final `current/` data with its 13 already incorporated draft prose edits, four unapplied Scripture proposals and calendar manifest 06. Keep `baseline/` immutable. The loose `reference/` prototypes target the earlier 263-entry model.

### Remaining implementation sequence

1. Complete the open source checks in [the editorial review](docs/saints-feasts-december-2026-editorial-review.md) and production acceptance checks as access permits. Preserve the five devotional Scripture holds. A release for dates after December needs additional approved calendar coverage.

## 2. Product purpose and feature map

Commune is a Catholic companion application for daily spiritual life, Sacred Scripture, prayer, sacramental preparation, Catholic education and the liturgical life of the Church. The goal is comprehensive Catholic content presented through a clear, coherent interface, not an accumulation of loosely organized features. Avoid confusing navigation and feature clutter (Hallow was a comparison in prior discussions). Maintain Catholic theological, historical and liturgical accuracy in both languages.

| Area / feature | Last known status | Evidence / next consideration |
|---|---|---|
| Home | Existing | REPORTED; daily verse, date, liturgical season and shortcuts; avoid redundant Bible shortcut |
| Daily Mass Readings | Existing | VERIFIED locally in `backend/routers/readings_routes.py`; Matthew 5 correction tested against local PostgreSQL. Deployment unconfirmed. |
| Bible reader | Existing | REPORTED; preserve canonical organization and actual edition-specific Scripture |
| Bible landing | Redesign discussed | PROPOSED / final implementation UNCONFIRMED |
| Seek | Existing | REPORTED; resolver integration and stored-text issues documented |
| Traditional Prayers | Existing | REPORTED; historical design options exist; current layout unconfirmed |
| Rosary | Existing | REPORTED; removing its tab does not mean removing the feature |
| Examination of Conscience | Existing | REPORTED; prepare for confession |
| Learn landing | Reported complete | REPORTED (reconstruction); preserve accepted organization |
| Life of Jesus / His Life | Reported complete | REPORTED (reconstruction) |
| Parables | Implementation/verification reported complete | REPORTED, Dec 8; frosted-glass index |
| Teachings and Miracles | Shared implementation and checks reported | REPORTED, Dec 8; patch prepared; live deployment unconfirmed |
| Dogmas | Earlier report says committed; later open-layout redesign also discussed | REPORTED / final HEAD and exact layout UNCONFIRMED |
| Church history timeline | Patch prepared | REPORTED (reconstruction); integration unconfirmed |
| Papacy | Patch prepared | REPORTED (reconstruction); integration unconfirmed |
| Glossary | Present in checkout | VERIFIED locally in Learn and at base commit `0c8f7c2`. |
| Liturgical Year education | Present in checkout | VERIFIED locally in Learn and at base commit `0c8f7c2`. Functional Saints calendar projections pending. |
| Why We Believe | Deferred | PROPOSED; accepted name, not authorized to implement now |
| Saints and Feasts | Final handoff verified | Existing Saint of the Day route verified. Draft storage, calendar, API, bilingual frontend and publication workflow tested locally. December editorial review, staging and production activation pending. |
| Profile | Existing account/settings destination | REPORTED; keep it focused |
| My Spiritual Life | Personal spiritual dashboard discussed | PROPOSED; no implementation confirmed |

These are historical feature statuses, not a live inventory. Do not claim a feature is completed or deployed solely because a patch or mockup exists.

## 3. Navigation and product organization

### Bottom navigation

Latest recovered arrangement: **Home | Readings | Bible | Seek | Profile**. REPORTED accepted arrangement, December 8. Verify against actual implementation before changing anything.

- Remove redundant Home Bible shortcut if this accepted change is not already implemented; the dedicated Bible tab provides access. REPORTED accepted decision.
- Keep prayer, Rosary, Examination of Conscience, Saints and Feasts and Learn accessible through the established navigation hierarchy. Exact current placement must be verified rather than invented.
- Profile is for account and settings, not a dumping ground for spiritual functions.
- Personal spiritual activities may eventually live in My Spiritual Life, but this is deferred/proposed.
- Older mockups showing a Rosary tab or four tabs are historical alternatives, not the latest navigation authority.

### Learn hierarchy (recovered accepted organization)

- Jesus Christ: His Life, Parables, Teachings, Miracles.
- The Catholic Church: Dogmas, Timeline of the Church, The Papacy.
- Reference: Glossary, Liturgical Year.

Use the current labels and routes in the repository if they differ; investigate whether later decisions explain the difference. Do not add an empty Why We Believe page or implement the deferred feature just because the name was accepted.

## 4. Design system and UX decisions

**Direction:** Concept A — Editorial Library (reported accepted December 8). Commune should feel like a refined Catholic publication with an intuitive interface, not a generic dashboard. Preserve established components and theme behavior.

| Element | Direction |
|---|---|
| Colors | Existing liturgical color themes and gradients; deep burgundy, navy and purple appear in historical designs. Gold accents, cream/light text and restrained supporting tones. Do not replace dynamic themes with a fixed purple palette. |
| Typography | Elegant serif headings; readable, appropriately sized supporting text. Clear editorial hierarchy. |
| Navigation | Existing crystal-glass/frosted-glass aesthetic; retain behavior and consistency. |
| Lists | Open editorial rows, subtle separators, obvious tap targets and chevrons where appropriate. |
| Cards | Use selectively, not for every element; avoid excessive containers, borders and repeated tiles. |
| Art | Selective, meaningful Catholic artwork; distinguish design previews from licensed production assets. |
| Organization | Clear section grouping, compact but readable spacing, scannable information, minimal redundant destinations. |
| Interaction | Consistent patterns across closely related screens; use appropriate exceptions for content type. |

Exact colors, font families, spacing tokens, breakpoints, CSS classes and current components are UNCONFIRMED; inspect theme files. The prior illustrative purple/plum/gold/cream swatches were not production tokens.

### Earlier prayer and Home mockups (historical references, not final approval)

Recovered library descriptions included burgundy Home layouts (date, liturgical label, Scripture quotation, today's readings, quick access and devotional links), navy prayer lists, and gold/cream accents. Traditional Prayers mockups explored Daily Prayers as a primary entry, Foundations of Faith (Creeds, Acts, Penitential), and Prayers & Devotions (Marian, Holy Spirit, Eucharistic, Saint Prayers, Divine Mercy, Devotional, Litany). Some designs used images or tile grids; other designs used clean open lists. Do not treat those mockups as proof of implementation or override later Editorial Library choices.

### Design and product exclusions

- Do not restart or redesign completed areas without a justified problem and examination of the current screen/source.
- Avoid repetitive square image tiles, heavy card grids, excessive borders and clutter.
- Do not duplicate navigation destinations unnecessarily or create placeholder sections solely for hypothetical features.
- A previous Bible redesign was scrapped before returning to actual Bible screens. It is not the baseline.
- Give previews and visual examples when useful, especially for real design decisions; user later said to continue the Saints work without previews. Do not make previews a prerequisite for research/importer work.
- Label previews as conceptual, not screenshots of the current implementation.

## 5. Technical architecture and repository facts

| Detail | Recovered value | Evidence |
|---|---|---|
| Repository | `dorianzelaya/commune` | REPORTED (reconstruction), URL/permissions/current HEAD not inspected |
| Local checkout | `~/catholic-companion` | REPORTED (reconstruction); verify path on Mac |
| Frontend | React / Vite | REPORTED (reconstruction) |
| Deployment | Railway | REPORTED (reconstruction); live environment unverified |
| Learn component | `frontend/src/pages/Learn.jsx` | REPORTED; Dec 8 patch references Learn.jsx |
| Learn styles | `frontend/src/styles/learn.css` | REPORTED; Dec 8 patch references learn.css |
| Shared Scripture index | `SCRIPTURE_INDEXES` | REPORTED (reconstruction); check current symbol and data shape |
| Scripture resolver | `services.resolved_segments(reference, source)` | REPORTED (reconstruction); verify module path and signature |
| English Bible | Douay-Rheims, described in recovery as original Douay-Rheims | REPORTED; exact edition/export metadata needs verification |
| Spanish Bible | Torres Amat (1884 in Dec 10 mapping report) | REPORTED; actual dataset metadata needs verification |
| Supported languages | English and Spanish | REPORTED; maintain bilingual parity |
| Backend framework, DB engine, schema, API routes, authentication | Not established in recovered context | UNCONFIRMED; inspect code |

### Historical Git references (not current HEAD)

- `1913fd8` — a December 8 report identified this as main/base including overlay + glass. The Teachings/Miracles patch was prepared against this base. REPORTED, not freshly checked.
- `2c37bbc` — the earlier December 11 reconstruction attributed this to a Dogmas commit and clean working tree. Follow-up search did not corroborate this SHA and surfaced `1913fd8` instead. UNCONFIRMED; neither SHA should be assumed latest, and absence from retrieved excerpts is not proof it does not exist.
- Suggested historical commit messages: `Refine Parables dropdown with floating frosted glass`; `Extend Scripture index design to Teachings and Miracles`. Actual commit IDs and whether commits were pushed are unconfirmed.

Initial inspection commands (suggested safe read-only workflow, not prior commands or proof of success):

```bash
cd ~/catholic-companion
pwd
git status --short --branch
git branch --show-current
git log -5 --oneline
git remote -v
```

Do not run reset, clean, force-push, migrations or overwrite local changes blindly. If the working directory or branch is different, identify the actual checkout first. Do not assume current repository write permissions.

## 6. Learn — Scripture indexes and Dogmas

### Shared Parables, Teachings, Miracles design

| Index | Entries (reported) | Default category |
|---|---:|---|
| Parables | 37 | The kingdom |
| Teachings | 41 | Sermon on the Mount |
| Miracles | 35 | The sick healed |

- REPORTED: Parables implementation and verification passed; `Learn.jsx` and `learn.css` changed; floating frosted-glass dropdown accepted.
- REPORTED: `teachings-miracles-index.patch` against `1913fd8` modified only `Learn.jsx` (+31/-11) and generalized the Scripture index pattern to all three topics; 105 checks passed.
- REPORTED: subsequent navigation patch passed 18 checks (count from Dec 11 reconstruction); exact final patch/commit unconfirmed.
- VERIFIED — decision (Dec 8 user instruction): On fresh Learn → section entry, reset to default category. Only on returning from the Bible restore the prior selected category and scroll position. Each index must have independent state. Do not persist a previous category on ordinary fresh entry.
- Do not alter Dogmas/Papacy to force them into the same Scripture-index pattern. Preserve unrelated routes and features.

### Dogmas

REPORTED accepted/proposed design direction: retain expandable categories/accordions, use a lighter open layout, place the dogma definition before artwork in detail pages, retain artwork attribution and historical/Scripture connections. Implementation and deployment of the latest design remain unconfirmed. Do not reapply old patches without inspecting the current version.

## 7. Bible and Scripture correctness

### Canon and reader navigation

Preserve the reported Bible → Testament → Book → Chapter → Scripture flow. Catholic canon: 73 books (46 Old Testament, 27 New Testament). The earlier organization used 5 Pentateuch, 16 Historical, 7 Wisdom and 18 Prophetic books; New Testament: 4 Gospels, Acts, 21 Letters and Revelation. The grouping taxonomy is the app's organizational convention, not a requirement that every Catholic edition use identical categories. Verify actual book identifiers and ordering before migration.

The Bible landing proposals included Continue Reading, side-by-side Testaments, Bible-specific search, saved verses and reading history. These are not confirmed deployed. Additional Bible translations and a translation selector were postponed; preserve English Douay-Rheims and Spanish Torres Amat until the user authorizes changes. Do not assume that a modern reference maps identically to either export.

### Resolver history (December 4 and later)

User-reported December 4: resolver integrated into Seek and Daily Readings; 77 backend tests passed; zero blank results through fallback. Earlier report also described browser-flow testing. These are historical reported results, not current regression results.

| Source | Total | Verified in earlier report | Unconfirmed | Refused |
|---|---:|---:|---:|---:|
| Daily Readings | 1,636 | 1,509 | 119 | 8 |
| Seek | 775 | 764 | 11 | 0 |

Later English correction package reportedly passed 102 tests (not confirmed installed/pushed at that checkpoint). Recovered corrections (REPORTED reconstruction):

- Filter verse-zero editorial headings; they must not appear as Scripture.
- Account for Psalm numbering differences; citation labels must agree with the text shown.
- Correct Sirach 17:20–24 to the appropriate Douay-Rheims passage. Exact mapped range must be checked in source data.
- Correct 96 incorrect Seek passages; recover 24 previously empty Daily Readings; correct 11 invalid citations.
- Flag incomplete/unconfirmed mappings. A nonblank fallback result does not establish correctness.
- Wire the resolver into actual application functionality, not just isolated tests.

Open concerns: Tobit chapters 2 and 12; unconfirmed fallback behavior; stored Seek text retrieval; Psalm citation-numbering consistency; audit of replacement Spanish Scripture dataset; current production wiring and deployment. Do not silently treat fallback results as verified or rewrite Bible text to make citations match.

### Matthew 5 — verified local correction

| Source or edition | Light-of-the-world passage |
|---|---|
| Modern NABRE / Daily Readings citation | Matthew 5:14–16 |
| Commune shared / original Douay-Rheims | Matthew 5:15–17 |
| Torres Amat 1884 | Matthew 5:14–16 |

The modern mapping preserves the transposed Beatitudes at 4–5. Modern 13 covers shared 13–14, modern 14–33 corresponds to shared 15–34, and modern 34–35 covers shared 35. Shared 13–14 serves as one Torres Amat row at 13, shared 15–34 corresponds to native 14–33, and shared 35 serves native 34–35 in order. The editions realign at 36. The Spanish reader exposes edition labels and shared navigation addresses. Saved verse IDs and the curated and lectionary citation conventions retain their existing semantics.

Affected English Daily Readings use complete verified local text when available, with the existing cached fallback and verification flag if the English table lacks the requested rows. Affected Spanish Daily Readings and Seek bypass older text caches. The Spanish reading response covers affected first requests as well as cached dates. These corrections require no Bible data rewrite or production migration for local verification.

The checked-in Spanish gzip matches the handoff hash `c91e8d6736212eb1aa04b10e379a1c3dcd7649396f3cdaf21eddd75bf2e1e49c`. The uploaded `commune-english-bible.csv` matches the handoff hash `62e6c8694784299e1838a580647926bdc1b49b96129dc048876e6dddc02720a0` and contains 35,856 unique verse addresses across 73 books. The two exact edition datasets reproduce the 246 archived passage digests in each language, including all eight Matthew 5 associations and the held Angela Merici association. The Matthew 5 regression cases cover the whole chapter. Production-edition verification remains pending. Earlier chapter-wide comparison also used an independent original Douay transcription and a NABRE transcription of the USCCB chapter. [Douay source](https://github.com/janvier-s/original-douay-rheims/blob/5bcc57fa20aae5acdc494c13b047b6287fec0b29/bible/raw/matthew.json) · [NABRE source](https://github.com/nirmalben/bible-nabre-json-dataset/blob/21c540729f200731ffad6f2cdebad84a107a2d5c/generated_data/books/Matthew.json)

## 8. Saints and Feasts — product, data and editorial history

### Scope

The feature is intended to be a Catholic reference and devotional resource beyond Saint of the Day: searchable directory, feast/memorial information, calendar integration, bilingual profiles, patronage where supported, spiritual reflections, related Scripture, artwork and links to existing Commune features. These are planned capabilities, not a claim that current screens or APIs exist.

### Data model decision

Separate **permanent identities** (individual saints, other supported holy persons and permanent entities) from **celebrations** (feasts, memorials, grouped saints and other liturgical celebrations) and **calendar occurrences** (dates under calendar/precedence/regional rules). A group of martyrs, a movable feast or a repeated annual date must not automatically generate a new unique saint biography. Support reuse and cross-references without duplicating permanent identities. Exact table names, fields, cardinality, IDs and migration choices must be taken from the handoff and repository, not invented here.

The draft import verified the final 695 permanent identities and 264 celebrations. The provider baseline covers 1,096 dates and 1,441 occurrences. Its 755 primary occurrences without an editorial match retain their provider IDs and bilingual source records. The 106 proposed operations are staged separately for the calendar projection phase.

### Content requirements

- English and Spanish content with accurate Catholic terminology; editorial review in both languages.
- Biography/summary appropriate to the actual identity or celebration, spiritual significance, original reflections, historically appropriate sources, devotional Scripture and relevant Commune connections.
- Distinguish historical evidence, traditional accounts and uncertain details; do not invent facts, patronages, titles, dates, canonization claims or quotations.
- Use official or authoritative Catholic and liturgical sources for calendar/doctrine; record sources and relevant calendar scope. Do not equate devotional Scripture associations with official Mass readings.
- Scripture must resolve to Commune's actual editions. Hold uncertain references rather than silently publish inaccurate text.
- Preview artwork and candidate lists do not grant usage rights. Verify licensing/public-domain status, image attribution and usable asset source separately.
- Targeted editorial review, semantic Scripture screening, prototype checks and package checksum validation are different from comprehensive historical certification, final publication approval and production acceptance.

### Development progression (reported)

| Stage | Progress / outcome |
|---|---|
| Initial pilot | 7 entries |
| Batch 4 | 68/263 |
| Batch 5 | 93/263 |
| Dec 9 | Batch 6 was the then-current task; superseded by Dec 10 |
| Dec 10 initial package | `commune-saints-implementation-01.zip`; 263 celebrations initially; 176/176 offline checks; 65 production criteria pending |
| Review Pass 5 | Six regional Ascension variations, 2026–2028; 123/123 validations, 6/6 localized profiles, 2,180 unaffected records |
| Pass 7 | `commune-saints-content-review-07.zip`; all 1,096 dates checked across both languages and both Ascension profiles; national review substantially complete; local diocesan variations and comprehensive daily reading verification still outstanding |
| Pass 8 | Structural screening of all 264; not final approval |
| Pass 9 | `commune-saints-content-review-09.zip`; 49/264 targeted additional bilingual editorial reviews; 8 text-field corrections across 6 celebrations |
| Intermediate Pass 10 | `commune-saints-content-review-10.zip`; 104/264 individually reviewed, 160 remaining at that point; 350 Scripture semantic reviews still pending; 114 artwork candidates |
| Later Pass 10 | All 264/264 targeted bilingual editorial reviews complete (Dec 10 18:49 UTC); supersedes intermediate 104/264 status |
| Pass 11 | All 350 devotional Scripture associations screened; five held (Dec 10 19:32 UTC) |
| Final package | Dec 10 19:36 UTC; cumulative handoff, approx. 4.1 MB, 90 consolidation checks and 50 checksums; no repository/database changes or deployment approval |

The user requested larger batches and one cumulative handoff to reduce conversation limits and repeated context. Retain the final cumulative archive rather than treating intermediate versions as current. The verified filename and current paths are recorded in section 1.

### Specific corrections and unresolved items

- Sixtus II and companion martyrs: recovered prior decision retained Sixtus II, Agapitus, Felicissimus, Januarius, Vincentius, Magnus and Stephanus; Quartus excluded pending stronger evidence. REPORTED reconstruction; verify in final source record before publication.
- Saturday memorial of the Blessed Virgin Mary added as proposed celebration 264. Apply actual liturgical eligibility/precedence rules; not a blanket mandatory weekly memorial.
- Proposed Scripture changes reported Dec 10 (not automatically approved): Korean Martyrs — Acts 8:4–6; Philip and James — John 14:6–10; Camillus de Lellis — Matthew 25:35–40; Damien of Molokai — Matthew 25:35–40.
- Five Scripture associations held pending corrections/approval. Their complete IDs and dispositions must come from the final archive; do not infer that the four proposed changes equal the held set.
- Papacy cross-reference IDs, local/diocesan variations, full daily readings verification, artwork selection/licensing, historical/content approval, API/calendar wiring, frontend, acceptance testing and deployment remain pending.

## 9. Implementation workflow and historical Claude handoff

Codex is the current implementation agent. The Claude workflow below is retained for historical context. The current user request and `AGENTS.md` govern approval and implementation.

### Roles and constraints

- User: sets product direction, approves design and changes, reviews results and tests the application.
- ChatGPT: maintain continuity, research Catholic material and sources, design UX, prepare content and precise implementation instructions, review Claude's work and identify concrete problems.
- Claude: inspect actual repository, propose implementation, prepare patches/scripts/tests, report changed files and evidence. Regular Claude chat was used, not Claude Code (REPORTED). Historical GitHub access was read-only; verify actual present permissions.
- User/local checkout/GitHub/Railway: apply and review changes, commit/push and deploy as appropriate. Do not claim Claude or ChatGPT performed writes without evidence.

The user wants eventual phone-friendly direct changes/pushes without manually executing Mac Terminal commands. This was a goal, not a confirmed available capability.

**VERIFIED — decision (Dec 8):** when Terminal commands are needed, provide all necessary commands together in one response, with prerequisites and explicit stop conditions; do not drip-feed them. Avoid forcing repeated confirmation just to get the next command. For risky operations, preserve review/approval boundaries. Give precise actionable prompts for Claude or Codex, not generic advice.

### Claude handoff workflow

1. Start from current checkpoint, actual repo/branch and the latest cumulative artifact. Use smaller context reports and avoid resending obsolete packages.
2. Give Claude a self-contained task, scope exclusions and acceptance criteria. Require it to inspect existing implementation before editing.
3. Require changed files, patch or installation instructions if read-only, concrete test commands/results, unresolved issues, and whether changes were actually committed, pushed or deployed.
4. Review the report and code/test evidence for correctness, including bilingual data, real integration, navigation state, regressions and unintended changes. A successful build alone is not enough.
5. Apply approved corrections through actual available tooling. Keep a single cumulative checkpoint and update with precise status, not a vague “done.”

Historical Dec 11 reconstruction recommended Claude Opus with Thinking enabled and High effort, Extra High for difficult migrations/resolver/final audits. The recovered final Dec 10 offline handoff itself did not specify a Claude setting and reported no Claude credits used for prototype work. Treat those model/effort suggestions as optional historical recommendations, not required configuration or an indication Claude already ran. Actual model availability and access are unconfirmed.

### Ready-to-use next Claude prompt (newly synthesized, not the original)

> Continue the existing Commune Catholic app; do not redesign completed features. Read `COMMUNE_MASTER_DEVELOPMENT_CHECKPOINT.md` and inspect the attached latest cumulative Saints & Feasts final handoff. Start with a read-only inventory of the actual repository (branch, HEAD, working tree, frontend/backend architecture, existing resolver and data models). Verify the archive manifest/checksums and identify any missing or superseded files. Reconcile discrepancies with the checkpoint; do not assume reported tests or commit hashes represent the current source.
>
> Focus first on Matthew 5. Verify the reported modern/Torres Amat 5:14–16 versus Commune English 5:15–17 mapping against the actual exports, determine the chapter-wide mapping, and design or implement regression tests covering actual consumers (Bible reader, Daily Readings, Seek, saved verses and Saints). Do not rewrite Bible text or add a single hardcoded offset. Report the actual affected files and test evidence, unresolved mappings and what should happen next. If the archive is missing or access is read-only, say so and provide the appropriate patch/test instructions rather than claiming changes were applied. Do not import data into production, publish unapproved content, commit/push or deploy without the appropriate approval. Preserve existing UI, navigation behavior, English/Spanish compatibility and unrelated features.
>
> Return a concise implementation report and the complete necessary Terminal command sequence together if local execution is required. After the resolver milestone is verified, proceed through the documented schema/importer, API/calendar, frontend, approval and acceptance stages, updating the checkpoint at each meaningful milestone.

## 10. Non-negotiable operating preferences and prior mistakes

| Problem to avoid | Required behavior |
|---|---|
| Long chats lose context | Use the master checkpoint and one cumulative handoff; keep concise durable updates |
| Old decision overrides new one | Prioritize most recent verified decision; reconcile conflicts with code |
| Restarting work already completed | Inspect repository and latest handoff before starting |
| Inaccurate historical or Catholic content | Source-check, distinguish uncertainty, retain approval gates |
| Incorrect Bible verse due to edition differences | Validate actual exported text, references, and regression coverage |
| Resolver tests pass but app is wrong | Test real integration and browser/user flow, not just isolated resolver |
| Fallback masks wrong content | Distinguish availability from semantic correctness |
| Scripture index state leaks | Reset on fresh entry; restore only on Bible return; state independent by index |
| Treating celebrations as unique saints | Maintain identity/celebration/occurrence distinction |
| Overly card-heavy or image-heavy UX | Preserve Editorial Library design; meaningful selective artwork |
| Redesign from imagined screens | Inspect actual screen and code; label previews correctly |
| Duplicate navigation / empty future areas | Preserve clear information architecture; defer nonapproved features |
| Research/patch described as live production | Distinguish proposed, reported, verified source, tested, applied, committed, pushed, deployed and approved |
| Many redundant intermediate ZIPs | Keep cumulative artifact and compact resume instructions |
| Piecemeal Terminal steps | Provide complete command sequence together |
| Inventing technical details | Report missing architecture/paths and inspect source |

## 11. Persistence, maintenance and conversation handoff

**This file is the single master continuity document.** Save it in the Commune repository (recommended root filename as given) and upload the same version to the ChatGPT Commune project's files/sources so future chats can access it. If using Claude Projects, provide the same current file there. The chat session that created this document cannot by itself verify that those uploads or commits occurred. Do not maintain divergent copies without synchronizing the current checkpoint version.

The earlier conversation proposed `PROJECT_STATE.md`, `DESIGN_SYSTEM.md`, `DECISIONS.md`, `ROADMAP.md`, `CLAUDE.md` and `AGENTS.md`. Their creation is unconfirmed. This master consolidates the information into one file for now; separate files may later link to it if actually needed. Do not create redundant documents just to satisfy a proposed naming scheme.

### Start a new chat with this prompt

> Continue development of Commune using the latest `COMMUNE_MASTER_DEVELOPMENT_CHECKPOINT.md` in this project and the latest verified repository/handoff. Read the current resume point first, preserve prior decisions, and distinguish verified code from reported or proposed work. Do not restart completed features. Identify any discrepancy or blocker, then continue the current implementation task. Update the checkpoint with actual progress, evidence and next action before the conversation ends.

### Update protocol

At each substantial milestone, update sections 1–2 and 12, plus the affected design/technical section. Retain earlier evidence as history, not competing current instructions. Record exact date, branch/commit, changed files, tests actually executed and results, artifact version/checksum, migration/production state, user approval status, unresolved issues and single next action. Never mark a stage complete merely because it was suggested. Keep historical exclusions and constraints unless the user explicitly reverses them. If another agent changes the repository, inspect its diff/status and reconcile the checkpoint rather than guessing.

## 12. Current record and future entries

### 2026-12-11 — v1.0: consolidation

- Consolidated the Dec 11 reconstruction, project instructions and accessible Dec 4/8/10 excerpts into one Markdown document.
- Confirmed explicit user preferences for full Terminal sequences and Scripture navigation-state semantics from recovered user messages.
- Corroborated the latest reported Saints final handoff totals and distinguished targeted review from publication approval. Added offline/production distinction (176/176 offline checks vs 65 pending production criteria), regional calendar review history and held Scripture associations.
- Corrected earlier overconfidence around Git SHA `2c37bbc` and final archive basename: both require verification. `1913fd8` is a corroborated historical report, not current HEAD.
- No application code was inspected, changed, tested, committed, pushed, migrated or deployed in this consolidation session. The handoff ZIP was not recovered or opened. Current production state remains unknown.
- Next: locate latest cumulative archive and inspect actual repository, then verify Matthew 5 mapping and run regression coverage before data-layer integration.

### 2026-12-11 — v1.1: checkout, handoff and Matthew 5

- Verified the clean local baseline on `work` at `2158fa0c8b7b4c77407f7f3a7fa0649e30822159` with origin `dorianzelaya/commune`. Both historical commits `1913fd8` and `2c37bbc` are present. The checkout also contains later Papacy, Timeline, Glossary, Liturgical Year, Prayers, Examination and Rosary work. `frontend/src/components/NavBar.jsx` confirms Home, Readings, Bible, Seek and Profile. `frontend/src/pages/Saint.jsx` uses existing Readings endpoints. The final handoff still needs a dedicated storage model and API.
- Confirmed FastAPI and SQLAlchemy in `backend/main.py`, `backend/models.py`, `backend/database.py` and `backend/routers/`. This project uses standalone guarded maintenance scripts under `backend/migrations/`. PostgreSQL is used for the app's database features. Papacy records are in `frontend/src/data/popes.js`. The importer still needs to verify the 19 Papacy candidate matches.
- Verified archive SHA-256 `651eac853f609eae278758531e7426f38a58257b0a6435a867d63248dbc767a8` and the final manifest totals. This replaces the older 65-gate and 114-artwork figures for the final package. The five held associations are Angela Merici, Philip and James, Camillus de Lellis, Damien of Molokai and the Korean Martyrs. All four proposed citation edits remain unapplied.
- Added root `AGENTS.md` and this checkpoint. Updated `backend/scripture/verse_map.json`, `backend/scripture/spanish.py`, `backend/services.py` and the Readings serving path. Added regression coverage for the two resolver layers, actual Torres Amat rows, English passage boundaries, cached and first-request readings, reader blocks, Seek and saved verses.
- Baseline backend run with SQLite defaults reported 516 passed and 26 PostgreSQL cases skipped. Full post-change suite with a disposable PostgreSQL server reported 572 passed. Four local HTTP smoke requests against PostgreSQL covered the Bible reader, English and Spanish Daily Readings, and Spanish Seek. Node 22 Vite build passed with a bundle-size warning. Saved-verse checks passed 62/62 and verse-address checks passed 37/37.
- No commit, push, deployment, production migration, content import, publication or activation. Next action is the draft schema and guarded importer on disposable PostgreSQL. The exact handoff English CSV, 73 production acceptance criteria, approval decisions and the open issues in the final archive are still pending.

### 2026-12-11 — v1.2: draft storage and guarded import

- Added `backend/migrations/saints_feasts_schema.sql`, `backend/migrations/saints_feasts_handoff.py` and `backend/migrations/import_saints_feasts.py`. The private `saints_feasts` schema stores identities, celebrations, occurrences and translations under the archive digest. It preserves provider and source identifiers, identity-only records, Scripture evidence and the review status of proposed changes. Approval and publication remain future stages.
- Compared the current 264 celebrations with the preserved 263-entry baseline. The Saturday memorial links to the preexisting Mary identity. Verified the 13 already-incorporated prose edits, 528 localized celebrations, 1,390 entity names, 745 celebration links and 485 group memberships. All 350 devotional Scripture links were staged as draft candidates, with five blocked. The four proposed reference changes remain unapplied.
- Imported all 2,192 bilingual raw calendar rows and 1,441 provider occurrences. Verified the preconditions for 106 pending operations against both raw languages. The 62 Saturday additions, two suppressions and 42 restricted classifications are staged as proposed. The national and regional projections are pending.
- The CLI requires an explicit `SAINTS_FEASTS_DATABASE_URL`. In a disposable database use `python backend/migrations/import_saints_feasts.py "$archive" --archive-sha256 "$digest" --write-plan "$plan"` to prepare the read-only plan. Use `python backend/migrations/import_saints_feasts.py "$archive" --apply "$plan"` for reviewed local staging. The plan checks the archive digests, schema and dedicated target fingerprint. Apply is transactionally locked and rechecks the plan before writes. Repeated apply verifies the stored release and returns a no-op. The tested archive SHA-256 remains `651eac853f609eae278758531e7426f38a58257b0a6435a867d63248dbc767a8`.
- Added `backend/tests/test_saints_feasts_import.py`. Set `SAINTS_FEASTS_TEST_ARCHIVE` to the final ZIP and use a disposable `PGTEST_URL` with permission to create test databases for its full integration coverage. The full suite passed **583 tests**, including 11 importer tests covering digest checks, exact draft counts, repeated imports, second revisions, rollback, stale plans, competing writers, database constraints and schema drift.
- Draft staging and verification used disposable PostgreSQL 16. The production PostgreSQL major version and exact handoff English CSV remain unverified. No production database was accessed and no commit, push, deployment or publication occurred. Next action is the calendar projection phase and release-gated API.

### 2026-12-11 — v1.3: calendar projection and release-gated API

- Added `backend/saints_feasts/calendar.py` and `backend/migrations/project_saints_calendar.py`. This private review path reads the staged release through a read-only PostgreSQL transaction. It verifies and simulates all 106 operations against both languages after selecting the full regional record. It applies the six Thursday-profile substitutions, retains the excluded January 22, 2028 date, and preserves the staged raw rows. The CLI uses `SAINTS_FEASTS_DATABASE_URL` and takes the archive digest as its release argument. `--write-review` can save the private output for inspection.
- Verified 4,384 localized profile-days, 157 Sundays in each profile, and 167/170 obligation dates in each language. Honolulu 2026 remains obligation-only with 54 dates. Restricted commemorations, Triduum rites and Mass selections carry separate metadata. All Souls choices remain unselected. The 2028 Year C alternate remains held and is rejected by the public calendar shaping function.
- Mounted `backend/routers/saints_feasts_routes.py` through `backend/main.py`. The seven routes cover status, search, identity detail, group members, celebration detail, calendar day and calendar month. The feature defaults off and uses `SAINTS_FEASTS_ENABLED=1` only with an active approved snapshot. `backend/migrations/saints_feasts_publication.sql` defines the separate publication store, which stays inactive until a sealed release is explicitly selected. Sealed snapshot rows are immutable. The API queries the publication store without joining to staged draft tables. It returns `no-store` and binds pagination to the normalized query and release ID.
- A synthetic approved snapshot exercised all six content routes alongside the real imported draft in a disposable database. Draft-bypass queries and headers disclosed no candidate data. Snapshot approval and activation are separate from the normal app startup and draft import. Preparation of a production-reviewed snapshot remains pending.
- Added `backend/tests/test_saints_feasts_calendar_api.py`. The full backend suite passed **592 tests** on disposable PostgreSQL, including nine new calendar/API tests. The Node 22 production build passed with a bundle-size warning. The existing saved-verse and address checks passed 62/62 and 37/37.
- No production access, content approval, activation, commit, push or deployment. The exact English CSV and all 73 production acceptance criteria remain pending. Next action is the gated frontend integration, using the current `/saint` route when the feature is unavailable.

### 2026-12-11 — v1.4: gated bilingual frontend

- Added `frontend/src/pages/SaintsFeasts.jsx`, subviews in `frontend/src/pages/saintsFeasts/`, and the release and resource client in `frontend/src/saintsFeasts.js`. Home checks status before replacing its shortcut. Deep links fall back to the legacy `/saint` view when a release is unavailable. Navigation keeps date, jurisdiction profile, filters and pagination in the URL, restores list focus and scroll when returning, and restarts stale pagination when the release changes.
- The frontend uses the existing language context, theme tokens, bottom navigation and Bible reader. It uses server-approved content and shared Scripture addresses. The new feature adds no draft archive, editorial fixtures or external image fallback to the bundle. The service worker skips Saints & Feasts API requests so cached status cannot outlive activation or rollback, including with a same-origin API proxy.
- `VITE_API_URL` can point a local build at a test API or be empty for a same-origin preview. The deployed default API address is the existing one. Local verification used the actual release API against disposable PostgreSQL, with synthetic sealed snapshots and stubbed legacy feeds on loopback. No publication-grade assets or content were approved for the real release.
- Passed 12 mobile Chromium scenarios at 390px and 320px. Coverage included gated Home and deep links, civil-date rollover, leap-day navigation, both Ascension profiles, directory search and paging, focus on Back, group membership, Scripture return, release switching, Spanish theme rendering, request recovery and cache isolation. The Node 22 build succeeded with the existing bundle-size warning. All 99 saved-verse and Scripture address checks passed. Scoped lint checks passed using the installed ESLint 8 runner with explicit rules. The normal lint command still encounters the repository’s ESLint 8/config mismatch.
- All changes remain local and uncommitted. Production acceptance, the reviewed publication workflow, the exact English export and physical phone testing remain pending. Next action is to prepare the first reviewable release and verify it in staging.

### 2026-12-11 — v1.5: reviewed publication workflow and December proposal

- Added `backend/saints_feasts/release_review.py` and `backend/migrations/publish_saints_feasts.py`. Read-only preparation verifies the original archive against the imported draft and builds the exact public-shaped snapshot. The manifest names each included celebration, identity, source and relationship. It requires all applicable calendar operations in the selected months. Sealing binds the source, content revision, target database and schema to the recorded approval. It leaves the activation pointer untouched.
- The publication schema now records approval receipts and an append-only activation history. An independent activation authorization is bound to the exact pointer change and prior event. Late retries after a switch or rollback are refused. Scripted changes use a locked transaction, including the audit write, and support rollback to an earlier sealed release or to the legacy experience.
- Prepared revision `f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d` from the actual handoff using `docs/saints-feasts-december-2026-review-selection.json`. It covers both U.S. profiles and both languages for December 2026, including the Immaculate Conception, Juan Diego, Damasus I, Our Lady of Guadalupe, Christmas and the Holy Family. The private packet is `/workspace/work/saints-first-release/december-2026-review.json`. All six celebration records, five identities and 124 localized calendar rows are pending review. No Scripture, reading options, artwork, aliases, group rosters, patronages or papacy links were included in this proposal. The unapproved Saturday memorial was excluded.
- Passed all **598 backend tests** on disposable PostgreSQL, including six new publication tests. They cover private preparation, approval scope, unchanged data on refused operations, exact December API output, a separate activation guard, switching, rollback and failure during an activation transaction. The standalone CLI also passed a seal, activate and deactivate rehearsal on a separate disposable database using test-only approval records. The actual pending-review database has no publication schema or active release.
- No production access, content approval, activation, commit, push or deployment. The exact English CSV, physical phone test and 73 production acceptance criteria remain pending. Next action is the bilingual editorial and calendar review of the December packet followed by authorized staging.

### 2026-12-12 UTC — v1.6: editorial evidence and exact-candidate mobile rehearsal

- Rechecked all 50 archive manifest digests on branch `work` at base `2158fa0c8b7b4c77407f7f3a7fa0649e30822159`. Added `docs/saints-feasts-december-2026-editorial-review.md`. Compared the six English and Spanish celebration texts and checked the five identities, 124 localized calendar rows and selected links against the unchanged snapshot digest from v1.5.
- Verified the four limited commemorations and the principal December dates against the U.S. *Roman Missal*. Cross-checked the Nativity and Holy Family narratives against a NABRE copy. The archive records a prior annual-calendar check. The workspace blocks the exact annual USCCB PDF and the candidate's USCCB, Holy See and New Advent links, and its published network configuration refused adding these public hosts. Remaining source checks are listed by celebration in the review.
- Passed seven mobile Chromium scenarios on the exact candidate at 390px and 320px. Covered the English and Spanish Home switch, local-date Today, details, all six December obligations, the four limited commemorations, directory, profile selection, the legacy link for a date outside December, and return to the legacy experience after test deactivation. The disposable test database finished inactive. The private pending-review database was untouched.
- Reran the full backend suite using the final handoff and a separate disposable PostgreSQL cluster. All 598 tests passed, with four dependency deprecation warnings.
- No app code changes in this review, no editorial approval, and no production access, commit, push, deployment or activation. The exact English export, physical phone verification and 73 production acceptance criteria remain pending. Next action is to close the remaining source checks and record the editorial decision before authorized staging.

### 2026-12-12 UTC — v1.7: exact English Scripture export verified

- Verified the newly uploaded `commune-english-bible.csv` against the original handoff checksum on branch `work` at base `2158fa0c8b7b4c77407f7f3a7fa0649e30822159`. Reproduced all 246 archived passage digests in each language from the exact English and Spanish datasets. Verified 12 Matthew 5 mapping cases and the exact Daily Readings text for modern 5:14–16 in both editions. The export remains in the attachments area.
- Passed 419 focused Scripture tests and five local HTTP smoke requests using the exact English Matthew 5 rows and the checked-in Spanish text in disposable PostgreSQL. These covered English and Spanish Daily Readings, both Bible readers and Spanish Seek. The Saints & Feasts release and the five devotional holds were unchanged.
- Read-only requests to the public Railway app and API were blocked by the workspace network, so live availability and edition data remain unverified here. After the approved web build and active release are live, the online Home screen refreshes release status on open or return to the foreground. Publication still depends on the editorial decision, authorized physical-phone staging, calendar coverage for the launch dates, and explicit production approval. No commit, push, deployment, or activation.

### 2026-12-12 UTC — v1.8: approval recorded and launch date coverage verified

- Recorded the user's approval of revision `f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d`. Regenerated the original packet on the local review target and obtained an exact match. Sealed the snapshot with the user's approval reference, verified the receipt, and prepared the local activation plan. The local review target remains inactive. The private approval and plan are in `/workspace/work/saints-first-release/`.
- Added an optional date scope to the status endpoint and used it for the Home shortcut. An uncovered date keeps Saint of the Day on Home and covered dates use Saints & Feasts. Direct links into the approved archive remain available while the revision is active. The release digest and publication schema are unchanged.
- All 598 backend tests passed on disposable PostgreSQL with four dependency deprecation warnings. The Vite build passed with its bundle-size warning, and both frontend Scripture check scripts passed. Eight mobile Chromium scenarios passed with the exact revision on the separate disposable test database. They include Home returning to Saint of the Day when the phone moves into January and returns to the foreground. The test database finished inactive.
- GitHub recorded the latest successful Railway deployment at `2158fa0c8b7b4c77407f7f3a7fa0649e30822159` on December 9 UTC. The visible deployment history lists `amused-exploration / production`. The workspace blocks direct Railway access and has no HTTP preview portal. Next action is obtaining a reachable Railway staging target for the physical-phone test. Prepare the production activation plan separately on the verified production database. No commit, push, Railway deployment or live activation occurred.

### 2026-12-12 UTC — v1.9: existing Railway rollout selected

- The user directed that Commune use the established GitHub push and Railway rollout, with no separate staging environment or physical-phone test. Updated the publication instructions and editorial review accordingly. The local mobile browser and backend results from v1.8 still apply.
- Rechecked GitHub's deployment history and the publication path in the code. The existing push deploys app code. Saints & Feasts also needs the one-time production snapshot seal and activation with `SAINTS_FEASTS_ENABLED=1`. Railway access is unavailable from this workspace, and the user has approved the December content. Confirm production rollout authorization and connect Railway before release. No application changes or remote writes in this milestone.

### 2026-12-12 UTC — v1.10: production rollout authorized

- The user authorized the commit, push to `main`, and activation of the approved December candidate. Before the push, GitHub reported `main` and Railway production at base `2158fa0c8b7b4c77407f7f3a7fa0649e30822159`. The code being released is covered by the v1.8 results. Verify the GitHub and Railway results independently from the production activation receipt.

### 2026-12-12 UTC — v1.11: app deployment complete, calendar activation blocked

- Committed and pushed `dcf3d92a2fa04599e640da172e97d9182b7a8572` to `main`. GitHub recorded Railway deployment `8486704541` as successful at 00:25:08 UTC, with both the frontend and backend reporting success for that commit.
- The cloud workspace blocked direct HTTP access to Railway's API and the deployed services. Its published environment configuration refused the Railway host access request. This workspace has no authenticated Railway session. The authorized production calendar import, seal, flag and pointer change have yet to be performed. The exact approved local review and receipt remain available for the target-specific rollout.

### 2026-12-12 UTC — v1.12: live layout feedback and local correction

- The user's local Codex screenshot reported the December revision active and verified bilingual live API responses. Phone screenshots showed an overlaid header hiding the tops of the Today controls and outsized parallel headings on detail pages.
- Updated the Saints & Feasts header, calendar controls, detail markup and scoped stylesheet on `work` at base `dcf3d92`. The scroller now begins below the entire header, and the page uses Commune's existing Readings navigation, date controls and reference-page type hierarchy. The celebrated observance now comes before the jurisdiction selector. Each detail uses its record name as its primary title. Content, API, routing and publication logic are unchanged.
- Reproduced a 13px overlap in the deployed build at 320px, 390px and 430px. Verified a 20px clearance with the new build and checked Today, Calendar, Directory, Holy Family and Mary in English and Spanish at the same widths with Lora and Inter loaded. Verified that the last source link can scroll above the bottom navigation. All eight December browser scenarios, both frontend Scripture checks and the Vite production build passed.
- The user approved deployment. Pushed `e8a09ba0a04c95599cd2fbe6a61c50e19dbf7d0f` to `main`. Railway deployment `8487155560` reported success for both services at 00:56:36 UTC. The production build for the deployed commit passed locally with the existing bundle-size warning. Direct public service checks are blocked by this workspace's network policy. No production calendar writes or configuration changes were performed for this deployment.

### 2026-12-12 UTC — v1.13: title panel and archived preview alignment

- The previous title panel measured 113px on the main views and 68px on the short Damasus detail. The Prayers panel measured 146px. Replaced the compact Saints & Feasts header with the common stacked back arrow, eyebrow and title layout, while keeping the header in flow to prevent clipping. Moved the section links below the header into their own row.
- Inspected the archived `reference/commune-saints-preview.html` on mobile. Restored its boxed section navigation, grouped Today and Calendar panels, Directory scope buttons and Reflection panel using Commune's colors and typography. Existing approved records, artwork gating, navigation and publication controls are preserved.
- Verified the 146px height and title placement against Prayers for Today, Calendar, Directory and the short Damasus detail at 320px, 390px and 430px in both languages. Longer titles wrap using the same flow. Confirmed Directory scope and rank filters, checked for horizontal overflow, and reran the eight December browser scenarios. The production build and both Scripture check scripts passed.
- Prepared the reviewed changes on `work` at `e8a09ba`. The user authorized the frontend rollout.
- Pushed `33a05444760d64decbb5c174b766cdc2c6c97f99` to `main`. Railway reported success for both services under production deployment `8487429476` at 01:16:42 UTC. The deployed commit's production build passed locally. The workspace blocks a direct frontend HTTP check. This rollout required no calendar or Railway configuration changes.

### 2026-12-12 UTC — v1.14: permanent Saints & Feasts entry and immediate page layout

- Removed the former frontend screen, translations and styles. Home uses the same Saints & Feasts label and route on its first render and on dates outside the approved calendar. `/saint` remains a bookmark redirect. Uncovered dates, outages and an inactive release now show a message inside Saints & Feasts.
- The section has no preliminary status screen. Home prefetches one day in memory, keyed by date and language. Opening the section shares the in-flight request or shows the recent result while revalidating. The service worker and backend publication guards remain in place. The page keeps its layout during requests and still refreshes when the user returns to it.
- Verified six mobile browser checks on delayed first entry, warm return, old bookmarks, uncovered dates, inactive releases and retry, plus all eight updated December navigation scenarios against the exact release on disposable PostgreSQL. Checked both languages and confirmed the old label is absent from frontend sources. Both Scripture check scripts and the production build passed.
- Prepared the fix on `work` at `33a0544`. The user authorized this deployment and requested automatic rollout of future routine frontend fixes. Recorded the standing approval in `AGENTS.md`. No production calendar or service configuration changes were required.
- Pushed `74aeb0847c6a6c5173d56a99ccb9ca9e76d9dd13` to `main`. Railway deployment `8487562442` reported success for both services at 01:25:49 UTC. The workspace blocks direct public frontend checks.

### 2026-12-12 UTC — v1.15: app startup and navigation render together

- The installed start URL `/` renders Home directly. With a saved session, Home and Saints & Feasts can mount before account hydration. The authenticated routes that use synced personal data continue to wait, with a themed launch view and no standalone bottom bar. Sign-out and expired-session behavior was verified.
- Added an initial themed launch view before React loads. Font downloads no longer block the layout. The installed service worker gives a usable network response priority for 800ms, falls back to a complete cached shell on a slow connection, and prepares the online update in the background. Its cache includes the HTML and its fingerprinted entry files.
- Under delayed JavaScript, profile validation and sync, mobile Chromium showed Home, daily Scripture, shortcuts and navigation together. An installed browser test with a 2.5-second HTML response opened the cached build in about one second and used the refreshed build on the next offline opening. Native iOS launch behavior before the web app receives a document was not measured.
- The production build, both Scripture check scripts, and all 14 bilingual Saints & Feasts browser checks passed. This rollout is covered by the user's standing frontend deployment approval.
- Pushed `d40180b0da40b28790ca36bb8bf20dce79171e88` to `main`. Railway deployment `8490761778` reported success for both services at 05:57:36 UTC. The workspace blocks direct public service checks.

### 2026-12-12 UTC — v1.16: stable launch typography

- Reproduced Examination of Conscience at one line (25px) in the fallback font and two lines (50px) in Lora at 390px. Self-hosted Inter and Lora in Latin and Latin Extended, with the SIL Open Font License notices. The initial HTML preloads the three faces used by Home, and its service worker caches those fingerprinted files with the rest of the shell. Removed the deferred Google Fonts stylesheet. Its Playfair declaration was only referenced by unused tile styling.
- Home mounts with the loaded fonts. If the initial download times out after 1.2 seconds, the app keeps the same fallback for that opening. Mobile Chromium checks compared the first visible Home frame and the later layout in both languages, and verified that a late font response cannot change the fallback row or panel height. The installed-app test also confirmed a cached offline open uses Lora and Inter. The production build and both Scripture check scripts passed.
- Pushed `3bffb9a7781ec05e36e3de87ac77ea916040f4cf` to `main`. Railway deployment `8491232157` reported success for both services at 06:39:59 UTC. Direct production HTTP was blocked from the workspace.

### 2026-12-12 UTC — v1.17: editorial Saints & Feasts redesign

- The user approved the design direction for a tab-free editorial landing page, a dedicated calendar, an editorial directory patterned on Learn, and continuous saint and feast articles. The shared header, liturgical theme, typography, bottom navigation, and English and Spanish support carry through. The user requested review of the implementation before a commit, push or deployment.
- Landing shows the liturgical date and opens the calendar. A linked observance can be featured from the approved release. When an optional celebration is featured, the principal celebration remains separate in Today’s liturgy. The calendar distinguishes today from selection, shows approved liturgical colors and observances, and keeps the two U.S. Ascension profiles in calendar settings. Calendar and article links pass the applicable date to Daily Mass Readings.
- Directory has bilingual name, title and approved alias search and four alphabetical indexes. An identity with a linked biography routes to its article, including when an alias matches. Reference identities with approved relationships open a collection of related celebrations. Article sections use approved data, and sources are collapsible. Scripture links use the shared Bible addresses and return to the profile section.
- The previous 11 results came from the sealed December snapshot’s six celebrations and five identities. The 264 candidate celebrations and 695 identities were imported into private draft storage and remain outside that public snapshot. The redesigned endpoints read the same published data, and the data model and release pointer remain unchanged. Mary’s identity has no biography link in the handoff itself. Her published page connects Holy Family, Immaculate Conception and Our Lady of Guadalupe. Augustine’s article exists privately and is absent from the December selection.
- No artwork is cleared in the handoff. The approved December snapshot does not contain devotional Scripture, published aliases or patronages, approved related prayer or Papacy links, or coverage beyond December. The Damasus and Juan Diego candidate rows lack structured life dates. Damasus has a published date and optional role with no rank value, so the UI labels it “Optional celebration.” Calendar settings offer the two national U.S. Ascension profiles supplied by the release. The five Scripture holds remain in force.
- Mobile Chromium runs at 320, 390 and 430 CSS pixels using the exact December snapshot in disposable PostgreSQL. Checks cover date and profile navigation, the six December obligation dates and four restricted commemorations, sources and bottom spacing, all four directory categories, directory search and back focus, date-specific Mass Readings, Mary’s collection, and Spanish screens. The Matthew 5 article-to-Bible check uses synthetic Scripture metadata because the December snapshot has zero approved Scripture links. Both frontend Scripture check scripts and the Vite build passed. The current ESLint config imports `eslint/config`, which the locked ESLint 8 package does not provide. Five review screenshots were saved in the workspace downloads folder using the app’s violet theme.
- All 598 backend tests passed with the original handoff archive and disposable PostgreSQL. The existing calendar and release tests now also cover approved aliases, identity-to-article deduplication, directory categories, Mary’s related celebrations, occurrence dates and draft exclusion. `git diff --check` passed.

### 2026-12-12 UTC — v1.18: editorial refinements and content audit

- Preserved the approved landing, calendar grid, four Directory categories and continuous profiles. The landing uses reviewed significance copy when concise, and can display a separately approved introduction when supplied. The tighter Today’s Liturgy section omits its redundant principal heading. The U.S. Missal review confirms Optional Memorial for Juan Diego and Damasus on December 9 and 11. The display corrects the missing rank for those linked dates without editing the sealed snapshot.
- Added the calendar legend, Today button, settings disclosure and date-specific Mass Readings row. Sundays carry the Sunday obligation label, and December 8 and 25 carry Holy Day of Obligation. Queried the two sealed Ascension profile variants for every December day and language. Their occurrences and reading options match. The existing readings service caches one selection per date. Its checked-in upstream data supplies seasonal readings for December 9, 11 and 21, Guadalupe for December 12, the Nativity Mass during the day for December 25, Holy Family for December 27 and Immaculate Conception for December 8. There is no profile or rite selector in that feed. The Readings screen now suppresses a cached entry from a different date when opening a link.
- Directory search has higher placeholder contrast and retains Spanish Ñ in the alphabetical index. Profiles keep all approved historical prose, display Damasus’s year of death from the approved text, and use editorial links and a sources accordion with a styled chevron. Damasus matches Pope 37 in Learn’s Papacy catalog. Christ-related articles with an approved Jesus subject link to the existing Life of Jesus timeline. Joseph’s subject relationship stays in the data. Holy Family no longer sends readers to a collection whose only link returns to the same article.
- Read-only counts from the disposable PostgreSQL copy seeded from the original archive and exact December snapshot are below. The production API returned HTTP 403 from this workspace, so these counts are independently verified locally. Earlier production activation is reported separately. No production data was written in this turn.

| Data | Private draft | Sealed December snapshot |
|---|---:|---:|
| Releases | 1 | 1 |
| Celebrations / localized articles | 264 / 528 | 6 / 12 |
| Identities / biography links | 695 / 202 | 5 / 2 |
| Celebration-to-identity links / source assignments | 745 / 507 | 8 / 13 |
| Groups / memberships | 28 / 485 | 0 / 0 |
| Calendar | 1,096 dates, 2,192 raw localized days, 1,441 occurrences, 106 reviewed or staged operations | 31 dates, 124 localized profile-days |
| Devotional Scripture | 350 associations, 345 pending and 5 blocked | 0 |
| Structured life dates / cleared artwork | 4 draft records / 0 cleared assets | 0 / 0 |

- The five blocked Scripture associations are Angela Merici (Matthew 5:14–16, resolver hold), Camillus de Lellis and Damien of Molokai (Matthew 25:36–40), Korean Martyrs (Acts 8:4–8), and Philip and James (John 14:6–11). The last four have boundary holds. Calendar reading options are absent in the sealed snapshot. No Scripture association was newly approved or released.
- Structured draft dates belong to Perpetua and Felicity, Carlo Acutis, Hildegard of Bingen and John Henry Newman. None is selected in December. Juan Diego and Damasus have no structured draft birth date. Mary has no biography link in either the handoff or December snapshot and appears as a collection of three approved celebrations. The draft has 493 identities without a biography link.
- The archived artwork inventory lists 96 matched candidates, 17 held or excluded candidates, and zero downloaded or production-approved assets. The identity handoff has 19 provisional alias records, 17 source-supported patronage candidates and 19 Papacy candidates awaiting app-record matching in the draft. The editorial handoff has 314 related-content suggestions across 171 records and no approved prayer mapping in December. One roster and one Saturday Marian calendar record remain pending in the handoff. These annotations are stored in draft records or their reference files. The release selection has no input for publishing them. The article can render localized approved introductions and life dates, validated prayer IDs, approved assets, Scripture, and patronages when present in a sealed publication. Expanding those fields requires an explicit review workflow and new release.
- All 598 backend tests, the Vite build, both Scripture scripts and `git diff --check` passed. The backend tests verify that all six approved celebrations are represented across the Directory categories in both languages. Chromium checks at 320, 390 and 430 CSS pixels covered calendar controls, obligation wording, category search, listing deduplication, the Papacy and Life of Jesus destinations, and Christmas readings navigation. Approved-field rendering for artwork, patronage, prayer and Matthew 5 was exercised with synthetic display data after the five screenshots were taken from the exact December fixture.

### 2026-12-12 UTC — v1.19: rollout approval

- The user approved the reviewed Saints & Feasts redesign and refinements for release through the existing GitHub-to-Railway production workflow. The change ships the frontend and API together. No new content publication, database setup, activation change or Railway environment update is part of this release.

### Template for next milestone

```text
Date / checkpoint version:
Active feature and phase:
Repository branch / HEAD (directly observed):
Artifact filename / version / checksum:
User decisions or approvals:
Changed files and summary:
Tests actually executed / results:
Known failures or unverified areas:
Content / migration / commit / push / deployment status:
Current blocker(s):
Single next action:
Superseded decisions or earlier reports:
```

**End of checkpoint v1.16. Resume at section 1.**

## December 12, 2026 — Guadalupe reading correction (repository change)

User screenshot showed wrong cached Judith verses beneath the correct USCCB citation. USCCB 2026-12-12 (https://bible.usccb.org/bible/readings/121226.cfm) and Douay 13 (https://scriptura.fsspx.org/en/challoner/jdt/13) establish shared addresses 23–25 for NABRE 13:18bcde, 19. Added the selection to the reviewed resolver table, bypassed affected English/Spanish cached reading text at response time (no database migration), added response revision and frontend stale-cache guard, and used server-resolved Bible locations. Five frontend helper cases executed successfully; backend regression tests added but not run in this environment because the repository and dependencies cannot be cloned here. Full build, real database verse presence, Spanish resolution, deployment and wider audit of unverified lectionary references remain to be verified. The exact selection is corrected without changing native Bible addresses, other selections, or publication records.

## Incremental approved artwork catalog (December 12, 2026)

User explicitly authorized publication of the 146 research-cleared artwork files and seven documented reuse mappings at research commit `0f4eb1ab25a672cdb9a89fc4be0db899aa0736ef`. The frontend-only artwork catalog is a separately versioned, reviewed presentation layer. It is keyed by permanent celebration IDs and applied only to API-approved responses with matching language; existing sealed artwork takes precedence. No candidate content or calendar records exposed, no database migration or release pointer change. Exact files, source titles, creator, rights and source links, conversion notes, hashes and approval record ship together. Unmatched profiles retain the cross. Build and hash checks are required before promotion; Railway rollout and device display require independent verification.

## December 12, 2026 — compact Saints & Feasts landing artwork

The user's installed iPhone screenshot confirmed the artwork release renders, but its full-width painting displaced the celebration title. User requested title and description before the painting. On the landing only, move the artwork below the existing rank, title, subtitle and approved introduction, before the full-profile link; constrain the image to 200px width and 220px height with intrinsic aspect ratio, center the smaller credits, and retain source/license links and conversion credit. Preserve profile layouts, cross fallback, loading and scroll restoration, calendar/directory destinations, themes and approved records. Base main observed at `333abd45857753826305f3f16a4e90b88e88f255`. Added `node frontend/scripts/check-saints-landing-artwork.mjs`; validation workflow must execute this check, the existing artwork checks and Vite build before promoting. Installed-device appearance after release remains to be confirmed.

## December 12, 2026 — title-first individual celebration profiles

User requested that individual saint and feast pages match the compact title-first landing rather than displaying the artwork and credits before the name. ProfileFrontispiece now renders the name, subtitle, then compact 200px-wide/220px-high maximum artwork with no crop and smaller centered attribution. Retains fallback cross, ornament, liturgical date, biography and all existing links. Supersedes the earlier landing-only restriction for this specific profile change. Regression checks and production build required before promotion; actual device rendering still requires confirmation.

## December 12, 2026 — prepared Saints & Feasts landing snapshots

User reported opening flicker. The 15-second single prefetch was replaced with a bounded five-minute in-memory cache keyed by day, language and liturgical profile. Home and authenticated app-shell foreground warming share in-flight loads. The landing awaits matching-release approved calendar/article and local image decode with intrinsic dimensions; slow or failed artwork falls back to the cross with a short retry TTL. A cold visit renders a single loading state instead of partial content. No persistent editorial cache, API release gate bypass, calendar changes, or bulk image downloads. Tests cover cache reuse/expiry/isolation, release invalidation and decode/fallback. Production build and real iPhone appearance require verification.

## December 12, 2026 — Saints directory and profile preloading

User reported flicker navigating from directory to saints, feasts and celebrations. Add bounded five-minute in-memory profile/category caches using canonical endpoint keys (language and calendar profile where applicable); visible/nearby links prefetch with two concurrent speculative requests, focus/touch/hover prioritizes the intended target. Reuse the landing article and prepared image for its full profile; profile fetches await local artwork decoding and intrinsic dimensions, using cross fallback on failure. Directory lists are cached only after complete approved pagination. Stable celebration header from initial render; cold visits use one loading state, not false empty results or changing headers. Preserve approved API gating, release invalidation, directory scroll/letter rail, all layout and content. No persistent content or all-profile bulk downloads. Build and regression checks required; real device performance remains to be verified.

## December 12, 2026 — Saints calendar preloading

User reported delayed Calendar opening. Warm the approved current-month snapshot from the authenticated app shell and Saints landing, cache up to eight month responses for five minutes using canonical month/language/calendar-profile keys, and prefetch adjacent months after the selected month is ready. Calendar links including dated profile links use matching cache keys. Reuse in-flight requests and render grid, colors, season and selected-day observances together; cold visits use one loading state. Preserve existing date controls, calendar settings, release invalidation and API approval gates. No persistent editorial cache. Automated checks and build required; actual device latency remains to be verified.

## December 22, 2026 — Novena matching historical sources

Recorded two historical bilingual prayer pairings and one modern parallel diocesan booklet as held candidates. See docs/novenas/matched-source-review-2026-12-22.md. Structural pairing check passed in connector JS runtime. No exact scan or rights clearance claimed; no runtime changes.

## December 22, 2026 — Further novena source review

Added Liguori's 1859/1887 Sacred Heart historical edition pair, St. Joseph Memorare historical pairing and a permission-held Ascension St. Jude daily form. Identified unresolved historical St. Jude cadence discrepancy. Added research-only hash/sequence intake validator and synthetic test script; no runtime content or database changes. See docs/novenas/matched-source-review-2-2026-12-22.md. No exact complete bilingual text cleared.

## December 22, 2026 — Historical source acquisition

Reconciled previous unconfirmed push; obtained direct 1796 Spanish hymn facsimile, visually inspected title and printed p. 121, resolved carrera transcription discrepancy. Printed p. 120 unavailable via screenshot; English original comparison pending. Restored St Joseph daily form source lead. Inventory assertions passed in connector JS runtime; no publication or runtime changes. See docs/novenas/source-acquisition-2026-12-22.md.

## December 22, 2026 — Novena launch scope and progress core

Three-novena launch scope. Implemented unwired pure progress logic with tests executed in connector JavaScript runtime. Corrected historical hymn translator attribution with primary preface and bibliographic evidence. No prayer content, API, UI exposure, database or deployment changes. See docs/novenas/launch-implementation-checkpoint.md.

## Novena staged account persistence

Added isolated NovenaRun model and authenticated API factory with closed-by-default catalog, atomic prayer history, CAS completion and restart. API and schema not wired to production startup. Added isolated backend tests; execution pending. See docs/novenas/account-sync.md. No religious content added.

## Novena staged reader and directory

Added unwired bilingual reader/directory, empty approved catalog, progress strip, explicit actions and theme-token CSS. Pure reader assertions passed. Account controller and integration remain next. No production route, schema activation or religious content. See docs/novenas/staged-interface.md.

## Novena staged app integration

Account-keyed API controller and gated Prayers/Daily Walk entry points implemented. Closed catalogs and authorization. Pure gate/snapshot assertions passed. Actual build, database and device tests plus authentic content approval remain. See docs/novenas/staged-integration.md.

## Novena regression review

Both parent Railway deployments succeeded. Fixed stale confirmations and inconsistent run snapshot acceptance. 216 assertions passed in connector runtime; added npm run test:novenas. Full Node crypto, backend and mobile tests remain outstanding. Gate remains closed; source clearance remains the primary content blocker. See docs/novenas/regression-checkpoint.md.

## Novena source acquisition and actual Node verification

Both previous deployments succeeded. Actual Node v22.16.0 source-integrity test passed with two exact Git blob matches; backend auth/database dependencies and original page access remain blocked locally. Identified precise PDF page ranges and edition discrepancies for Holy Spirit. See docs/novenas/release-blockers.md. No runtime prayer text or release activation.

## Holy Spirit historical source acquisition complete

Owner-provided original facsimiles allowed inspection of every hymn page in Caswall 1849 and González eighteenth-century editions. Seven stanzas per language copied from source with exact hashes, research-only. No generated devotional content, no runtime import. Remaining independent review, daily-form approval and other novena texts/test gates. See docs/novenas/holy-spirit-source-acquired.md.

## Novena cadence evidence and next source acquisition

Recorded primary Vatican evidence for historical Pentecost novena and Raccolta prayer-form rule, plus exact St Joseph scan locations and alternate Spanish Google Books listing. No prayer text or release gate changes. See docs/novenas/cadence-and-next-acquisition.md.

## St Joseph and Sacred Heart historical source acquisition

Owner-provided images resolved complete St Joseph bilingual devotion and explicit daily cadence, plus Spanish short Sacred Heart offering. Research-only source files and checksums recorded. English Sacred Heart original page and independent review remain. No runtime content or release flag changes.

## Initial novena source text checkpoint

All six historical language texts obtained in research-only files; English Sacred Heart remains text-layer-only pending visual inspection of p. 139. Six SHA-256 and sequence checks passed; no publication or runtime changes. See docs/novenas/initial-source-acquisition-checkpoint.md.

## Acquired source packet regression coverage — December 23, 2026

Added permanent Node SHA-256/structure/research-hold checks for all six acquired prayer files, including failure cases for altered bytes and unauthorized approval. 73 assertions passed with the exact repository data and adapted connector JS crypto/assertion APIs; native Node execution of the new script remains pending. Both parent Railway deployments succeeded. Sacred Heart 1857 p. 139 scan remains inaccessible; no new prayer text or release changes.

## December 23, 2026 — Sacred Heart original page visual comparison

Owner supplied printed pp. 139–140. Entry 65 matches the stored English offering in AI-assisted visual comparison; no prayer bytes changed. All six acquired texts now have assisted visual comparisons; independent review, rights, cadence and full tests remain. See docs/novenas/sacred-heart-visual-review-2026-12-23.md. All release gates remain closed.

## December 25, 2026 — Novena cadence and isolated verification preparation

Recorded distinctions between historical St Joseph daily novena and proposed repeated Holy Spirit/Sacred Heart forms. Added isolated GitHub Actions frontend and SQLite/PostgreSQL novena verification workflow; no run result verified yet. Local checkout remains blocked by DNS. See docs/novenas/release-review-2026-12-25.md. No prayer or release changes.

## December 25, 2026 — Native novena verification passed

Verified GitHub Actions run 51901964488 at 5cbf36b5769affaf3be34e77363ba51e9b26321b: frontend native novena suite/build and isolated SQLite/PostgreSQL novena integration jobs passed. See docs/novenas/native-integration-verification-2026-12-25.md for exact scope and next browser acceptance task. No release approval, production changes or device verification.

## Novena browser acceptance harness

Added isolated Chromium acceptance for closed route and synthetic TEST-only fixture using actual staged App, reader and sync hook. CI temporary catalog/release changes are restored; test build removed; no deployment. Covers mock account API, offline/conflict, reload, second session, language, gap/restart/stop and seven-theme progress-strip checks. Execution pending. No religious content or production gate changes.

## December 25, 2026 — Novena browser acceptance passed

GitHub Actions run 51902303170 at 6581e6e8c073e8cf3822bd65b0d14a3128f77900 completed successfully. Closed and synthetic fixture browser tests passed; SQLite/PostgreSQL tests passed again. Artifact exists but not visually inspected. Initial schema/account lifecycle inspection recorded; next schema lifecycle tests and visual review. See docs/novenas/browser-verification-2026-12-25.md. No production changes.

## December 25, 2026 — Novena database lifecycle verification prepared

Added backend/tests/verify_novena_lifecycle.py and SQLite/PostgreSQL CI steps. Separate startup processes exercise a preexisting account database, gated fixture activation, repeated startup, disable preserving progress and database-level cascade. PostgreSQL uses a unique disposable schema on loopback; SQLite uses a temporary file with explicit foreign-key enforcement for cascade. No production settings, data, schema or release flags changed. Actual execution pending. No account-deletion endpoint added.

## December 25, 2026 — Novena database lifecycle passed

Both lifecycle steps and all frontend/backend jobs passed in GitHub Actions run 51902773947 at 5b4b8a04fba6d4a0d084e7628c57fad7a8ce3498. Existing fixture account records and novena progress preserved through actual startup and disablement; cascade tested in disposable databases. See docs/novenas/lifecycle-verification-2026-12-25.md and independent-review-checklist.md. Broader regressions, visual/device and independent content review remain. No production changes.

## Existing-feature regression verification prepared

Extended novena CI to run 12 existing frontend checks (Daily Walk, routine, Rosary, prayer history/activity, My Saints and section headings), existing prayer history browser test on the normal closed build, SQLite prayer days/routine/intentions/My Saints/saved-saints migration, and PostgreSQL prayer days/routine/intentions. These are existing isolated test scripts; no feature code or religious content changes. Results pending; investigate failures before release.

## Existing-feature regression failure and correction

Run 51903103760 at 9fb4a7d217222a7b3e39a86241071575f8a77f6b passed all backend jobs (including broader regressions) and the novena frontend suite, but failed grouped existing frontend regression step; subsequent build/browser skipped. Connector cannot read job logs or annotations. Direct inspection confirms check-daily-walk.mjs and check-section-headings.mjs assert the obsolete exact string <PrayerStreak /> while DailyWalk renders the existing onViewHistory callback. Both scripts and DailyWalk have identical blobs on main and the failing branch, so the first script necessarily fails independently of novena changes. Update both assertions to require the actual history callback; split grouped checks into named steps for precise future diagnosis. No runtime or religious content changes. Rerun pending.

## Existing-feature regressions passed

Corrected GitHub Actions run 51903399344 at 10c1a8c2362d72d0918e0e510f591659699dd116 completed successfully, including all 12 additional frontend scripts, normal closed-build Daily Walk/Rosary browser acceptance, novena fixture acceptance, and all selected SQLite/PostgreSQL regressions and lifecycle tests. No runtime or release changes. Next: review screenshot artifact and independent content/rights/form clearance; physical iPhone acceptance remains.

## Final content research follow-up

University of León LETRA bibliography corroborates 1796 for the University of Seville González copy cataloged as 1795. Added historical rights evidence and Vatican Directory §155 cadence caution. No prayer changes or clearance claims. See docs/novenas/bibliographic-rights-followup.md. Independent review, visual artifact inspection, installed device acceptance and release authorization remain.

## December 25, 2026 — Owner-supplied browser screenshot review

Inspected all 24 PNGs in uploaded CI archive (15 Novena reader, nine Daily Walk). Captured reader layouts fit both widths and all seven themes, no blocking visual issue; Spanish captured labels fit. Source below viewport at 320px, long historical titles and other UI states not visually certified. Daily Routine error in supporting images is from deliberate mock 404. See docs/novenas/visual-review-2026-12-25.md. Real device and content clearance remain. No runtime or production changes.

## First-release intake proposal (research only)

Proposed St Joseph alone for initial release, with exact existing source paths, recorded SHA-256 values, verified repository blob identities, ten-block repeated-daily structure and unresolved review decisions in docs/novenas/proposed-first-release.json. Both language files structurally inspected; no fresh hash recalculation, independent review or rights clearance claimed. All approval flags false, front/back catalogs empty. Holy Spirit and Sacred Heart held. Next requires reviewer evidence and owner decision, not additional preparatory engineering. No prayer text or runtime changes.

## St Joseph Spanish source corroboration

Additional searchable 1860 title-page and pp. 318–324 evidence corroborates translator attribution, nine-day devotional use and all seven petitions with Latin closing; historical punctuation in petition II also appears in OCR. No scan or rights clearance inferred. See docs/novenas/st-joseph-spanish-corroboration.md. Independent review and owner authorization are now the next required decisions; do not add unrelated preparatory work. No content or release changes.

## Actual St Joseph historical-text browser acceptance — December 25, 2026

Verified both CI runs 51905447377 and 51905451347 at 385ad2b66fb6669ae701e1b64deb7d0874138874 completed successfully, all frontend and backend steps. The new disposable research-only fixture verifies source SHA-256, exact DOM prayer text, both languages, 320/390px widths, seven themes, scrolling to source, mocked start/completion/reload. Existing regressions and SQLite/PostgreSQL lifecycle remain green. Actual-text screenshots artifact 17894922854 (14,654,746 bytes, not expired when inspected) from run 51905447377 has not been visually reviewed. No new source clearance or physical-device acceptance claimed. Both checked-in runtime gates false and catalogs empty, no deployment. Next: inspect actual-text captures and resolve editorial/rights clearance and explicit owner release approval; no additional engineering unless defects found.

## Actual-text visual review — December 25, 2026

Owner supplied artifact ZIP; inspected all 60 new actual historical text captures. No blocking visual defects; directory and reader titles wrap, progress fits, source and start action clear navigation at end. Fixed English locator labels in Spanish preview metadata only, added browser assertion. Original source locator, both prayer bytes and runtime gates unchanged. CI pending. See docs/novenas/actual-text-visual-review-2026-12-25.md. No further design work indicated; content/rights acceptance and authorization, physical iPhone remain.

## Final editorial decision point

Final localization correction passed both CI runs 51905821651 and 51905816583. U.S. public domain basis for both published editions is documented with Copyright Office and Cornell guidance; UK and Spanish terms separately reviewed, exact Spanish translator death dates still unknown. See docs/novenas/st-joseph-final-editorial-assessment.md. Owner decision on review method and territorial rights assessment required; no gate changes or production activation.

## Owner-authorized St Joseph release candidate — December 25, 2026

Owner approved documented AI-assisted verification, historical copyright assessment including residual territorial uncertainty, and release of unchanged St Joseph texts. Recorded exact approval and source hashes separately; preserved research evidence. Runtime catalog copied from pinned English and Spanish source blobs; frontend/backend gates enabled for the single matching ID/revision on the recovery branch. Updated exact-source, release-browser and database lifecycle tests to exercise real edition IDs, while retaining isolated disablement and synthetic checks. CI pending; no main merge or production activation yet. No additional religious material or wording changes. Physical iPhone acceptance pending.

## Authentic library expansion — December 25, 2026

Owner requests all planned novenas and broader authentic library. Main e2007cb3003bf2e112cfbb7e6c0f517bfe23487a verified; both combined service status checks success. No device verification. New research branch records concrete sources, including ten-meditation Liguori Holy Ghost contents discrepancy, paired modern USCCB alternative requiring rights, St Jude independent Spanish form, and Divine Mercy written-permission requirement. See docs/novenas/library-expansion-intake-2026-12-25.md. No new prayer text, runtime or production changes.

## Expansion batch 01 — two prospective editions

Direct historical text rechecked: 1910 Raccolta archive transcription nos. 36–37, p. 30 (any prayers to Holy Ghost for Pentecost); no. 152, p. 133 (approved prayers for Sacred Heart); Leo XIII Divinum illud munus §13. Added research-only exact-hash candidate manifest and CI script exercising both bilingual source copies, every day and a three-entry prospective catalog. No source wording, production runtime or approval changes. Specific release authorization remains pending; separately printed long novenas and other planned candidates still incomplete.

## December 26 — authorized three-novena release candidate

Expansion candidate verification run 52003148531 at 7f82650fc33239085dbd8662db9a3eba3d321d44 completed successfully. Owner explicitly authorized the unchanged Holy Spirit and Sacred Heart historical texts, their documented repeated-prayer forms and remaining territorial uncertainty; exact statement and pinned source metadata in docs/novenas/expansion-batch-01-authorization.json. Added both existing bilingual source copies to runtime catalog and matching backend allowlist; retained St Joseph ID, revision and text unchanged. Release checks now compare all six historical source files and render all three actual editions in both languages, with real edition IDs in isolated browser/API tests; database lifecycle covers all three per account. Release-specific CI pending; no main update or deployment until success. Longer independently published forms, St Jude, Divine Mercy and further library expansion remain separate acquisition work. No AI-generated religious content, new prayer wording or production data changes.

## December 26 — Daily Walk novena accordion

Three-edition release 18906f7b29f5ddeda234a2c4593ff25f69d25a6c is on main; run 52004310093 passed and both Railway service statuses returned success. Owner approved inline expandable Novenas preview in Daily Walk. Reuses prayer-directory accordion styling, shows up to three entries (active first, then available), direct validated edition/run navigation, Browse all, and restores open state on explicit reader return. Bilingual UI labels only; no prayer wording, catalog, data, backend or activation changes. Browser tests cover both languages, narrow layouts, direct routes and return. Branch CI pending; merge only after passing. Physical device verification not performed.

## Daily Walk — active novenas only

Owner iPhone screenshots confirmed the prior accordion was live, but unstarted entries duplicated the full library. Main 8fc8f0c0946364e4a15633ddcfe5e958db5db1f6 passed run 52038674672 and both Railway services report success. Refined the accordion to show all and only server-confirmed active runs, no arbitrary three-item cap, with Browse all as the sole entry to unstarted and historical novenas. No active runs: only Browse all below the header and a localized no-active subtitle; unknown progress is not represented as an empty confirmed result. Existing library/reader/progress and prayers unchanged. Browser tests cover zero active with a stopped historical run, one active, starting another from the library, return state and both languages. Candidate CI pending; merge after passing. Physical acceptance of this revision pending.

## Daily Walk — compact editorial novenas

Owner rejected the accordion appearance and approved a flat editorial section. Baseline main 6cc87936079fb936baa0280075545a287c42af85, run 52071296249 passed and both Railway services report success. Removed the expandable wrapper and duplicate heading, using a ruled heading, simple border-separated rows, nine-segment progress strip for each active run, and one compact browse link. Empty state shows a single browse row with short subtitle; no inactive or historical entries. Removed obsolete return expansion state; direct reader and library return navigation remain intact. English/Spanish UI only; catalog, religious text, progress persistence and backend unchanged. Updated isolated browser checks for empty and active states, progress segments, no accordion markup, narrow layouts, and navigation. CI pending; merge only after verified success. Owner wants routine GitHub work completed without repeated assistant confirmation; platform-required authorization remains outside our control.

## Compact Daily Walk novena layout — browser test correction

Run 52076339889 at a77ce33fa06878242f93ae1e6c58d76512b4fb79 passed backend, frontend build and non-browser checks but failed browser acceptance. Raw job logs and annotations are unavailable through the connector; inspected the test and found a deterministic selector mismatch: .walk-novena-name now matches the Browse row too, while the assertion expects only active titles. Scoped the selector to .walk-novena-preview and asserted Browse label and two nine-segment tracks separately. No production or religious content changes. Rerun required before merge.

## Daily Walk — complete inline novena library

Latest owner direction supersedes the unpublished compact browse-only candidate. All approved novenas appear together under one Daily Walk accordion, each with its own confirmed progress under its title; no Browse link or route change. Selecting a row reveals its prayer, source and existing start/complete/restart/stop controls inline. Reuses NovenaLibrary's existing action and confirmation state machine and account-scoped sync, preserving standalone Prayers entry and legacy links. Latest stopped/completed progress remains visible; older records available in a compact history disclosure. No catalog, source, backend, publication or persistence changes. Tests updated to exercise inline flow in both languages, narrow layout, empty/active/recent progress and reload. CI required before production merge.

## Inline novena build correction

Run 52078939842 failed at frontend build; backend and preceding frontend checks passed, browser acceptance skipped. Reproduced missing JSX closing brace in Start again conditional using TypeScript's JSX parser on a byte-identical copy of NovenaLibrary.jsx (original blob 6b2a25303f7cef6076c79ca5da7ea7658b094dda). Corrected source has zero parser diagnostics (blob bf43d519a2d8b68d2d7776563c23a01b164f12f0). No prayer, UI design or data changes. Full build and browser CI required before merge.

## Final owner clarification — single Novenas accordion and individual prayer pages

Main 009cf48e0158d47e0a74ee8d5c6478553d978061 deployed successfully. Owner explicitly wants a single accordion listing every novena with individual progress, with ordinary right-chevron rows that navigate directly to the existing dedicated prayer pages. No nested disclosure, inline prayer text, modal or Browse all destination. Unreleased modal candidate 78a360cd3242889e16b50c702ad6dcb7c86e149c is superseded, not deployed. Removed inline reader mode. Return from a direct reader restores the open Daily Walk accordion and its scroll position. Retains stopped/completed run access and start-again flow; older history remains accessible from the existing Prayers library. No content or data changes. New isolated tests verify exactly one disclosure, all titles, per-run progress, direct routes, returning from reader, and English/Spanish. Full CI required before merge.

## Daily Walk and Novena first-paint loading fix

Owner reported visible flicker in both directions on iPhone. Main a5e0727264f2a4ed24f457247c36b7dd72921d1c previously passed run 52085865263. Root cause: each useNovenaSync mount initialized null, so reader header/body and accordion progress rendered separately after network response. Added validated memory-only account snapshot with deduplicated reads, 30-second freshness, generation invalidation on authentication and uncertain writes, immediate publication of confirmed writes; Home warmup and Daily Walk cold entry gate now include novenas. Reader cold entry gates before PageTransition/header measurement; warm entry uses confirmed snapshot immediately and refreshes silently. No layout, religious text, catalog, backend or persisted data changes. Added cache tests and first-frame browser checks with delayed GET; CI pending, physical iPhone retest pending.

## December 27 — owner-requested Novenas suspension

Owner requests removing Novenas for now because the available source library is not sufficient for a solid feature. Both public release gates are set false. Existing guarded Daily Walk/Prayers entries and Home prefetch are off; legacy reader URLs redirect to Prayers; backend does not register the Novena API or initialize its model. No deletion, migration, prayer text change, or changes to existing saved progress. Retain the three historical editions, verification records, source texts and implementation for a future explicitly authorized review. Do not automatically reactivate or continue Novena acquisition as the next task. CI now checks the actual disabled production build in both languages and tests retained functionality only in disposable enabled builds/databases, including disable/re-enable data preservation. Prior main 5e66984e13815305255bd61916e9e29d633617b2 had successful run 52194902551 and both Railway deployments. New suspension candidate requires successful CI and production rollout verification.

## January 1 — grouped saved Bible selections (candidate)

Owner requested one entry per selection and opening saved verses highlighted at the first shared address without moving Continue Reading. Candidate records exact address arrays, preserves legacy ranges and individual entries, protects distinct overlapping entries and uses existing preview guards. Back returns to saved shelf. No religious text or backend changes. Unit regressions and build pending; browser/device acceptance outstanding. Owner supplied successful 144/144 production month count audit for 2026–2028 across both languages and profiles; no calendar republication needed. Counts do not certify all contents or artwork.

First candidate hosted run 53191562284 passed old saved verse checks, grouped storage checks, and production build. Extended exact-group identity to Seek (so saving the same passage there toggles the same entry) and added isolated bilingual browser acceptance; final verification pending.

Run 53191744567 passed legacy and grouped storage tests and both builds but failed browser acceptance. GitHub connector exposes job steps but not raw failure logs. Code inspection found the scroll assertion incorrectly required a 100px offset despite the reader's 150/168px scroll-margin-top. Corrected to check computed margin, scroll padding, actual alignment and header clearance; added progress logging and independent language step results. No runtime changes in this correction. Final CI pending.

January 1 follow-up: 8268fa4 deployed to both Railway services with success statuses, but owner reports tapping saved entry does not open verse. Physical behavior not reproduced. Candidate replaces one-shot scrollIntoView for shelf/reading jumps with bounded explicit reader scroll alignment, invalidates stale chapter requests on reset/return, clears stale verse content before lookup, and surfaces invalid saved-reference failures rather than silently ignoring tap. Adds delayed and cached chapter acceptance and touch/WebKit mobile emulation. No user data changes. Test and deployment pending.

Follow-up deployment requested: cf9b805 was fast-forwarded to main after both storage suites, production build, and English/Spanish Chromium acceptance passed (run 53195190294); WebKit installation itself failed before any mobile WebKit assertion ran. No raw failure log access. Revised verification separates required touch-mode Chromium acceptance on the existing Linux runner from WebKit on a macOS runner using the supported Playwright CLI, avoiding Linux dependency installation. No production runtime change in this verification-only candidate. Results pending.

January 1 follow-up: both Railway services report success for cf9b805. Run 53195497422 ended immediately with no jobs; exact validation/provisioning error not available through connector. Automatic verification restored to the supported Ubuntu runner with both desktop language checks and mandatory mobile touch Chromium check. WebKit harness remains available for local execution using COMMUNE_WEBKIT=1 and an installed Playwright WebKit browser. This does not establish iOS Safari acceptance; physical iPhone validation remains outstanding. No production application code changed in this CI correction.

January 1: owner clarified that tapping an entry does nothing (no reader opens), despite successful Railway deployments for cf9b805 and desktop/Chromium touch verification 53195667122. Candidate changes the saved shelf and each saved passage to explicit fragment routes with real React Router links and a visible chevron, removes pressed-card scaling, supports direct document navigation and retains preview-only reading position protection. Regression tests tap actual card text and references, check href and URL, direct reload, exact highlights, and Continue Reading. No religious content or account-data changes. Physical iPhone issue remains unconfirmed; CI pending.

January 1: screenshot establishes the actual failing surface was Daily Walk > My Verses, not Bible > Saved Verses. The DailyWalk.jsx card used a plain div for passage text and its only interactive element was the unsave star. Corrected that specific screen to use the shared saved-passage link, separated the star, added a chevron, and used an explicit My Verses return destination. Browser acceptance now enters Daily Walk, opens My Verses, taps the passage text and reference, verifies exact grouped highlights, checks unchanged Continue Reading, and returns to My Verses. No Scripture, bookmark data, or backend changes. Candidate verification and rollout pending.

Run 53197674660 passed both storage suites, build and full English browser acceptance including the actual Daily Walk My Verses screen. Spanish acceptance failed; connector does not expose assertion details. Corrected two immediate post-navigation assertions to wait for the remounted target view before checking rows and Continue Reading. Rerunning complete verification; no runtime change in this test correction.

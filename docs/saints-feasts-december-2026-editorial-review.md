# Saints & Feasts December 2026 editorial review

Reviewed December 12, 2026 UTC. The private packet has revision `f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d`. The selection covers December 2026 in English and Spanish for both U.S. Ascension profiles. The user approved this candidate on December 12, 2026 UTC. The exact revision was sealed in the local review database and the activation pointer is empty. Open source checks below remain part of the review record.

## Calendar

The December page of the U.S. *Roman Missal* confirms the December 8 and 25 solemnities, the December 12 U.S. feast of Our Lady of Guadalupe, and the December 9 and 11 optional memorials. It places the Holy Family on the Sunday within the Christmas Octave, December 27 in 2026. The General Instruction, no. 355(a), allows the collect of the designated memorial on the four dates below while retaining the Mass texts for the seasonal day. See printed pp. 77 and 132. [U.S. Roman Missal, 2011, archived copy](https://raw.githubusercontent.com/Liturgical-Calendar/LiturgicalCalendarAPI/a5aacacd75e92c58934d26d869669addc2da45e1/literature/THE%20ROMAN%20MISSAL%20-%20USCCB%202011.pdf)

| Date | Limited commemoration in the packet |
| --- | --- |
| December 21 | Saint Peter Canisius / San Pedro Canisio |
| December 23 | Saint John of Kanty / San Juan de Kety |
| December 29 | Saint Thomas Becket / Santo Tomás Becket |
| December 31 | Saint Sylvester I / San Silvestre I |

All 124 localized rows were checked. Both profiles give the same December result in each language. The four Sundays and December 8 and 25 account for all six obligation dates in each profile and language. The four limited commemorations appear below the seasonal weekday and carry no biography link. The archive's `commune-calendar-correction-manifest-06.json` records the earlier annual-calendar source check on PDF pages 49–50, and `commune-calendar-reconciliation-08-report.json` records the obligation reconciliation. Direct access to the annual PDF was blocked in this workspace. [USCCB 2026 annual calendar](https://www.usccb.org/resources/2026cal.pdf)

## Bilingual celebration copy

Compared both languages for each celebration's name, subtitle, overview, significance and reflection. The table records the claims checked and the source work still open. The evidence file `commune-final-editorial-review-03.json` records the archive's earlier targeted reviews.

| Celebration | Findings | Open source check |
| --- | --- | --- |
| Immaculate Conception | Both versions distinguish Mary's conception from Jesus's conception and attribute Mary's preservation from original sin to Christ's merits. The handoff records a targeted Catechism review. | Open the cited Catechism link and verify §§490–494, including the 1854 definition. |
| Juan Diego | Both versions frame the apparition narrative as Catholic tradition. The archive records a check of the July 31, 2002 canonization against the homily. | Open the homily and Holy See biography, especially the claim of adult baptism. |
| Damasus I | English and Spanish match on the disputed election, support of Nicene doctrine, Jerome's Latin revision and the martyrs' inscriptions. The Missal confirms the date and designation as pope. | Open the cited *Catholic Encyclopedia* entry and confirm the historical claims and the scope of Jerome's commission. |
| Our Lady of Guadalupe | Both versions frame Tepeyac as Catholic tradition and distinguish private revelation from the deposit of faith. The Missal confirms the U.S. feast. The handoff records its targeted Catechism review. | Open the cited Catechism §§66–67 and check the USCCB and Holy See links supporting the patronal title and historical details. |
| Nativity of the Lord | Luke 2:1–20 supports the Bethlehem, manger and shepherds narrative. December 25 is the liturgical date in the Missal. Both versions express the eternal Son's incarnation. | Open the cited Catechism and Compendium links. |
| Holy Family | Matthew 1:18–25 and 2:13–23 and Luke 2:41–52 support the account of Joseph's care, the flight to Egypt, return to Nazareth and pilgrimage at age twelve. The Missal confirms the placement. | Open the cited USCCB Bible and *Patris Corde* links. |

The Gospel narratives were checked in a published NABRE JSON copy. The workspace rejected access to the exact USCCB, Holy See and New Advent URLs, so page availability and the open checks above remain pending. The reviewed packet keeps all devotional Scripture, artwork, reading options and unapproved relationships excluded. [NABRE JSON source](https://github.com/nirmalben/bible-nabre-json-dataset/tree/21c540729f200731ffad6f2cdebad84a107a2d5c/generated_data/books)

## Local mobile rehearsal

Seven Chromium touch-viewport scenarios passed using this exact revision, the real Saints & Feasts API, a disposable PostgreSQL database and local stubs for legacy account and reading services. Coverage included the inactive legacy shortcut and deep-link fallback, the active English Home and Today views across UTC midnight, December calendar and detail navigation, the legacy link for an uncovered January date, Spanish screens and profile selection at 320px, Spanish directory search, and deactivation. The test database finished with no active pointer. The pending-review database and live app were untouched.

Verify the exact approved revision through live HTTP checks after the authorized Railway rollout. The packet contains December 2026 only. On Home, the shortcut is selected using the current device date, so dates outside the released calendar show Saint of the Day. A launch intended to continue past December requires approval of a later calendar revision. The uploaded `commune-english-bible.csv` has been verified locally against the handoff. The open source checks, live Scripture verification and the production acceptance checklist remain outstanding.

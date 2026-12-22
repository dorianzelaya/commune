# Screen scroll contract

A fresh destination opens at the top, before paint. Never reuse another screen's scroll offset. Route changes already remount the route tree (Saints & Feasts intentionally shares a route shell); internal views must key their actual `.page-content` scrollport by screen identity and use a local ref for any explicit scroll operation. Do not key the Bible reader by chapter: its existing chapter-turn animation needs the same scrollport; reset the chapter in a layout effect instead.

Only explicit same-destination restoration is permitted (e.g. prayer directory Back, Learn/Bible return link, Bible progress Back, Saints directory history Back, Seek saved session). A filter, language change, checkbox, or ordinary data refresh is not a new screen. Scope delayed restoration to the captured element and cancel callbacks on exit; never query the first page-content in the document from a delayed callback.

## Regression checklist (real iOS Safari / standalone and Android)

- Scroll Daily Walk to the last row; open My Saints (warm and cold cache), verify first painted frame is at top. Back and reopen; repeat for Prayer Journal, My Prayers, My Verses, Reading Plan, Prayer Intentions and Prayer History.
- Scroll Learn index, open each topic, glossary, a pope or teaching; fresh destinations begin at top. Explicit Bible return and directory Back restore only their own saved positions.
- Scroll Saints directory, open a profile, switch between directory categories and calendar; verify top on fresh destinations, exact intentional history return, no stale offset during loading.
- Scroll Rosary menu, open guide or first step; scroll a long step and advance; finish or exit; each new screen starts at top.
- Scroll Prayers directory, open a prayer, verify top; Back restores directory position.
- Scroll Bible home, open saved/progress shelves or a testament, verify top; open a chapter and turn pages, verify top and existing chapter-turn animation. Explicit verse links and progress Back still land correctly.
- Scroll Seek directory, open a topic, verify top; Back restores directory position. Tap Seek tab to reset. Leave immediately during a pending restoration; verify no other page is moved.
- Verify no scroll reset on ordinary save, filter, or refresh within the same screen.

Run `node frontend/scripts/check-scroll-boundaries.mjs` for structural regression checks. This is not a substitute for browser/device testing.

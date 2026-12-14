# Saints & Feasts artwork integration handoff

## Status and scope

The final installation plan targets 252 distinct WebP assets and 12 shared celebration profiles, covering the 264-ID research inventory. Only the generated final-coverage-summary.json and final-profile-map.json establish verified completion; until the final workflow succeeds, these are projected counts. All production_approved flags remain false.

The last seven profiles use explicitly contextual artwork, not portraits: Angela Merici (Saint Ursula), Josephine Bakhita (historical crucifix), John Eudes (Sacred Heart), Anthony Zaccaria (Conversion of Paul), Miguel Pro (Christ the King), Charbel (Peter and Paul), Maria Goretti (Eucharistic devotion). Their direct portrait rights/provenance gaps remain documented in final-coverage-plan.json. Earlier contextual selections and partial group depictions retain their own captions and rights evidence. No claim of exhaustive global rights research or 264 distinct portraits is made.

## Integration steps (not authorized for production yet)

1. Review final-profile-map.json against the live celebration identifiers in a separate integration branch; resolve any differences before changing data. Use exact IDs, not display names. Resolve shared profiles to the source asset, but preserve profile-specific captions, context, and credit. Never present a devotional substitute as a likeness.
2. Audit cleared-assets.json and frontend/public/saints-artwork/credits.json together. Retain creator, source link, license link, modification notices and same-license terms for CC BY-SA. Fill missing bilingual captions/credits in older records from verified sources; do not invent them. Review outstanding institutional conditions recorded in individual rights evidence (including BNE publication-copy provisions and heritage-site conditions) before production approval.
3. Build a local or staging preview only. Test all 264 IDs, both languages, landing page, directory, individual saint/feast page, calendar, missing-image fallback, image dimensions and mobile loading. Keep the title/description above the artwork, and avoid layout flicker. Display contextual captions and accessible alt text wherever the image appears.
4. Validate every file SHA-256, WebP decoding, source/credit mapping and shared profile resolution. Confirm no broken links or duplicate IDs. Review the contextual substitutes with the product owner; replace with authentic cleared portraits if available later.
5. Obtain explicit authorization for any production database update, merge or deployment. Preserve rollback snapshot and release gates. This research workflow does not change production data or deploy.

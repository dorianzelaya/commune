# Saints & Feasts publication

The first approved candidate covers December 2026 in English and Spanish for both U.S. Ascension profiles. The [review selection](saints-feasts-december-2026-review-selection.json) lists six celebrations, five identities, the selected relationships and sources, and four limited commemorations. An unmatched calendar observance can appear as localized text within the reviewed calendar scope. The December revision is sealed locally and inactive. See the [editorial review](saints-feasts-december-2026-editorial-review.md) for the exact approval and outstanding source checks.

This first workflow supports bilingual editorial copy, named identities, explicit celebration relationships, biographies, editorial sources and calendar occurrences. Scripture associations, reading options, artwork, aliases, rosters, patronage and papacy links await their respective review work. The raw draft and Daily Readings remain in their existing stores.

## Prepare the review on a disposable database

Set `SAINTS_FEASTS_DATABASE_URL` to the intended disposable PostgreSQL database. From the repository root, use the original final ZIP and choose a private working directory for the generated files.

```bash
python backend/migrations/import_saints_feasts.py "$archive" \
  --archive-sha256 651eac853f609eae278758531e7426f38a58257b0a6435a867d63248dbc767a8 \
  --write-plan "$review_dir/draft-import-plan.json"

python backend/migrations/import_saints_feasts.py "$archive" \
  --apply "$review_dir/draft-import-plan.json"

python backend/migrations/publish_saints_feasts.py prepare "$archive" \
  docs/saints-feasts-december-2026-review-selection.json \
  --write-review "$review_dir/december-2026-review.json"
```

The review packet is private and generated in a read-only transaction. Its `snapshot` contains the exact proposed content and calendar. The `revision_sha256` covers the selection and the public-shaped data. Its plan also binds the source archive, publication schema and target database. A change to the selection or rendered content requires a new review.

## Seal the reviewed snapshot

After explicit approval of the exact bilingual revision and calendar scope, record that decision privately in the following shape. Copy the entire `plan` object from the reviewed packet into `review` and use the reference for the recorded approval.

```json
{
  "decision": "approve_snapshot",
  "review": {
    "contract_version": 1,
    "source_release": "<source_release from the reviewed plan>",
    "revision_sha256": "<revision_sha256 from the reviewed plan>",
    "target_id": "<target_id from the reviewed plan>",
    "schema_sha256": "<schema_sha256 from the reviewed plan>"
  },
  "approval_ref": "<recorded editorial and calendar approval>"
}
```

```bash
python backend/migrations/publish_saints_feasts.py seal "$archive" \
  docs/saints-feasts-december-2026-review-selection.json \
  --approval "$review_dir/snapshot-approval.json"
```

Sealing recomputes the review against the archive and intended database. It writes the immutable snapshot and review receipt in one transaction. The active release pointer is unaffected by sealing.

## Plan, authorize and apply an activation or rollback

Plan the exact transition using the current and requested release SHA-256 values. Use `none` for an empty pointer. A rollback uses a previously sealed SHA-256 or `none` to restore the legacy experience.

```bash
python backend/migrations/publish_saints_feasts.py plan-activation \
  --from "$current_release" --to "$requested_release" \
  --write-plan "$review_dir/activation-plan.json"
```

After separate authorization for that transition, record the following shape using the full generated plan and the reference for the recorded activation or rollback approval.

```json
{
  "decision": "approve_activation_change",
  "plan": {
    "contract_version": 1,
    "target_id": "<target_id from the activation plan>",
    "schema_sha256": "<schema_sha256 from the activation plan>",
    "current_release": null,
    "requested_release": "<requested_release from the activation plan>",
    "previous_event": null
  },
  "approval_ref": "<recorded activation approval>"
}
```

Use the actual values from the plan for all fields, including `current_release` and `previous_event`.

```bash
python backend/migrations/publish_saints_feasts.py apply-activation \
  --authorization "$review_dir/activation-authorization.json"
```

Pointer changes and audit records share one locked transaction. A later activation or rollback invalidates prior authorization plans. A repeat of the last successful operation returns the existing result.

The HTTP feature also depends on `SAINTS_FEASTS_ENABLED=1`. A read-only API database role needs access to `release`, `calendar_day` and `active_release` in the publication schema. The draft store and workflow audit tables are private. Production deployment and the first live activation require the user's explicit approval.

## Roll out through GitHub and Railway

Use the existing GitHub-to-Railway deployment for the frontend and backend. The initial release also requires production PostgreSQL setup. With production authorization and authenticated Railway access, regenerate the guarded import plan and then the review plan against the production database. Confirm the review revision is `f18bf6b1cd503c317cc5b506f7bf56231ca6e3551575916491b1dcac21b3e58d` before sealing. Use the production plan when recording the approval receipt and activation transition.

Verify the two deployed services and the launch date before applying the authorized activation. Enable `SAINTS_FEASTS_ENABLED=1` on the Railway backend and check `/api/v1/saints-feasts/status` without a date for the active revision and with `lang=en&date=YYYY-MM-DD` and `lang=es&date=YYYY-MM-DD` for launch-day availability. The scoped check returns `unavailable_calendar_date` for dates outside the active calendar. Home always links to Saints & Feasts, which shows an in-section message when the date is uncovered or the release is inactive. Verify a calendar response in each language after activation. Commune picks up the new web build on an online open.

## Incremental approved artwork catalog (December 12, 2026)

User explicitly authorized publication of the 146 research-cleared artwork files and seven documented reuse mappings at research commit `0f4eb1ab25a672cdb9a89fc4be0db899aa0736ef`. The frontend-only artwork catalog is a separately versioned, reviewed presentation layer. It is keyed by permanent celebration IDs and applied only to API-approved responses with matching language; existing sealed artwork takes precedence. No candidate content or calendar records exposed, no database migration or release pointer change. Exact files, source titles, creator, rights and source links, conversion notes, hashes and approval record ship together. Unmatched profiles retain the cross. Build and hash checks are required before promotion; Railway rollout and device display require independent verification.

# Native acquired-source regression recheck — December 23, 2026

Baseline: main commit ca955cbe9fcdc6193b86f321563a9439e39eead9. This supersedes the native-test-pending note for the narrow acquired-source test in COMMUNE_RESUME.md, not for the full suite.

## Executed
Node v22.16.0: `node frontend/scripts/check-novena-acquired-sources.mjs` completed successfully in an isolated reconstructed directory. Both original scripts were matched with git hash-object:
- check-novena-acquired-sources.mjs: f042d92afeba5d91c5f4b90c2ae67eb477234d61
- novena-source-integrity.mjs: ebc1aed8ca74c4762191467314c1d06bb10fbbbc

All six prayer JSON copies matched both their Git blob IDs and recorded SHA-256:
| Packet | EN blob | ES blob |
|---|---|---|
| Holy Spirit | 9e7bceebe5e1d3447ba8d69d457323c0a26ac763 | 1ec9a9ab02a6b72d1a99715a331553db5586234a |
| St Joseph | e61a58b0de2de0bbebf5ae20a222ed7265776465 | e1e3d0e2bcbb903a803f7f8957159ea15dac4a7e |
| Sacred Heart | 217e154c741fbec8b5b8aea540b5396f4e747fc0 | de95d5e7c8e3e5e075f483b9412f274951faeb84 |

The three review JSON files were reduced to the exact fields consumed by this test (approval, publication, origin, language path and SHA-256), copied from connector reads. They were not byte-identical copies of full review documents. Thus native crypto, structure, hold, and negative cases passed against the exact prayer files and test code, but this is not a full checkout or complete review-metadata validation. GitHub DNS failed in local environment; full npm suite, build, isolated backend and device tests remain outstanding.

## Sacred Heart
Reopened the 1857 Raccolta facsimile text layer: https://mothersforpriests.org/wp-content/uploads/2026/10/the_raccolta_or_collection_of_indulgence.pdf#page=168 . Printed p. 139, entry 65, lines 3467–3471 match the stored English offering when printed line breaks are joined. The page screenshot failed again, as did the alternative Wikisource page and Archive reader. No claim of visual comparison; keep all research holds. The original entry describes daily use, not a separately prescribed nine-day form.

Next: obtain original page image or PDF from a usable facsimile and perform visual comparison; run full native suite and isolated backend tests in a real checkout. No runtime code, prayers, database, deployment or approval flags changed.

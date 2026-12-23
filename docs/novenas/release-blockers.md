# Release blocker: obtain original pages

Both Railway deployments for a453e403ec313caf10a06a3a1e130a7a12b0b31d report success. The feature remains closed; none of the approved bilingual editions exists in the runtime catalog.

## Actual Node checksum test
Ran `node check-novena-source-integrity.mjs` in Node v22.16.0 on locally reconstructed exact copies, confirmed with git hash-object against the fetched repository blobs:
- novena-source-integrity.mjs: ebc1aed8ca74c4762191467314c1d06bb10fbbbc
- check-novena-source-integrity.mjs: c459ed0ca28b940cf40edaa6f0fbc21c581a3e7f

The test completed successfully (13 assertions: valid fixture plus 12 rejected cases). This is actual Node crypto execution, not a JS shim. No prayer text in fixtures. Full backend execution remains blocked: local runtime lacks passlib, python-jose and psycopg2; network DNS and source file download fail. Railway deployment success does not establish novena API correctness with gate enabled.

## Minimum source acquisition packet
1. English: Edward Caswall, Lyra Catholica, London, 1849, printed pp. 291–293, PDF pages 329–331. https://upload.wikimedia.org/wikipedia/commons/6/63/Lyra_Catholica_-_containing_all_the_breviary_and_missal_hymns%2C_with_others_from_various_sources_%28IA_LyraCatholica1849%29.pdf
2. Spanish: Diego González, Poesías, Madrid, 1796, printed pp. 120–121, PDF pages 144–145. https://upload.wikimedia.org/wikipedia/commons/d/d7/Poesias_del_M.F._Diego_Gonzalez_del_Orden_de_S._Agustin_(IA_AMont04514).pdf

Both full historical hymn sections were located in accessible text layers, but visible OCR discrepancies remain. English source is a distinct translation from printed p. 103 of the same book; the 1873 second edition has a wording difference, so do not mix editions. The Spanish p. 121 was visually inspected again; p. 120 and the three English page images were inaccessible after repeated screenshot attempts. Local DNS and the separate download attempt failed. The original PDF files or exported page images supplied by the owner would resolve the immediate visual inspection blocker. No modern copyrighted text, generated prayer, or OCR approximation was admitted into the app.

Confirm the historical daily novena instruction separately before release; Veni Creator is an authentic hymn, not by itself a published nine-day sequence. St Joseph and Sacred Heart remain held. No more speculative candidate expansion needed. 

## Update: supplied PDFs

Owner supplied the two requested files; all five hymn pages now inspected. See holy-spirit-source-acquired.md and source-texts/holy-spirit-veni-creator/review.json. Independent review and release approval, St Joseph/Sacred Heart acquisition and integration tests remain.

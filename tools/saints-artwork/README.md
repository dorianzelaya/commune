# One-pass Saints & Feasts artwork acquisition

This isolated research branch covers the 264 celebration IDs in the SHA-256 verified final handoff. The original 96 candidate records remain candidates. Fifteen newly researched file pages are recorded with explicit evidence or holds; three original Met candidates were rechecked against the object API. Existing app artwork is considered for reuse, not presumed cleared.

The branch-only workflow runs acquisition on official Commons and Metropolitan Museum catalog APIs. It preserves exact source records, source license claims, creator attribution, explicit holds, download and WebP hashes, errors and review status. It stages at most two images per entry, including discovery results when the seed is absent or not eligible. Source metadata claims are not conclusive proof of rights or accurate identity, especially for modern photographs of art. Automated search results must be checked for subject and suitability. No asset is designated approved by this tool, no active publication data changes, and no main deployment is triggered.

Run locally with Python 3.12 and Pillow 11.3.0: python tools/saints-artwork/acquire.py --output artwork-review

The workflow artifact contains the single review gallery, report and downloaded candidate images. Its summary and report are saved to this research branch. Review uncertain records before any public app release. Preserve all license attribution and changes for CC BY/SA candidates.

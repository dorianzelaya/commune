"""Acquire the exact Walters Museum public-domain portrait, then update Learn atomically."""
from pathlib import Path
import hashlib
import io
import json
import urllib.request
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://upload.wikimedia.org/wikipedia/commons/4/4b/Ary_Scheffer_-_Christ_Weeping_Over_Jerusalem_-_Walters_37111.jpg"
SHA1 = "5c2ce0e7351133f23b1d20e820c3db1ba49b69b1"
req = urllib.request.Request(SOURCE, headers={"User-Agent": "CommuneArtwork/1.0 (https://github.com/dorianzelaya/commune; public-domain artwork acquisition)"})
with urllib.request.urlopen(req, timeout=60) as response:
    raw = response.read(2_000_001)
assert len(raw) == 1304724, "Unexpected source length"
assert hashlib.sha1(raw).hexdigest() == SHA1, "Source hash mismatch"
with Image.open(io.BytesIO(raw)) as image:
    assert image.format == "JPEG" and image.size == (1231, 1800)
    image.load()
    image = image.convert("RGB")
    image.thumbnail((720, 1050), Image.Resampling.LANCZOS)
    width, height = image.size
    out = io.BytesIO()
    image.save(out, "WEBP", quality=88, method=6)
    optimized = out.getvalue()
assert len(optimized) < 300000
with Image.open(io.BytesIO(optimized)) as check:
    assert check.format == "WEBP" and check.size == (width, height)
    check.verify()

asset = "christ-weeping-jerusalem-scheffer-1851.webp"
learn = ROOT / "frontend/src/pages/Learn.jsx"
strings = ROOT / "frontend/src/i18n/strings.js"
jsx = learn.read_text()
old = 'src="/learn/christ.jpg"\n                    alt=""\n                    width="520"\n                    height="650"'
new = f'src="/learn/{asset}"\n                    alt=""\n                    width="{width}"\n                    height="{height}"'
assert jsx.count(old) == 1
jsx = jsx.replace(old, new)
locales = strings.read_text()
old_caption = "'learn.plateCaption': 'Heinrich Hofmann, 1889',"
assert locales.count(old_caption) == 2
locales = locales.replace(old_caption, "'learn.plateCaption': 'Christ Weeping Over Jerusalem (1851) — Ary Scheffer',", 1)
locales = locales.replace(old_caption, "'learn.plateCaption': 'Cristo llorando sobre Jerusalén (1851) — Ary Scheffer',", 1)

record = {
    "title": "Christ Weeping Over Jerusalem",
    "artist": "Ary Scheffer (1795–1858)",
    "date": 1851,
    "institution": "The Walters Art Museum",
    "accession": "37.111",
    "credit": "Acquired by William T. or Henry Walters, 1882",
    "source": "https://art.thewalters.org/object/37.111/",
    "rights_policy": "https://thewalters.org/about/policies/rights-reproductions/",
    "source_file_record": "https://commons.wikimedia.org/w/index.php?title=File:Ary_Scheffer_-_Christ_Weeping_Over_Jerusalem_-_Walters_37111.jpg&oldid=1053052498",
    "source_image": SOURCE,
    "source_sha1": SHA1,
    "source_sha256": hashlib.sha256(raw).hexdigest(),
    "asset_sha256": hashlib.sha256(optimized).hexdigest(),
    "license": "Public domain (museum-donated reproduction; museum object record CC0)",
    "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
    "rights_evidence": "Original French painting by artist deceased 1858; held by Walters collection since 1882. Source-country and US copyright expired. Museum explicitly dedicates the reproduction to the public domain, Commons VRT ticket 2012021710000834; museum object record marks CC0. Exact Commons image visually reviewed before acquisition; source bytes pinned to published SHA-1.",
    "modification": "Proportionally resized and converted to WebP; no baked-in crop. Existing Learn arch frame crops at display time.",
    "asset": "/learn/" + asset,
    "width": width, "height": height, "bytes": len(optimized),
    "caption": {"en": "Christ Weeping Over Jerusalem (1851) — Ary Scheffer", "es": "Cristo llorando sobre Jerusalén (1851) — Ary Scheffer"},
}
# Write only after all source and target checks pass.
(ROOT / "frontend/public/learn" / asset).write_bytes(optimized)
(ROOT / "frontend/public/learn/christ-weeping-jerusalem-scheffer-1851.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
learn.write_text(jsx)
strings.write_text(locales)
print(json.dumps(record, ensure_ascii=False, indent=2))

#!/usr/bin/env python3
"""Review preparation from the completed first-run artifact. No publication."""
import base64
import hashlib
import io
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from acquire import commons_candidate, mwquery, stage, write_report

base = Path(__file__).resolve().parent
plan = json.loads((base / "review-plan.json").read_text())
prior = Path(sys.argv[1])
output = Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=True)
images = output / "images"
images.mkdir(exist_ok=True)
review = output / "contact"
review.mkdir(exist_ok=True)
prior_report = json.loads((prior / "report.json").read_text())
by_id = {r["id"]: r for r in prior_report["entries"]}
assert len(by_id) == 264
selected = []
for entry in plan["met_catalog_selected"]:
    original = next(c for c in by_id[entry["id"]]["candidates"] if c.get("local_image") == entry["asset"])
    source = prior / entry["asset"]
    raw = source.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == entry["optimized_sha256"]
    assert original["object_id"] == entry["object_id"]
    assert original["rights_screen"] == "source_claim_cc0"
    name = entry["id"] + ".webp"
    (images / name).write_bytes(raw)
    selected.append(dict(entry, local_image="images/" + name, verified_asset_hash=True, production_approved=False))
# Preserve authoritative source evidence and exact reviewed identities in a
# separate file. No loosening of the automated rights gate on missing metadata.
targeted = []
for entry in plan["additional_exact_sources"]:
    row = dict(entry, production_approved=False)
    try:
        pages = mwquery(titles="File:" + entry["file"], redirects=1)
        if len(pages) != 1:
            raise ValueError("exact file lookup did not resolve uniquely")
        c = commons_candidate(pages[0])
        row["catalog"] = c
        if c.get("title") != entry["file"]:
            raise ValueError("returned title differs from reviewed file")
        if entry["rights"] == "hold":
            row["status"] = "held_for_rights_or_subject"
        else:
            # The source record was inspected, not merely inferred from a
            # search result. If metadata is missing, retain the explicit
            # human-readable source evidence but require the exact license
            # family to agree before staging.
            lic = c.get("license", "").lower()
            url = c.get("license_url") or ""
            agrees = (
                entry["rights"] == "pd" and (lic in ("public domain", "pd", "public domain mark", "pdm") or "/publicdomain/mark/" in url)
                or entry["rights"] == "cc0" and ("cc0" in lic or "/publicdomain/zero/" in url)
                or entry["rights"] == "ccby" and ("cc by-sa 4.0" in lic or "/licenses/by-sa/4.0/" in url)
            )
            if not agrees or c.get("restrictions", "").lower() not in ("", "none", "false"):
                row["status"] = "metadata_disagreement"
            else:
                c["rights_screen"] = "explicit_source_record_reviewed"
                c["license_url"] = {"pd":"https://creativecommons.org/publicdomain/mark/1.0/", "cc0":"https://creativecommons.org/publicdomain/zero/1.0/", "ccby":"https://creativecommons.org/licenses/by-sa/4.0/"}[entry["rights"]]
                c["artist"] = entry["artist"]
                stage(c, images, entry["id"], 90)
                row["status"] = "staged_pending_visual_review" if c.get("local_image") else "download_failed"
    except Exception as exc:
        row["status"] = "lookup_failed"
        row["error"] = str(exc)
    targeted.append(row)
# Compact visual evidence for the assistant: only institutional CC0 works,
# already explicitly cleared for redistribution by the museum. Do not place
# ambiguous Commons images on the public review branch.
for number, start in enumerate(range(0, len(selected), 12), 1):
    items = selected[start:start + 12]
    sheet = Image.new("RGB", (800, 260 * ((len(items) + 3) // 4)), "#f4f1e9")
    draw = ImageDraw.Draw(sheet)
    for i, row in enumerate(items):
        x, y = (i % 4) * 200, (i // 4) * 260
        with Image.open(output / row["local_image"]) as img:
            tile = ImageOps.contain(img.convert("RGB"), (182, 210))
        sheet.paste(tile, (x + (200-tile.width)//2, y + (212-tile.height)//2))
        label = row["id"].replace("-", " ")
        words = label.split()
        line = ""
        lines = []
        for word in words:
            if len(line + " " + word) > 25:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        lines.append(line)
        draw.multiline_text((x+8, y+216), "\n".join(lines[:2]), fill="#242124", spacing=2)
        draw.text((x+8, y+244), str(row["object_id"]), fill="#665d56")
    buf = io.BytesIO()
    sheet.save(buf, "JPEG", quality=68, optimize=True)
    (review / f"sheet-{number:02d}.b64").write_text(base64.b64encode(buf.getvalue()).decode("ascii"))
    (review / f"sheet-{number:02d}.json").write_text(json.dumps([{"id":r["id"],"object_id":r["object_id"],"hash":r["optimized_sha256"]} for r in items], indent=2))
result = {
    "institutional_catalog_selected": len(selected),
    "source_reviewed_targeted": len(targeted),
    "new_targeted_staged": sum(r["status"] == "staged_pending_visual_review" for r in targeted),
    "octave_reuse_proposals": len(plan["liturgical_artwork_reuse"]),
    "visual_review_pending": len(selected) + sum(r["status"] == "staged_pending_visual_review" for r in targeted),
    "production_approved": 0,
    "selected": selected, "targeted": targeted,
    "rejected_first_pass_subjects": plan["rejected_first_pass_subjects"],
    "liturgical_artwork_reuse": plan["liturgical_artwork_reuse"],
}
(output / "review-results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False))
print({k:v for k,v in result.items() if isinstance(v,int)})

#!/usr/bin/env python3
"""Install reviewed follow-up artwork, validating each file hash. Research only."""
import hashlib
import io
import json
import sys
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
plan=json.loads((ROOT/"tools/saints-artwork/followup-clearance-plan.json").read_text())
roots={"clearance":Path(sys.argv[1]),"exact":Path(sys.argv[2])}
path=ROOT/"docs/saints-artwork-research/cleared-assets.json"
manifest=json.loads(path.read_text())
assert len(manifest["cleared"])==plan["prior_cleared_count"]
ids={r["id"] for r in manifest["cleared"]}
for row in plan["new_cleared"]:
    assert row["id"] not in ids and row["research_status"]=="cleared"
    assert row["production_approved"] is False
    assert row["source_url"] and row["license_url"] and row["rights_evidence"]
    raw=(roots[row["artifact"]]/row["artifact_path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row["sha256"], row["id"]
    with Image.open(io.BytesIO(raw)) as img:
        assert img.format=="WEBP"
        img.verify()
    asset=ROOT/row["asset_path"]
    asset.write_bytes(raw)
    manifest["cleared"].append(row)
    ids.add(row["id"])
for row in manifest["cleared"]:
    assert hashlib.sha256((ROOT/row["asset_path"]).read_bytes()).hexdigest()==row["sha256"]
alias_ids={r["id"] for r in manifest["shared_artwork"]}
for alias in plan["new_shared"]:
    assert alias["id"] not in ids|alias_ids and alias["source_id"] in ids
    manifest["shared_artwork"].append(alias)
    alias_ids.add(alias["id"])
manifest["followup_review_commit"]=plan["source_report_commit"]
manifest["held_discovery"]=plan["held_discovery"]
assert manifest["production_approved"] is False
path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
credits=[{"asset":r["url"],"title":r["title"],"creator":r["artist"],"credit":r.get("credit"),
          "source_url":r["source_url"],"license":r["license"],"license_url":r["license_url"],
          "modification":r["modification"],"sha256":r["sha256"]} for r in manifest["cleared"]]
(ROOT/"frontend/public/saints-artwork/credits.json").write_text(json.dumps(credits,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
inventory=json.loads((ROOT/"tools/saints-artwork/inventory.json").read_text())
remaining={r["id"] for r in plan["remaining"]}
assert not (remaining & (ids|alias_ids))
assert {r["id"] for r in inventory["rows"]}==remaining|ids|alias_ids
summary={"research_cleared":len(ids),"shared_artwork":len(alias_ids),"cleared_profile_coverage":len(ids|alias_ids),
         "remaining":len(remaining),"production_approved":0}
(ROOT/"docs/saints-artwork-research/followup-review-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(summary)

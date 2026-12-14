#!/usr/bin/env python3
"""Recover only previously reviewed, hash-bound artwork bytes. Never clear new images."""
import hashlib
import io
import json
import sys
from pathlib import Path
from PIL import Image, ImageOps
from acquire import request, LIMIT, IMAGE_HOSTS

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "tools/saints-artwork/review-41-plan.json"
REPORT = ROOT / "docs/saints-artwork-research/book-retry-report.json"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verify(raw, expected):
    if sha(raw) != expected:
        raise ValueError("Reviewed WebP SHA-256 mismatch")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format != "WEBP":
            raise ValueError("Expected WebP")
        im.verify()

def main():
    source = Path(sys.argv[1])
    plan = json.loads(PLAN.read_text())
    report = json.loads(REPORT.read_text())
    assert plan["source_report_commit"] == "332cc18aed3bd37fd9938e5fc2b0d9cfe181421f"
    assert {r["id"] for r in plan["new_cleared"]} == {"carlo-acutis","christopher-magallanes-and-companions","eusebius-of-vercelli","jerome-emiliani","john-leonardi"}
    for row in plan["new_cleared"]:
        assert row["research_status"] == "cleared" and row["production_approved"] is False
        matches = [c for entry in report if entry["id"] == row["id"]
                   for c in entry["candidates"] if c.get("local_image") == row["artifact_path"]]
        assert len(matches) == 1
        c = matches[0]
        assert c["source_url"] == row["source_url"]
        assert c.get("source_sha1") == row.get("source_sha1")
        assert c["downloaded_sha256"] == row["downloaded_sha256"]
        assert c["optimized_sha256"] == row["sha256"]
        dest = source / row["artifact_path"]
        if dest.is_file():
            try:
                verify(dest.read_bytes(), row["sha256"])
                print(row["id"], "verified prior artifact", flush=True)
                continue
            except ValueError:
                print(row["id"], "artifact hash mismatch; attempting exact-source recovery", flush=True)
        raw = request(c["downloaded_url"], LIMIT, IMAGE_HOSTS)
        if sha(raw) != row["downloaded_sha256"]:
            raise ValueError(row["id"] + ": original reviewed download changed; fresh visual review required")
        with Image.open(io.BytesIO(raw)) as original:
            original.load()
            image = ImageOps.exif_transpose(original).convert("RGB")
            image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            image.save(out, "WEBP", quality=87, method=4)
        data = out.getvalue()
        verify(data, row["sha256"])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(row["id"], "recovered exact reviewed bytes", flush=True)

if __name__ == "__main__":
    main()

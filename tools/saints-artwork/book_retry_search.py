#!/usr/bin/env python3
"""Follow-up Saints & Feasts acquisition. Discovery only; never approves publication."""
import base64
import copy
import hashlib
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from acquire import IMAGE_HOSTS, MET, api, commons_candidate, met_candidate, mwquery, norm, stage, request

ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "tools/saints-artwork/review-book-retry-plan.json"
RESEARCH = ROOT / "docs/saints-artwork-research"
MAX_STAGED_PER_ID = 20
MAX_CANDIDATES_PER_ID = 30

ALIASES = {
    "carlo-acutis": ["Carlo Acutis", "Blessed Carlo Acutis", "San Carlo Acutis"],
    "angela-merici": ["Angela Merici", "Angela de Merici", "Sant'Angela Merici"],
    "anthony-mary-claret": ["Anthony Mary Claret", "Antonio Maria Claret", "Antoni Maria Claret"],
    "columban": ["Columbanus", "Saint Columban", "San Colombano", "Colomban de Luxeuil"],
    "john-eudes": ["John Eudes", "Jean Eudes", "Saint Jean Eudes"],
    "christopher-magallanes-and-companions": ["Christopher Magallanes", "Cristobal Magallanes", "Mexican martyrs Cristero"],
    "miguel-agustin-pro": ["Miguel Agustin Pro", "Miguel Pro", "Blessed Miguel Pro"],
    "josephine-bakhita": ["Josephine Bakhita", "Giuseppina Bakhita", "Saint Bakhita"],
    "maria-goretti": ["Maria Goretti", "Marietta Goretti", "Santa Maria Goretti"],
    "charbel-makhlouf": ["Charbel Makhlouf", "Saint Charbel", "Sharbel Makhluf", "Annaya hermitage"],
    "eusebius-of-vercelli": ["Eusebius of Vercelli", "Eusebio di Vercelli", "Eusebe de Verceil"],
    "anthony-zaccaria": ["Anthony Mary Zaccaria", "Antonio Maria Zaccaria", "San Antonio Maria Zaccaria"],
    "jerome-emiliani": ["Jerome Emiliani", "Girolamo Emiliani", "Girolamo Miani"],
    "john-leonardi": ["John Leonardi", "Giovanni Leonardi", "San Giovanni Leonardi"],
    "pancras-of-rome": ["Pancras of Rome", "Saint Pancratius", "San Pancrazio", "San Pancracio"],
    "charles-lwanga-and-companions": ["Charles Lwanga", "Uganda martyrs", "Martyrs of Uganda", "Karoli Lwanga"],
}

PRIOR_REPORTS = (
    "book-report.json", "next-report.json", "direct-report.json", "comparison-report.json", "manuscript-report.json", "followup-report.json",
    "remaining-report.json", "held-source-report.json", "final-target-report.json",
    "context-report.json", "publication-report.json", "museum-report.json",
    "historical-report.json", "catalog-report.json", "archival-report.json",
    "broad-report.json", "precise-report.json", "institutional-followup-report.json",
    "archive-report.json", "category-report.json", "exact-report.json",
    "targeted-report.json",
)

def load_prior_rejections(entry_id, plan):
    rejected = {
        item.get("source_url")
        for item in plan.get("decisions", [])
        if item.get("id") == entry_id
        and item.get("decision") == "not_selected"
        and item.get("source_url")
    }
    for filename in PRIOR_REPORTS:
        path = RESEARCH / filename
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            rows = data.get("entries", []) if isinstance(data, dict) else data
            for old in rows:
                if old.get("id") != entry_id:
                    continue
                for candidate in old.get("candidates", []):
                    if candidate.get("local_image") and candidate.get("source_url"):
                        rejected.add(candidate["source_url"])
        except (OSError, ValueError, TypeError):
            continue
    return rejected

def screened_commons(page):
    # Canonicalize the trailing slash only when the exact matching license category is present.
    p=copy.deepcopy(page)
    meta=(p.get("imageinfo") or [{}])[0].get("extmetadata",{})
    u=meta.get("LicenseUrl",{}).get("value","")
    match=re.fullmatch(r"https://creativecommons.org/licenses/(by(?:-sa)?)/(2\.0|2\.5|3\.0|4\.0)",u)
    if match:
        cat="Category:CC-"+match.group(1).upper()+"-"+match.group(2)
        if cat in [c.get("title") for c in p.get("categories",[])]:
            meta["LicenseUrl"]["value"]=u+"/"
    return commons_candidate(p)

def process_entry(row, plan, image_dir):
    entry_id = row["id"]
    query = row.get("query", entry_id.replace("-", " "))
    candidates, errors, seen = [], [], set()
    rejected = load_prior_rejections(entry_id, plan)

    def add(candidate, evidence=None, exact=False, force_hold=None):
        source = candidate.get("source_url") or candidate.get("original_url")
        if not source or source in seen:
            return
        if not exact and source in rejected:
            return
        seen.add(source)
        if evidence:
            candidate["source_evidence"] = evidence
        if force_hold:
            candidate["rights_screen"] = "hold"
            candidate["hold_reason"] = force_hold
        candidates.append(candidate)
        staged_count = sum(bool(item.get("local_image")) for item in candidates)
        if candidate.get("rights_screen") != "hold" and staged_count < MAX_STAGED_PER_ID:
            stage(candidate, image_dir, entry_id, len(candidates))

    # Exact targets receive first priority. They still pass the ordinary source-rights screen.
    for seed in plan.get("exact", []):
        if seed.get("id") != entry_id:
            continue
        provider = seed.get("provider")
        try:
            if provider == "ia-book":
                # Exact catalog identifiers only; full-page scans staged for visual review, never automatically cleared.
                ident=seed["identifier"]
                assert ident in {"lifeofsaintangel00pare","lifeofsaintangel00sheauoft","lifeofthevenerab00montuoft","FatherEudes"}
                metadata=json.loads(request("https://archive.org/metadata/"+ident,5*1024*1024,{"archive.org"}))
                assert metadata["metadata"]["identifier"]==ident
                assert not metadata["metadata"].get("access-restricted-item") in ("true",True)
                IMAGE_HOSTS.update({"archive.org","iiif.archive.org"})
                for host in (metadata.get("d1"),metadata.get("d2"),metadata.get("server")):
                    if host and re.fullmatch(r"ia[0-9]+[a-z0-9.-]*\.archive\.org",host):
                        IMAGE_HOSTS.add(host)
                for page in seed["pages"]:
                    assert isinstance(page,int) and 0<=page<=15
                    url="https://archive.org/download/"+ident+"/page/n"+str(page)+"_large.jpg"
                    add({"provider":"ia-book","title":seed["title"]+" — scan leaf "+str(page),"artist":"Unidentified historical illustrator; subject pending review","credit":seed["credit"],"date":seed["date"],"source_url":"https://archive.org/details/"+ident+"/page/n"+str(page)+"/mode/1up","image_url":url,"original_url":url,"license":"Public domain historical edition; page content pending review","license_url":"https://creativecommons.org/publicdomain/mark/1.0/","rights_screen":"source_claim_public_domain_pending_page_review","approval":"not_approved","book_identifier":ident,"scan_leaf":page},seed["evidence"],exact=True)
            elif provider == "claret-archive":
                # Preserve the archival lead without scraping or redistributing images
                # whose archive terms have not been established.
                add({
                    "provider": provider,
                    "title": "Claretian 1928 photogravure postcard series",
                    "artist": "Antoine-Rene Trinquart identified as a possible photographer; exact plate match pending",
                    "source_url": seed["source_url"],
                    "license": "Unverified — archival comparison only",
                    "rights_screen": "hold",
                    "approval": "not_approved",
                }, seed.get("evidence"), exact=True,
                    force_hold="Archive reference is research evidence only; no image redistribution rights established.")
            elif provider == "met":
                obj = api(MET + "/objects/" + str(seed["object"]))
                if obj.get("objectID") != seed["object"]:
                    raise ValueError("Met object ID mismatch")
                add(met_candidate(obj, seed.get("title")), seed.get("evidence"), exact=True)
            elif provider == "rijks-commons":
                assert seed["object"]=="RP-P-1950-531"
                pages=mwquery(generator="search",gsrnamespace=6,gsrsearch='intitle:"'+seed["object"]+'"',gsrlimit=10)
                for page in pages:
                    c=screened_commons(page)
                    if seed["object"] not in c["title"] or "rijksmuseum" not in (c.get("credit","")+" "+c.get("description","")+" "+" ".join(c.get("categories",[]))).lower():continue
                    add(c,seed["evidence"],exact=True)
            elif provider == "commons":
                pages = mwquery(titles="File:" + seed["file"], redirects=1)
                if len(pages) != 1:
                    raise ValueError("exact Commons file did not resolve uniquely")
                candidate = screened_commons(pages[0])
                if seed.get("expected_sha1"):
                    # Narrow exact-source metadata completion, never publication approval.
                    assert entry_id=="eusebius-of-vercelli" and candidate["source_sha1"]==seed["expected_sha1"]
                    assert candidate["license"]=="Public domain" and not candidate.get("restrictions")
                    assert "Category:PD US expired" in candidate["categories"]
                    assert not any(x in " ".join(candidate["categories"]).lower() for x in ("deletion requests","missing license","no permission","copyright violations","missing permission"))
                    if candidate.get("hold_reason") in ("incomplete creator/subject metadata","PD claim without visible supporting category"):
                        candidate["artist"]="Unidentified ancient scribe; unidentified 1896 printed reproduction"
                        candidate["description"]="Codex Vercellensis, John 16:23–30; historical plate published in New York in 1896."
                        candidate["rights_screen"]="source_claim_public_domain_pending_publication_check"
                        candidate["license_url"]="https://creativecommons.org/publicdomain/mark/1.0/"
                        candidate.pop("hold_reason",None)
                force_hold = None
                title = candidate.get("title", "")
                if entry_id == "charbel-makhlouf" and title == "Pan Annaya in Winter.JPG":
                    force_hold = "Photograph includes later 1974 church; architecture and local reuse rights need review."
                elif entry_id == "charles-lwanga-and-companions" and title == "Karoli Lwanga and his followers.jpg":
                    force_hold = "Modern 1962 painting permission chain is not independently verified."
                elif entry_id == "miguel-agustin-pro":
                    force_hold = "Named photographer conflicts with anonymous public-domain claim; original publication rights unresolved."
                add(candidate, seed.get("evidence"), exact=True, force_hold=force_hold)
            else:
                candidates.append({
                    **seed,
                    "rights_screen": "hold",
                    "approval": "not_approved",
                    "hold_reason": "Unsupported source adapter; manual source review required.",
                })
        except Exception as error:
            errors.append({"seed": seed, "error": str(error)[:300]})

    return {
        "id": entry_id,
        "query": query,
        "candidates": candidates,
        "errors": errors,
        "staged_images": sum(bool(item.get("local_image")) for item in candidates),
        "production_approved": False,
    }

def create_contact_sheets(output, rows):
    contact = output / "contact"
    contact.mkdir(parents=True, exist_ok=True)
    staged = [
        dict(candidate, id=row["id"])
        for row in rows
        for candidate in row["candidates"]
        if candidate.get("local_image")
    ]
    for number, start in enumerate(range(0, len(staged), 12), 1):
        group = staged[start:start + 12]
        sheet = Image.new("RGB", (1000, 330 * ((len(group) + 3) // 4)), "#f4f1e9")
        draw = ImageDraw.Draw(sheet)
        for index, candidate in enumerate(group):
            path = output / candidate["local_image"]
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != candidate["optimized_sha256"]:
                raise ValueError("Contact sheet hash mismatch: " + str(path))
            with Image.open(io.BytesIO(raw)) as source:
                tile = ImageOps.contain(source.convert("RGB"), (232, 240))
            x, y = (index % 4) * 250, (index // 4) * 330
            sheet.paste(tile, (x + (250 - tile.width) // 2, y + (244 - tile.height) // 2))
            for line, key in enumerate(("id", "title", "provider")):
                label = str(candidate.get(key, "")).encode("ascii", "replace").decode()[:35]
                draw.text((x + 8, y + 248 + line * 22), label, fill="#242124")
        buffer = io.BytesIO()
        sheet.save(buffer, "JPEG", quality=72, optimize=True)
        (contact / f"source-{number:02d}.b64").write_text(base64.b64encode(buffer.getvalue()).decode("ascii"))
        (contact / f"source-{number:02d}.json").write_text(json.dumps(group, ensure_ascii=False, indent=2))

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: comparison_search.py OUTPUT_DIR")
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    images = output / "images"
    images.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    rows = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for row in pool.map(lambda item: process_entry(item, plan, images), plan["remaining"]):
            rows.append(row)
            print(row["id"], row["staged_images"], flush=True)
            (output / "report.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    create_contact_sheets(output, rows)
    summary = {
        "expected_remaining": len(plan["remaining"]),
        "processed": len(rows),
        "entries_with_staged_images": sum(bool(row["staged_images"]) for row in rows),
        "staged_images": sum(row["staged_images"] for row in rows),
        "candidates": sum(len(row["candidates"]) for row in rows),
        "entries_with_errors": sum(bool(row["errors"]) or any(c.get("download_error") for c in row["candidates"]) for row in rows),
        "download_failures": sum(bool(c.get("download_error")) for row in rows for c in row["candidates"]),
        "production_approved": 0,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()

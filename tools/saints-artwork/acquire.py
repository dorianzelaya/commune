#!/usr/bin/env python3
"""One-pass, read-only artwork acquisition. Nothing here approves publication."""
import argparse
import hashlib
import html
import io
import json
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageOps

BASE = Path(__file__).resolve().parent
COMMONS = "https://commons.wikimedia.org/w/api.php"
MET = "https://collectionapi.metmuseum.org/public/collection/v1"
MET_POLICY = "https://www.metmuseum.org/policies/image-resources"
CC0 = "https://creativecommons.org/publicdomain/zero/1.0/"
PD_MARK = "https://creativecommons.org/publicdomain/mark/1.0/"
IMAGE_HOSTS = {"upload.wikimedia.org", "thumb.wikimedia.org", "images.metmuseum.org"}
USER_AGENT = "CommuneArtworkResearch/1.0 (https://github.com/dorianzelaya/commune; public domain artwork research)"
LIMIT = 20 * 1024 * 1024

class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        self.parts.append(data)

def clean(value):
    parser = Text()
    parser.feed(str(value or ""))
    return " ".join(" ".join(parser.parts).split())

def norm(value):
    return " ".join(re.findall(r"[a-z0-9]+", unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode().lower()))

def request(url, limit, allowed):
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in allowed:
        raise ValueError("unapproved host")
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=18) as response:
                if urlparse(response.url).scheme != "https" or urlparse(response.url).hostname not in allowed:
                    raise ValueError("unexpected redirect")
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError("response too large")
                return data
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            wait = error.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 30) if wait.isdigit() else 2 ** attempt)
        except URLError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

def api(url, **params):
    if params:
        url += "?" + urlencode(params)
    host = urlparse(url).hostname
    if host not in {"commons.wikimedia.org", "collectionapi.metmuseum.org"}:
        raise ValueError("unexpected catalog endpoint")
    result = json.loads(request(url, 5 * 1024 * 1024, {host}))
    if "error" in result:
        raise ValueError(str(result["error"])[:240])
    return result

def mwquery(**params):
    return api(COMMONS, action="query", format="json", formatversion=2,
               prop="imageinfo|categories", iiprop="url|size|sha1|mime|extmetadata",
               iiurlwidth=1200, cllimit=100, maxlag=5, **params).get("query", {}).get("pages", [])

def commons_candidate(page):
    info = (page.get("imageinfo") or [{}])[0]
    metadata = info.get("extmetadata", {})
    def value(key):
        return clean(metadata.get(key, {}).get("value"))
    license_name = value("LicenseShortName")
    license_url = value("LicenseUrl")
    artist = value("Artist") or value("Attribution")
    description = value("ImageDescription")
    restrictions = value("Restrictions")
    categories = [c.get("title", "") for c in page.get("categories", [])]
    category_text = " ".join(categories).lower()
    source = info.get("descriptionurl")
    original = info.get("url")
    data = {
        "provider": "commons", "title": page.get("title", "").removeprefix("File:"),
        "artist": artist, "description": description[:2000], "credit": value("Credit")[:1000],
        "source_url": source, "original_url": original, "image_url": info.get("thumburl") or original,
        "source_sha1": info.get("sha1"), "original_width": info.get("width"),
        "original_height": info.get("height"), "license": license_name, "license_url": license_url,
        "restrictions": restrictions, "copyrighted": value("Copyrighted"),
        "attribution_required": value("AttributionRequired"),
        "categories": categories, "rights_screen": "hold",
        "approval": "not_approved",
    }
    if not source or not original or not info.get("mime", "").startswith("image/"):
        data["hold_reason"] = "missing source record or raster image"
    elif restrictions and restrictions.lower() not in ("none", "false"):
        data["hold_reason"] = "source reports restrictions"
    elif not artist or not description:
        data["hold_reason"] = "incomplete creator/subject metadata"
    elif any(s in category_text for s in ("deletion requests", "missing license", "no permission", "copyright violations", "no source", "missing permission")):
        data["hold_reason"] = "Commons maintenance flag"
    elif license_name.lower() in ("cc0", "cc0 1.0") and "/publicdomain/zero/1.0" in license_url:
        data["rights_screen"] = "source_claim_cc0"
    elif license_name.lower() in ("public domain", "pd", "public domain mark", "pdm"):
        # Require a specific documented PD category, not a filename or a generic claim.
        # Preserve the source-country and US review as separate editorial gates.
        if re.search(r"pd[- ]old[- ](?:70|80|95|100)(?:[- ]expired|[- ]auto[- ]expired)|pd[- ]us[- ]expired|pd[- ]art|pd[- ]self|cc[- ]pd[- ]mark", category_text):
            data["rights_screen"] = "source_claim_public_domain"
            data["license_url"] = PD_MARK
        else:
            data["hold_reason"] = "PD claim without visible supporting category"
    elif re.fullmatch(r"CC BY(?:-SA)? (?:2\.0|2\.5|3\.0|4\.0)", license_name, re.I) and re.match(r"^https?://creativecommons\.org/licenses/by(?:-sa)?/(?:2\.0|2\.5|3\.0|4\.0)/", license_url):
        # A license for a photograph does not necessarily cover a modern artwork
        # depicted by it. Hold these until both rights layers are established.
        if re.search(r"\b(statue|sculpture|painting|mural|artwork|portrait painting|stained glass|icon|relief|monument)\b", description, re.I):
            data["hold_reason"] = "underlying work rights require independent review"
        else:
            data["rights_screen"] = "source_claim_cc_attribution"
    else:
        data["hold_reason"] = "unsupported or uncertain license"
    return data

def met_candidate(obj, expected=None):
    data = {
        "provider": "met", "title": obj.get("title"), "artist": obj.get("artistDisplayName") or "Unknown",
        "date": obj.get("objectDate"), "credit": obj.get("creditLine"), "source_url": obj.get("objectURL"),
        "object_id": obj.get("objectID"), "original_url": obj.get("primaryImage"),
        "image_url": obj.get("primaryImageSmall") or obj.get("primaryImage"),
        "rights_screen": "hold", "approval": "not_approved", "policy_url": MET_POLICY,
    }
    if expected and norm(expected) != norm(obj.get("title")):
        data["hold_reason"] = "object title differs from handoff; verify identity"
    elif obj.get("isPublicDomain") is not True or not obj.get("primaryImage"):
        data["hold_reason"] = "no explicit open-access primary image"
    else:
        data.update(rights_screen="source_claim_cc0", license="CC0 1.0", license_url=CC0)
    return data

def stage(candidate, directory, entry_id, number):
    if candidate.get("rights_screen") == "hold":
        return
    try:
        url = candidate.get("image_url")
        if not url:
            raise ValueError("no image URL")
        raw = request(url, LIMIT, IMAGE_HOSTS)
        with Image.open(io.BytesIO(raw)) as original:
            original.load()
            if min(original.size) < 280:
                raise ValueError("image too small")
            image = ImageOps.exif_transpose(original).convert("RGB")
            image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            name = entry_id.replace(":", "_") + "-" + str(number) + ".webp"
            out = directory / name
            image.save(out, "WEBP", quality=87, method=4)
            candidate.update(
                local_image="images/" + name, downloaded_url=url,
                downloaded_sha256=hashlib.sha256(raw).hexdigest(),
                optimized_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                width=image.width, height=image.height, asset_status="staged_pending_review",
                modification="Converted to WebP, resized proportionally if necessary; no crop.",
            )
    except Exception as error:
        candidate.update(asset_status="download_failed", download_error=str(error)[:300])

def process(row, directory):
    candidates, errors, seen = [], [], set()
    def add(candidate, seed=None):
        key = candidate.get("source_url") or candidate.get("original_url")
        if not key or key in seen:
            return
        seen.add(key)
        if seed:
            candidate["prior_evidence"] = seed
            if seed.get("review") == "hold":
                candidate["rights_screen"] = "hold"
                candidate["hold_reason"] = seed["evidence"]
        candidates.append(candidate)
        # Up to two screened images per entry. Never stage an explicitly held file.
        if sum(bool(c.get("local_image")) for c in candidates) < 2:
            stage(candidate, directory, row["id"], len(candidates))

    for seed in row["seeds"]:
        try:
            if seed["provider"] == "met":
                obj = api(MET + "/objects/" + str(seed["object"]))
                if obj.get("objectID") != seed["object"]:
                    raise ValueError("catalog object ID mismatch")
                add(met_candidate(obj, seed.get("title")), seed)
            elif seed["provider"] == "commons":
                for page in mwquery(titles="File:" + seed["file"], redirects=1):
                    add(commons_candidate(page), seed)
            else:
                # Reuse candidates and unsupported catalogs are preserved, never cleared by assumption.
                candidates.append(dict(seed, rights_screen="hold", approval="not_approved",
                                       hold_reason="verify original source and exact reproduction rights"))
        except Exception as error:
            errors.append({"seed": seed, "error": str(error)[:300]})
    if not any(c.get("local_image") for c in candidates):
        # Search official Commons file records, not image thumbnails scraped from web search.
        # Search is discovery only: no result is assumed to depict the requested person.
        try:
            query = '"' + row["query"].replace('"', "") + '" filetype:bitmap'
            pages = mwquery(generator="search", gsrnamespace=6, gsrsearch=query, gsrlimit=6)
            if not pages:
                pages = mwquery(generator="search", gsrnamespace=6,
                                gsrsearch=row["query"] + " filetype:bitmap", gsrlimit=6)
            for page in sorted(pages, key=lambda p: p.get("index", 99)):
                add(commons_candidate(page))
                if sum(bool(c.get("local_image")) for c in candidates) >= 2:
                    break
        except Exception as error:
            errors.append({"discovery": "commons", "error": str(error)[:300]})
    if not any(c.get("local_image") for c in candidates):
        try:
            results = api(MET + "/search", hasImages="true", q=row["query"])
            for object_id in (results.get("objectIDs") or [])[:4]:
                add(met_candidate(api(MET + "/objects/" + str(object_id))))
                if sum(bool(c.get("local_image")) for c in candidates) >= 2:
                    break
        except Exception as error:
            errors.append({"discovery": "met", "error": str(error)[:300]})
    return {"id": row["id"], "query": row["query"], "candidates": candidates, "errors": errors,
            "status": "staged_pending_review" if any(c.get("local_image") for c in candidates) else "unresolved",
            "production_approved": False}

def write_report(output, rows):
    summary = {"expected": 264, "processed": len(rows),
               "entries_with_staged_image": sum(r["status"] == "staged_pending_review" for r in rows),
               "unresolved": sum(r["status"] == "unresolved" for r in rows),
               "staged_images": sum(bool(c.get("local_image")) for r in rows for c in r["candidates"]),
               "source_claims_screened": sum(c.get("rights_screen") != "hold" for r in rows for c in r["candidates"]),
               "production_approved": 0,
               "entries_with_errors": sum(bool(r["errors"]) for r in rows)}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (output / "report.json").write_text(json.dumps({"summary": summary, "entries": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    esc = lambda x: html.escape(str(x or ""), quote=True)
    cards = []
    for row in rows:
        images = []
        for c in row["candidates"]:
            if not c.get("local_image"):
                continue
            images.append('<figure><img loading="lazy" src="' + esc(c["local_image"]) + '" alt="' + esc(c.get("title")) +
                          '"><figcaption><strong>' + esc(c.get("title")) + '</strong><br>' + esc(c.get("artist")) +
                          '<br><a href="' + esc(c.get("source_url")) + '">Source</a> · <a href="' + esc(c.get("license_url")) +
                          '">' + esc(c.get("license")) + '</a><br>' + esc(c.get("modification")) + '</figcaption></figure>')
        cards.append('<section><h2>' + esc(row["query"]) + '</h2><small>' + esc(row["id"]) +
                     ' · ' + esc(row["status"]) + '</small><div class="images">' +
                     ("".join(images) or "<p>No staged image. See the report for holds/errors.</p>") + '</div></section>')
    (output / "gallery.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Commune artwork review — not approved</title><style>body{margin:2rem;background:#201429;color:#f4edf7;font:15px system-ui}'
        'h1,h2{font-family:Georgia,serif}h2{font-size:19px}a{color:#eac180}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px}'
        'section{border:1px solid #65536e;border-radius:10px;padding:14px}.images{display:flex;gap:8px}figure{margin:12px 0;flex:1;min-width:0}'
        'img{width:100%;height:190px;object-fit:contain;background:#160e1d}figcaption{font-size:11px;overflow-wrap:anywhere}</style>'
        '<h1>Saints & Feasts artwork review</h1><p>Source claims screened; identity, exact rights and visual approval still required. Not a production release.</p><p>' +
        esc(json.dumps(summary)) + '</p><main>' + "".join(cards) + '</main></html>', encoding="utf-8")
    return summary

def self_test():
    obj = {"title": "Example", "isPublicDomain": True, "primaryImage": "https://images.metmuseum.org/example.jpg"}
    assert met_candidate(obj, "Example")["rights_screen"] == "source_claim_cc0"
    assert met_candidate(obj, "Other")["rights_screen"] == "hold"
    assert met_candidate(dict(obj, isPublicDomain=False))["rights_screen"] == "hold"
    info = {"url": "https://upload.wikimedia.org/example.jpg", "descriptionurl": "https://commons.wikimedia.org/wiki/File:Example.jpg",
            "mime": "image/jpeg", "extmetadata": {k: {"value": v} for k, v in {
                "Artist": "Example artist", "ImageDescription": "Example subject",
                "LicenseShortName": "CC0", "LicenseUrl": CC0}.items()}}
    page = {"title": "File:Example.jpg", "imageinfo": [info]}
    assert commons_candidate(page)["rights_screen"] == "source_claim_cc0"
    info["extmetadata"]["Restrictions"] = {"value": "noncommercial"}
    assert commons_candidate(page)["rights_screen"] == "hold"
    del info["extmetadata"]["Restrictions"]
    info["extmetadata"]["LicenseShortName"] = {"value": "CC BY-SA 4.0"}
    info["extmetadata"]["LicenseUrl"] = {"value": "https://creativecommons.org/licenses/by-sa/4.0/"}
    info["extmetadata"]["ImageDescription"] = {"value": "modern statue"}
    assert commons_candidate(page)["rights_screen"] == "hold"
    print("Six rights-screening checks passed")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artwork-review")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    self_test()
    if args.self_test:
        return
    inventory = json.loads((BASE / "inventory.json").read_text(encoding="utf-8"))
    rows = inventory["rows"]
    assert len(rows) == len({r["id"] for r in rows}) == 264
    output = Path(args.output)
    directory = output / "images"
    directory.mkdir(parents=True, exist_ok=True)
    completed = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        for row in executor.map(lambda item: process(item, directory), rows):
            completed.append(row)
            print(f'{len(completed)}/264 {row["id"]}: {row["status"]}', flush=True)
            if len(completed) % 20 == 0:
                write_report(output, completed)
    summary = write_report(output, completed)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()

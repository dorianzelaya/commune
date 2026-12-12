#!/usr/bin/env python3
"""Hash-bound artwork clearance and targeted candidate review. No publication."""
import base64
import hashlib
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageOps
from acquire import commons_candidate, mwquery, request, stage, norm

ROOT = Path(__file__).resolve().parents[2]
PLAN = json.loads((ROOT / "tools/saints-artwork/clearance-plan.json").read_text(encoding="utf-8"))
ORIGINAL, REFINED, OUTPUT = map(Path, sys.argv[1:4])
OUTPUT.mkdir(parents=True, exist_ok=True)
CONTACT = OUTPUT / "contact"
CONTACT.mkdir(exist_ok=True)
DISCOVERY = OUTPUT / "discovery-images"
DISCOVERY.mkdir(exist_ok=True)

def checked_bytes(row):
    root = ORIGINAL if row["artifact"] == "original" else REFINED
    raw = (root / row["artifact_path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("artifact hash mismatch: " + row["id"])
    return raw

def install_cleared():
    for row in PLAN["cleared"]:
        assert row["research_status"] == "cleared" and row["provider"] == "met"
        assert row["license"] == "CC0 1.0" and not row["production_approved"]
        raw = checked_bytes(row)
        asset = ROOT / row["asset_path"]
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.write_bytes(raw)
    manifest = {
        "purpose": "rights and subject clearance for artwork assets; no production approval",
        "source_report_commit": PLAN["source_report_commit"],
        "cleared": PLAN["cleared"],
        "shared_artwork": PLAN["reuse"],
        "held_museum": PLAN["held_museum"],
        "production_approved": False,
    }
    path = ROOT / "docs/saints-artwork-research/cleared-assets.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def ascii_label(text):
    return text.encode("ascii", "replace").decode("ascii")

def wrap(text, limit):
    out, line = [], ""
    for word in ascii_label(text).split():
        if len(line + " " + word) > limit and line:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    out.append(line)
    return out

def sheets():
    rows = PLAN["visual_review"]
    for number, start in enumerate(range(0, len(rows), 12), 1):
        items = rows[start:start+12]
        sheet = Image.new("RGB", (1000, 330 * ((len(items)+3)//4)), "#f4f1e9")
        draw = ImageDraw.Draw(sheet)
        for i, row in enumerate(items):
            x, y = (i%4)*250, (i//4)*330
            with Image.open(io.BytesIO(checked_bytes(row))) as src:
                tile = ImageOps.contain(src.convert("RGB"), (232, 242))
            sheet.paste(tile, (x+(250-tile.width)//2, y+(246-tile.height)//2))
            draw.multiline_text((x+8, y+248), "\n".join(wrap(row["id"].replace("-", " "), 31)[:2]), fill="#242124", spacing=2)
            draw.multiline_text((x+8, y+279), "\n".join(wrap(row.get("artist") or "Unknown", 34)[:2]), fill="#625a52", spacing=2)
            draw.text((x+8,y+311), ascii_label(row["license"]), fill="#625a52")
        buf = io.BytesIO()
        sheet.save(buf, "JPEG", quality=70, optimize=True)
        (CONTACT / f"commons-{number:02d}.b64").write_text(base64.b64encode(buf.getvalue()).decode("ascii"))
        # Preserve the exact source, attribution, license and conversion evidence
        # beside every sheet, including the CC BY-SA photographs.
        (CONTACT / f"commons-{number:02d}.json").write_text(json.dumps(items, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")

WIKI = "https://en.wikipedia.org/w/api.php"
WD = "https://www.wikidata.org/w/api.php"
HOSTS = {"en.wikipedia.org", "www.wikidata.org"}
EXACT = {
    "most-holy-name-of-mary": "Holy Name of Mary",
    "chair-of-saint-peter": "Chair of Saint Peter",
    "dedication-peter-paul-basilicas": "Basilica of Saint Paul Outside the Walls",
    "simon-and-jude": "Simon the Zealot",
    "timothy-and-titus": "Saint Timothy",
    "basil-and-gregory-nazianzen": "Basil of Caesarea",
    "pontian-and-hippolytus": "Pope Pontian",
    "cornelius-and-cyprian": "Pope Cornelius",
    "bruno": "Bruno of Cologne",
    "norbert": "Norbert of Xanten",
    "christopher-magallanes-and-companions": "Cristóbal Magallanes Jara",
    "north-american-martyrs": "Canadian Martyrs",
    "turibius-of-mogrovejo": "Turibius of Mogrovejo",
    "padre-pio": "Padre Pio",
    "teresa-of-calcutta": "Mother Teresa",
    "louis-de-montfort": "Louis de Montfort",
    "john-xxiii": "Pope John XXIII",
    "paul-vi": "Pope Paul VI",
    "sixtus-ii-and-companions": "Pope Sixtus II",
    "denis-and-companions": "Denis of Paris",
    "john-fisher-and-thomas-more": "Thomas More",
    "cajetan-of-thiene": "Saint Cajetan",
    "john-of-kanty": "John Cantius",
    "pancras-of-rome": "Pancras of Rome",
    "andrew-dung-lac-and-companions": "Vietnamese Martyrs",
    "korean-martyrs": "Korean Martyrs",
    "charles-lwanga-and-companions": "Uganda Martyrs",
    "lawrence-ruiz-and-companions": "Lorenzo Ruiz",
    "all-souls": "All Souls' Day",
    "dedication-of-the-lateran-basilica": "Archbasilica of Saint John Lateran",
    "usa-independence-day": "Independence Day (United States)",
    "dedication-of-the-basilica-of-saint-mary-major": "Santa Maria Maggiore",
    "corpus-christi": "Feast of Corpus Christi",
    "christ-the-king-sunday": "Feast of Christ the King",
    "holy-saturday": "Holy Saturday",
    "john-vianney": "John Vianney",
    "martha-mary-lazarus": "Martha",
    "catherine-of-alexandria": "Catherine of Alexandria",
    "martin-de-porres": "Martin de Porres",
    "maximilian-kolbe": "Maximilian Kolbe",
    "anthony-zaccaria": "Anthony Mary Zaccaria",
    "mary-mother-of-the-church": "Mary, Mother of the Church",
    "agatha": "Agatha of Sicily",
    "anthony-of-padua": "Anthony of Padua",
    "bernardine-of-siena": "Bernardino of Siena",
    "therese-of-lisieux": "Thérèse of Lisieux",
    "john-neumann": "John Neumann",
    "peter-claver": "Peter Claver",
    "patrick": "Saint Patrick",
    "cyril-of-alexandria": "Cyril of Alexandria",
    "athanasius-of-alexandria": "Athanasius of Alexandria",
    "hildegard-of-bingen": "Hildegard of Bingen",
    "faustina-kowalska": "Faustina Kowalska",
    "josephine-bakhita": "Josephine Bakhita",
    "carlo-acutis": "Carlo Acutis",
}
# Exact subject article is discovery, never evidence that a particular image
# is suitable. Some group celebrations have no group portrait. An individual
# article may produce one member of the group, which remains unapproved.
def catalog(url, **params):
    return json.loads(request(url+"?"+urlencode(params), 5*1024*1024, HOSTS))

def pages_for(row):
    q = row["query"]
    bare = re.sub(r"^(Saints?|Blessed)\s+", "", q, flags=re.I)
    titles = list(dict.fromkeys([EXACT.get(row["id"], q), q, bare, q.title(), bare.title()]))
    result = catalog(WIKI, action="query", format="json", formatversion=2,
        redirects=1, prop="pageprops|pageimages", piprop="name", pilicense="free",
        titles="|".join(titles))
    return [p for p in result.get("query",{}).get("pages",[]) if not p.get("missing") and not p.get("pageprops",{}).get("disambiguation")]

def discovery(row):
    files, errors, evidence, seen = [], [], [], set()
    try:
        pages = pages_for(row)
        for page in pages[:3]:
            props = page.get("pageprops", {})
            qid = props.get("wikibase_item")
            found = [page.get("pageimage")]
            if qid and re.fullmatch(r"Q\d+",qid):
                try:
                    entity = catalog(WD, action="wbgetentities", format="json", ids=qid, props="claims|labels|descriptions", languages="en")
                    claims = entity.get("entities", {}).get(qid,{}).get("claims",{}).get("P18",[])
                    found = [c.get("mainsnak",{}).get("datavalue",{}).get("value") for c in claims[:3]] + found
                except Exception as exc:
                    errors.append(str(exc)[:240])
            for title in found:
                if not isinstance(title,str) or title in seen:
                    continue
                seen.add(title)
                try:
                    for filepage in mwquery(titles="File:"+title, redirects=1):
                        c = commons_candidate(filepage)
                        c["discovery_subject"]={"article":page.get("title"),"wikidata":qid}
                        c["approval"]="not_approved"
                        c["production_approved"]=False
                        # Do not relax the rights gate for unfamiliar claims.
                        # Capture metadata even when the image is held.
                        if len(files)<3 and c.get("rights_screen")!="hold":
                            stage(c,DISCOVERY,row["id"],len(files)+1)
                            if c.get("local_image"):
                                c["local_image"]=c["local_image"].replace("images/","discovery-images/",1)
                        files.append(c)
                except Exception as exc:
                    errors.append(str(exc)[:240])
            evidence.append({"article":page.get("title"),"wikidata":qid})
    except Exception as exc:
        errors.append(str(exc)[:240])
    return {"id":row["id"],"query":row["query"],"subjects":evidence,"candidates":files,
            "errors":errors,"production_approved":False}

def main():
    assert len(PLAN["cleared"]) == 66
    assert len(PLAN["visual_review"]) == 77
    assert len(PLAN["remaining_discovery"]) == 115
    assert len(PLAN["reuse"]) == 6
    install_cleared()
    sheets()
    summary={"research_cleared":66,"shared_easter_coverage":6,
             "cleared_profile_coverage":72,"visual_review_prepared":77,
             "remaining_targeted_discovery":115,"production_approved":0,
             "assets_committed":False}
    (OUTPUT/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    results=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(discovery,PLAN["remaining_discovery"]):
            results.append(row)
            print(f'{len(results)}/115 {row["id"]}: {len(row["candidates"])} catalog files',flush=True)
    summary.update(discovery_processed=len(results),
                   discovery_with_staged_images=sum(any(c.get("local_image") for c in r["candidates"]) for r in results),
                   discovery_with_source_records=sum(bool(r["candidates"]) for r in results),
                   discovery_errors=sum(bool(r["errors"]) for r in results))
    (OUTPUT/"discovery.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (OUTPUT/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    print(summary)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Install reviewed hash-bound files on the isolated branch; prepare remaining evidence."""
import base64
import hashlib
import io
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from acquire import commons_candidate, mwquery, stage

ROOT=Path(__file__).resolve().parents[2]
PLAN=json.loads((ROOT/"tools/saints-artwork/commons-clearance-plan.json").read_text())
original,refined,clearance,out=map(Path,sys.argv[1:5])
roots={"original":original,"refined":refined,"clearance":clearance,"exact":out}
contact=out/"contact"
contact.mkdir(parents=True,exist_ok=True)
exact_dir=out/"exact-images"
exact_dir.mkdir(exist_ok=True)
manifest_path=ROOT/"docs/saints-artwork-research/cleared-assets.json"
manifest=json.loads(manifest_path.read_text())

def checked(row):
    raw=(roots[row["artifact"]]/row["artifact_path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row["sha256"], row["id"]
    with Image.open(io.BytesIO(raw)) as img:
        img.verify()
    return raw

def install():
    assert len(manifest["cleared"])==PLAN["prior_cleared_count"]
    ids={r["id"] for r in manifest["cleared"]}
    for row in PLAN["new_cleared"]:
        assert row["id"] not in ids and row["research_status"]=="cleared"
        assert not row["production_approved"]
        assert row["license_url"] and row["source_url"] and row["artist"]
        (ROOT/row["asset_path"]).write_bytes(checked(row))
        manifest["cleared"].append(row)
        ids.add(row["id"])
    for row in manifest["cleared"]:
        assert hashlib.sha256((ROOT/row["asset_path"]).read_bytes()).hexdigest()==row["sha256"]
    manifest["held_commons"]=PLAN["held_commons"]
    manifest["commons_review_commit"]=PLAN["source_report_commit"]
    manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    credits=[{"asset":r["url"],"title":r["title"],"creator":r["artist"],"credit":r.get("credit"),
              "source_url":r["source_url"],"license":r["license"],"license_url":r["license_url"],
              "modification":r["modification"],"sha256":r["sha256"]} for r in manifest["cleared"]]
    (ROOT/"frontend/public/saints-artwork/credits.json").write_text(json.dumps(credits,indent=2,ensure_ascii=False)+"\n")

def sheets(rows,prefix):
    for number,start in enumerate(range(0,len(rows),12),1):
        group=rows[start:start+12]
        sheet=Image.new("RGB",(1000,330*((len(group)+3)//4)),"#f4f1e9")
        draw=ImageDraw.Draw(sheet)
        for i,row in enumerate(group):
            x,y=i%4*250,i//4*330
            with Image.open(io.BytesIO(checked(row))) as img:
                tile=ImageOps.contain(img.convert("RGB"),(232,240))
            sheet.paste(tile,(x+(250-tile.width)//2,y+(244-tile.height)//2))
            for line_no,key in enumerate(("id","artist","license")):
                value=str(row.get(key) or "").encode("ascii","replace").decode("ascii")
                draw.text((x+8,y+248+23*line_no),value[:35],fill="#242124")
        buf=io.BytesIO()
        sheet.save(buf,"JPEG",quality=70,optimize=True)
        (contact/f"{prefix}-{number:02d}.b64").write_text(base64.b64encode(buf.getvalue()).decode())
        (contact/f"{prefix}-{number:02d}.json").write_text(json.dumps(group,indent=2,ensure_ascii=False)+"\n")

def followup():
    reviewed,candidates=[],[]
    for i,row in enumerate(PLAN["exact_sources"],1):
        result=dict(row)
        try:
            pages=mwquery(titles="File:"+row["file"],redirects=1)
            assert len(pages)==1
            c=commons_candidate(pages[0])
            result["catalog"]=c
            assert c["title"]==row["file"], "exact file title mismatch"
            if row["rights"]=="hold":
                result["status"]="held"
            else:
                lic=c.get("license","").lower()
                url=c.get("license_url") or ""
                allowed=(row["rights"]=="pd" and (lic in ("public domain","pd","public domain mark","pdm") or "/publicdomain/mark/" in url)
                         or row["rights"]=="ccby" and ("cc by 4.0" in lic or "/licenses/by/4.0/" in url))
                if not allowed or c.get("restrictions","").lower() not in ("","none","false"):
                    result["status"]="metadata_disagreement"
                else:
                    c["rights_screen"]="exact_source_reviewed"
                    c["license_url"]="https://creativecommons.org/publicdomain/mark/1.0/" if row["rights"]=="pd" else "https://creativecommons.org/licenses/by/4.0/"
                    stage(c,exact_dir,row["id"],100+i)
                    if c.get("local_image"):
                        candidates.append({"id":row["id"],"title":c["title"],"artist":row["artist"],
                            "license":c["license"],"license_url":c["license_url"],"source_url":c["source_url"],
                            "credit":c.get("credit"),"rights_categories":c.get("categories"),"source_evidence":row["evidence"],
                            "artifact":"exact","artifact_path":c["local_image"].replace("images/","exact-images/",1),
                            "sha256":c["optimized_sha256"],"production_approved":False})
                        result["status"]="staged"
                    else:
                        result["status"]="download_failed"
        except Exception as exc:
            result.update(status="lookup_failed",error=str(exc)[:300])
        reviewed.append(result)
    (out/"exact-results.json").write_text(json.dumps(reviewed,indent=2,ensure_ascii=False)+"\n")
    return candidates

install()
sheets(PLAN["discovery_visual_review"],"discovery")
exact=followup()
sheets(exact,"exact")
summary={"research_cleared":len(manifest["cleared"]),"shared_easter_coverage":len(manifest["shared_artwork"]),
         "cleared_profile_coverage":len(manifest["cleared"])+len(manifest["shared_artwork"]),
         "new_cleared":len(PLAN["new_cleared"]),"commons_holds":len(PLAN["held_commons"]),
         "discovery_images_prepared":len(PLAN["discovery_visual_review"]),"exact_source_images_prepared":len(exact),
         "production_approved":0}
(out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(summary)

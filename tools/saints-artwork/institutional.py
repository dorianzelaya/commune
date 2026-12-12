#!/usr/bin/env python3
"""Targeted open-access museum search and exact archive sources; no production approval."""
import base64,csv,hashlib,io,json,re,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from PIL import Image,ImageDraw,ImageOps
from acquire import request,stage,met_candidate,commons_candidate,mwquery,api,MET,CC0,PD_MARK,norm,IMAGE_HOSTS

root=Path(__file__).resolve().parents[2]
plan=json.loads((root/"tools/saints-artwork/institutional-plan.json").read_text())
original=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
images=out/"images"; images.mkdir(exist_ok=True)
contact=out/"contact"; contact.mkdir(exist_ok=True)
manifest_path=root/"docs/saints-artwork-research/cleared-assets.json"
manifest=json.loads(manifest_path.read_text())
assert len(manifest["cleared"])==plan["prior_cleared_count"]
for row in plan["clear"]:
    assert row["artifact"]=="original"
    raw=(original/row["artifact_path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row["sha256"]
    assert row["id"] not in {r["id"] for r in manifest["cleared"]}
    (root/row["asset_path"]).write_bytes(raw)
    manifest["cleared"].append(row)
for row in manifest["cleared"]:
    assert hashlib.sha256((root/row["asset_path"]).read_bytes()).hexdigest()==row["sha256"]
manifest_path.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
credits=[{"asset":r["url"],"title":r["title"],"creator":r["artist"],"credit":r.get("credit"),"source_url":r["source_url"],
          "license":r["license"],"license_url":r["license_url"],"modification":r["modification"],"sha256":r["sha256"]} for r in manifest["cleared"]]
(root/"frontend/public/saints-artwork/credits.json").write_text(json.dumps(credits,indent=2,ensure_ascii=False)+"\n")
IMAGE_HOSTS.update({"www.artic.edu","openaccess-cdn.clevelandart.org"})

def get(url,**params):
    host=url.split("/")[2]
    return json.loads(request(url+"?"+urlencode(params),8*1024*1024,{host}))

def title_score(title,terms):
    t=" "+norm(title)+" "
    scores=[]
    for term in terms:
        s=norm(term)
        if len(s)<4: continue
        if " "+s+" " in t:
            scores.append(100+len(s))
    return max(scores,default=0)

# Read the whole Met open-access inventory once rather than querying thousands
# of objects by broad keyword. Catalog titles are discovery evidence only.
index={r["id"]:[] for r in plan["remaining"]}
patterns=[(r["id"],re.compile("|".join(r"(?<![a-z0-9])"+re.escape(norm(t))+r"(?![a-z0-9])" for t in r["terms"] if len(norm(t))>=4))) for r in plan["remaining"]]
csvpath=Path(sys.argv[3])
csv_error=None
try:
    with csvpath.open(encoding="utf-8-sig",newline="") as f:
        for obj in csv.DictReader(f):
            if obj.get("Is Public Domain","").lower()!="true": continue
            title=obj.get("Title","")
            t=norm(title)
            for rid,pattern in patterns:
                if pattern.search(t):
                    # Prefer direct title matches, finished paintings, and the
                    # individual oval Callot prints over multi-subject plates.
                    score=100+min(50,len(pattern.search(t).group()))
                    score+=20 if obj.get("Object Name","").lower() in ("painting","drawing","print") else 0
                    score+=8 if "callot" in obj.get("Artist Display Name","").lower() else 0
                    score-=20 if "plate " in t and " from " not in t else 0
                    index[rid].append((score,int(obj["Object ID"]),title))
    for rid in index:
        index[rid].sort(reverse=True)
except Exception as exc:
    csv_error=str(exc)[:300]

def process(row):
    rid=row["id"]; terms=row["terms"]; candidates=[]; errors=[]; seen=set()
    def add(c,force=False):
        key=c.get("source_url")
        if not key or key in seen or (not force and not title_score(c.get("title") or "",terms)): return
        seen.add(key)
        if c.get("rights_screen")!="hold":
            stage(c,images,rid,len(candidates)+1)
        candidates.append(c)
    def met(objid,expected=None):
        obj=api(MET+"/objects/"+str(objid))
        if obj.get("objectID")!=objid: return
        if expected and norm(expected) not in norm(obj.get("title","")): return
        add(met_candidate(obj),bool(expected))
    for seed in plan["exact"]:
        if seed["id"]!=rid: continue
        try:
            if seed["provider"]=="met":
                met(seed["object"],seed["title_contains"])
            else:
                pages=mwquery(titles="File:"+seed["file"],redirects=1)
                if len(pages)!=1: raise ValueError("file not uniquely resolved")
                c=commons_candidate(pages[0])
                if c["title"]!=seed["file"]: raise ValueError("exact filename mismatch")
                if c.get("license","").lower()!="public domain" or c.get("restrictions","").lower() not in ("","none","false"):
                    raise ValueError("unexpected rights metadata")
                c.update(rights_screen="exact_archive_record_reviewed",license_url=PD_MARK,artist=seed["artist"],source_evidence=seed["evidence"])
                add(c,True)
        except Exception as exc: errors.append({"source":"exact","error":str(exc)[:250]})
    try:
        shortlist=index[rid][:12]
        if not shortlist:
            objids=(api(MET+"/search",hasImages="true",q=terms[0]).get("objectIDs") or [])[:8]
            shortlist=[(0,i,"") for i in objids]
        for _,oid,_ in shortlist:
            if sum(bool(c.get("local_image")) for c in candidates)>=2: break
            try: met(oid)
            except Exception as exc: errors.append({"source":"met","error":str(exc)[:180]})
    except Exception as exc: errors.append({"source":"met","error":str(exc)[:250]})
    if sum(bool(c.get("local_image")) for c in candidates)<2:
        try:
            data=get("https://openaccess-api.clevelandart.org/api/artworks/",q=terms[0],cc0=1,has_image=1,limit=30)
            for obj in sorted(data.get("data",[]),key=lambda o:title_score(o.get("title",""),terms),reverse=True):
                if obj.get("share_license_status","").upper()!="CC0": continue
                img=(obj.get("images") or {}).get("web") or {}
                if not img.get("url"): continue
                add({"provider":"cleveland","title":obj["title"],"artist":"; ".join(c.get("description","") for c in obj.get("creators",[])) or "Unknown",
                     "source_url":obj.get("url") or "https://www.clevelandart.org/art/"+obj["accession_number"],
                     "image_url":img["url"],"credit":obj.get("creditline"),"date":obj.get("creation_date"),
                     "rights_screen":"source_claim_cc0","license":"CC0 1.0","license_url":CC0,"approval":"not_approved"})
                if sum(bool(c.get("local_image")) for c in candidates)>=2: break
        except Exception as exc: errors.append({"source":"cleveland","error":str(exc)[:250]})
    if sum(bool(c.get("local_image")) for c in candidates)<2:
        try:
            data=get("https://api.artic.edu/api/v1/artworks/search",q=terms[0],limit=30,fields="id,title,artist_display,date_display,credit_line,is_public_domain,image_id",**{"query[term][is_public_domain]":"true"})
            iiif=data.get("config",{}).get("iiif_url","https://www.artic.edu/iiif/2")
            for obj in sorted(data.get("data",[]),key=lambda o:title_score(o.get("title",""),terms),reverse=True):
                if obj.get("is_public_domain") is not True or not obj.get("image_id"): continue
                add({"provider":"artic","title":obj["title"],"artist":obj.get("artist_display") or "Unknown",
                     "source_url":"https://www.artic.edu/artworks/"+str(obj["id"]),"image_url":iiif+"/"+obj["image_id"]+"/full/843,/0/default.jpg",
                     "credit":obj.get("credit_line"),"date":obj.get("date_display"),"rights_screen":"source_claim_cc0",
                     "license":"CC0 1.0","license_url":CC0,"approval":"not_approved"})
                if sum(bool(c.get("local_image")) for c in candidates)>=2: break
        except Exception as exc: errors.append({"source":"artic","error":str(exc)[:250]})
    return {"id":rid,"terms":terms,"catalog_matches":len(index[rid]),"candidates":candidates,"errors":errors,"production_approved":False}

results=[]
with ThreadPoolExecutor(max_workers=3) as pool:
    for row in pool.map(process,plan["remaining"]):
        results.append(row)
        print(len(results),row["id"],sum(bool(c.get("local_image")) for c in row["candidates"]),flush=True)
        (out/"report.json").write_text(json.dumps(results,ensure_ascii=False,indent=2))
staged=[dict(c,id=row["id"]) for row in results for c in row["candidates"] if c.get("local_image")]
for number,start in enumerate(range(0,len(staged),12),1):
    group=staged[start:start+12]
    sheet=Image.new("RGB",(1000,330*((len(group)+3)//4)),"#f4f1e9")
    draw=ImageDraw.Draw(sheet)
    for i,row in enumerate(group):
        raw=(out/row["local_image"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row["optimized_sha256"]
        with Image.open(io.BytesIO(raw)) as src: tile=ImageOps.contain(src.convert("RGB"),(232,240))
        x,y=i%4*250,i//4*330
        sheet.paste(tile,(x+(250-tile.width)//2,y+(244-tile.height)//2))
        for j,key in enumerate(("id","title","provider")):
            draw.text((x+8,y+248+j*22),str(row.get(key,"")).encode("ascii","replace").decode()[:35],fill="#242124")
    buf=io.BytesIO();sheet.save(buf,"JPEG",quality=70,optimize=True)
    (contact/f"museum-{number:02d}.b64").write_text(base64.b64encode(buf.getvalue()).decode())
    (contact/f"museum-{number:02d}.json").write_text(json.dumps(group,ensure_ascii=False,indent=2))
summary={"cleared":len(manifest["cleared"]),"shared":len(manifest["shared_artwork"]),"coverage":len(manifest["cleared"])+len(manifest["shared_artwork"]),
         "processed":len(results),"staged_profiles":sum(any(c.get("local_image") for c in r["candidates"]) for r in results),
         "staged_images":len(staged),"catalog_csv_error":csv_error,"production_approved":0}
(out/"summary.json").write_text(json.dumps(summary,indent=2))
print(summary)

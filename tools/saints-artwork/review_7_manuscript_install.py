import base64,hashlib,io,json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageOps
from acquire import mwquery,commons_candidate,stage
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/review-7-manuscript-plan.json').read_text())
original=Path(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(exist_ok=True)
images=out/'images'; images.mkdir(exist_ok=True); contact=out/'contact'; contact.mkdir(exist_ok=True)
mp=root/'docs/saints-artwork-research/cleared-assets.json'
m=json.loads(mp.read_text())
assert len(m['cleared'])==plan['prior_cleared_count'] and m['production_approved'] is False
ids={r['id'] for r in m['cleared']}|{r['id'] for r in m['shared_artwork']}
for r in plan['new_cleared']:
    assert r['id'] not in ids and r['production_approved'] is False and r['research_status']=='cleared'
    raw=(original/r['artifact_path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r['sha256'],r['id']
    with Image.open(io.BytesIO(raw)) as im:
        assert im.format=='WEBP'
        im.verify()
    (root/r['asset_path']).write_bytes(raw)
    m['cleared'].append(r); ids.add(r['id'])
for r in m['cleared']:
    assert hashlib.sha256((root/r['asset_path']).read_bytes()).hexdigest()==r['sha256']
inventory=json.loads((root/'tools/saints-artwork/inventory.json').read_text())
remaining={r['id'] for r in plan['remaining']}
assert not remaining&ids and remaining|ids=={r['id'] for r in inventory['rows']}
m['review_7_manuscript_clearance_commit']=plan['source_report_commit']
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
cp=root/'frontend/public/saints-artwork/credits.json'
credits=json.loads(cp.read_text())
for r in plan['new_cleared']:
    credits.append({k:v for k,v in {'asset':r['url'],'title':r['title'],'creator':r['artist'],'credit':r.get('credit'),'source_url':r['source_url'],'license':r['license'],'license_url':r['license_url'],'modification':r['modification'],'sha256':r['sha256'],'caption':r['caption'],'credit_bilingual':r['credit_bilingual']}.items() if v is not None})
assert len(credits)==len(m['cleared'])
cp.write_text(json.dumps(credits,ensure_ascii=False,indent=2)+'\n')
summary={'cleared':len(m['cleared']),'shared':len(m['shared_artwork']),'coverage':len(ids),'remaining':len(remaining),'production_approved':0}
(root/'docs/saints-artwork-research/review-7-manuscript-clearance-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary,flush=True)
if '--install-only' in sys.argv: sys.exit(0)

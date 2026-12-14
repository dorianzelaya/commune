#!/usr/bin/env python3
import hashlib,io,json,sys
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/review-41-plan.json').read_text())
source=Path(sys.argv[1])
mp=root/'docs/saints-artwork-research/cleared-assets.json'
m=json.loads(mp.read_text())
assert len(m['cleared'])==245 and len(m['shared_artwork'])==7 and m['production_approved'] is False
ids={x['id'] for x in m['cleared']}|{x['id'] for x in m['shared_artwork']}
for row in plan['new_cleared']:
    assert row['id'] not in ids and row['research_status']=='cleared' and row['production_approved'] is False
    raw=(source/row['artifact_path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['sha256']
    with Image.open(io.BytesIO(raw)) as im:
        assert im.format=='WEBP';im.verify()
    dest=root/row['asset_path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    m['cleared'].append(row);ids.add(row['id'])
inv=json.loads((root/'tools/saints-artwork/inventory.json').read_text())
expected={x['id'] for x in inv['rows']}
remaining={x['id'] for x in plan['remaining']}
assert remaining.isdisjoint(ids) and remaining|ids==expected
for row in m['cleared']:
    assert hashlib.sha256((root/row['asset_path']).read_bytes()).hexdigest()==row['sha256']
m['review_41_clearance_commit']=plan['source_report_commit']
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
cp=root/'frontend/public/saints-artwork/credits.json'
credits=json.loads(cp.read_text())
for row in plan['new_cleared']:
    credits.append({k:v for k,v in {'asset':row['url'],'title':row['title'],'creator':row['artist'],'credit':row.get('credit'),'source_url':row['source_url'],'license':row['license'],'license_url':row['license_url'],'modification':row['modification'],'sha256':row['sha256'],'caption':row['caption'],'credit_bilingual':row['credit_bilingual']}.items() if v is not None})
assert len(credits)==len(m['cleared'])
cp.write_text(json.dumps(credits,ensure_ascii=False,indent=2)+'\n')
summary={'cleared':len(m['cleared']),'shared':len(m['shared_artwork']),'coverage':len(ids),'remaining':len(remaining),'production_approved':0}
(root/'docs/saints-artwork-research/review-41-clearance-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary,flush=True)

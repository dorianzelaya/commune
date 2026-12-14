#!/usr/bin/env python3
import hashlib,io,json,sys
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/final-coverage-plan.json').read_text())
source=Path(sys.argv[1])
mp=root/'docs/saints-artwork-research/cleared-assets.json'
m=json.loads(mp.read_text())
assert len(m['cleared'])==250 and len(m['shared_artwork'])==7 and m['production_approved'] is False
ids={x['id'] for x in m['cleared']}|{x['id'] for x in m['shared_artwork']}
for row in plan['new_cleared']:
    assert row['id'] not in ids and row['research_status']=='cleared' and row['production_approved'] is False
    raw=(source/row['artifact_path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['sha256']
    with Image.open(io.BytesIO(raw)) as im:
        assert im.format=='WEBP';im.verify()
    dest=root/row['asset_path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    m['cleared'].append(row);ids.add(row['id'])
for row in plan['new_shared']:
    assert row['id'] not in ids and row['production_approved'] is False
    original=next(x for x in m['cleared'] if x['id']==row['source_id'])
    assert original['sha256']==row['source_sha256']
    assert row['license']==original['license']
    assert hashlib.sha256((root/original['asset_path']).read_bytes()).hexdigest()==row['source_sha256']
    assert row['caption']['en'] and row['caption']['es']
    m['shared_artwork'].append(row);ids.add(row['id'])
inv=json.loads((root/'tools/saints-artwork/inventory.json').read_text())
expected={x['id'] for x in inv['rows']}
remaining={x['id'] for x in plan['remaining']}
assert not remaining and ids==expected and len(ids)==264
assert len(m['cleared'])==252 and len(m['shared_artwork'])==12
assert len(m['cleared'])+len(m['shared_artwork'])==len(ids)
assert all(x['production_approved'] is False for x in m['cleared'])
direct={x['id']:x for x in m['cleared']}
for row in m['shared_artwork']:
    assert row['source_id'] in direct
    assert row.get('production_approved',False) is False
    if row.get('source_sha256'):
        assert row['source_sha256']==direct[row['source_id']]['sha256']
for row in m['cleared']:
    assert hashlib.sha256((root/row['asset_path']).read_bytes()).hexdigest()==row['sha256']
m['final_coverage_clearance_commit']=plan['source_report_commit']
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
cp=root/'frontend/public/saints-artwork/credits.json'
credits=json.loads(cp.read_text())
for row in plan['new_cleared']:
    credits.append({k:v for k,v in {'asset':row['url'],'title':row['title'],'creator':row['artist'],'credit':row.get('credit'),'source_url':row['source_url'],'license':row['license'],'license_url':row['license_url'],'modification':row['modification'],'sha256':row['sha256'],'caption':row['caption'],'credit_bilingual':row['credit_bilingual']}.items() if v is not None})
assert len(credits)==len(m['cleared'])
assert len({x['asset'] for x in credits})==len(credits)
for row in m['cleared']:
    credit=next(x for x in credits if x['asset']==row['url'])
    assert credit['sha256']==row['sha256']
m['final_contextual_portrait_gaps']=plan['portrait_gaps']
mp.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
# Generate a research-only mapping for all profiles. No runtime or database changes.
mapping={}
for row in m['cleared']:
    mapping[row['id']]={'asset':row['url'],'sha256':row['sha256'],'caption':row.get('caption'),'credit_bilingual':row.get('credit_bilingual'),'source_url':row['source_url'],'license':row['license'],'license_url':row['license_url'],'production_approved':False}
for row in m['shared_artwork']:
    source=mapping[row['source_id']]
    mapping[row['id']]={**source,'shared_from':row['source_id'],'reason':row['reason'],'caption':row.get('caption',source['caption']),'credit_bilingual':row.get('credit_bilingual',source['credit_bilingual']),'contextual':row.get('contextual',False),'production_approved':False}
assert set(mapping)==expected
(root/'docs/saints-artwork-research/final-profile-map.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
cp.write_text(json.dumps(credits,ensure_ascii=False,indent=2)+'\n')
summary={'cleared':len(m['cleared']),'shared':len(m['shared_artwork']),'coverage':len(ids),'remaining':len(remaining),'production_approved':0}
(root/'docs/saints-artwork-research/final-coverage-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary,flush=True)

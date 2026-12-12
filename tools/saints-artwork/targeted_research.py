import base64,hashlib,io,json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageOps
from acquire import mwquery,commons_candidate,stage
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/institutional-clearance-plan.json').read_text())
out=Path(sys.argv[1]); out.mkdir(exist_ok=True)
images=out/'images'; images.mkdir(exist_ok=True); contact=out/'contact'; contact.mkdir(exist_ok=True)
def process(r):
    candidates=[]; errors=[]; seen=set()
    def add(p,evidence=None):
        c=commons_candidate(p)
        if not c.get('source_url') or c['source_url'] in seen: return
        seen.add(c['source_url'])
        if evidence: c['source_evidence']=evidence
        candidates.append(c)
        if c.get('rights_screen')!='hold' and sum(bool(x.get('local_image')) for x in candidates)<2:
            stage(c,images,r['id'],len(candidates))
    for e in plan['exact']:
        if e['id']==r['id']:
            try:
                for p in mwquery(titles='File:'+e['file'],redirects=1): add(p,e['evidence'])
            except Exception as exc: errors.append(str(exc)[:250])
    try:
        for p in mwquery(generator='search',gsrnamespace=6,gsrsearch=r['query']+' portrait painting engraving',gsrlimit=12):
            if sum(bool(x.get('local_image')) for x in candidates)>=2: break
            add(p)
    except Exception as exc: errors.append(str(exc)[:250])
    return {'id':r['id'],'candidates':candidates,'errors':errors,'production_approved':False}
results=[]
with ThreadPoolExecutor(max_workers=3) as pool:
    for r in pool.map(process,plan['remaining']):
        results.append(r)
        (out/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
        print(r['id'],sum(bool(c.get('local_image')) for c in r['candidates']),flush=True)
staged=[dict(c,id=r['id']) for r in results for c in r['candidates'] if c.get('local_image')]
for n,start in enumerate(range(0,len(staged),12),1):
    group=staged[start:start+12]; sheet=Image.new('RGB',(1000,330*((len(group)+3)//4)),'#f4f1e9'); draw=ImageDraw.Draw(sheet)
    for i,r in enumerate(group):
        raw=(out/r['local_image']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r['optimized_sha256']
        with Image.open(io.BytesIO(raw)) as src: tile=ImageOps.contain(src.convert('RGB'),(232,240))
        x,y=i%4*250,i//4*330
        sheet.paste(tile,(x+(250-tile.width)//2,y+(244-tile.height)//2))
        for j,key in enumerate(('id','title','provider')):
            draw.text((x+8,y+248+j*22),str(r.get(key,'')).encode('ascii','replace').decode()[:35],fill='#242124')
    buf=io.BytesIO();sheet.save(buf,'JPEG',quality=70,optimize=True)
    (contact/f'source-{n:02d}.b64').write_text(base64.b64encode(buf.getvalue()).decode())
    (contact/f'source-{n:02d}.json').write_text(json.dumps(group,ensure_ascii=False,indent=2))
(out/'summary.json').write_text(json.dumps({'processed':len(results),'staged_images':len(staged),'production_approved':0},indent=2))

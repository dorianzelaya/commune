import base64,hashlib,io,json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageOps
from acquire import mwquery,commons_candidate,stage,met_candidate,api,MET,norm,request,IMAGE_HOSTS
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/review-31-plan.json').read_text())
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
images=out/'images';images.mkdir(exist_ok=True);contact=out/'contact';contact.mkdir(exist_ok=True)
def process(r):
    candidates=[];errors=[];seen=set()
    rejected={x['source_url'] for x in plan['decisions'] if x['id']==r['id'] and x['decision']=='not_selected'}
    for prior in ('institutional-followup-report.json','archive-report.json','category-report.json','exact-report.json','targeted-report.json'):
        p=root/'docs/saints-artwork-research'/prior
        if p.exists():
            for old in json.loads(p.read_text()):
                if old['id']==r['id']:
                    rejected.update(c['source_url'] for c in old['candidates'] if c.get('local_image') and c.get('source_url'))
    def add(c,evidence=None,exact=False):
        if not exact and c.get('source_url') in rejected:return
        if not c.get('source_url') or c['source_url'] in seen:return
        seen.add(c['source_url'])
        if evidence:c['source_evidence']=evidence
        candidates.append(c)
        if c.get('rights_screen')!='hold' and sum(bool(x.get('local_image')) for x in candidates)<3:stage(c,images,r['id'],len(candidates))
    for e in plan['exact']:
        if e['id']!=r['id']:continue
        try:
            if e['provider']=='met':
                obj=api(MET+'/objects/'+str(e['object']))
                assert obj.get('objectID')==e['object']
                add(met_candidate(obj),e['evidence'],True)
            elif e['provider']=='loc':
                # Specific verified catalog record; no generic rights inference.
                assert e['object']=='2017648511' and e['digital_id']=='cph.3a35595'
                url='https://cdn.loc.gov/service/pnp/cph/3a30000/3a35000/3a35500/3a35595v.jpg'
                IMAGE_HOSTS.add('cdn.loc.gov')
                add({'provider':'loc','object_id':e['object'],'title':e['title'],'artist':'Unknown photographer; copyright by Columbus Hospital, NY','date':'1939-09-25','credit':'Library of Congress, Prints and Photographs Division, LC-USZ62-35110','source_url':'https://www.loc.gov/pictures/item/'+e['object']+'/','original_url':url,'image_url':url,'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
            else:
                pages=mwquery(titles='File:'+e['file'],redirects=1)
                if len(pages)!=1:raise ValueError('exact file unresolved')
                c=commons_candidate(pages[0])
                # Exception limited to a known exact historical file, not a general bypass.
                if e.get('expected_sha1'):
                    assert c['source_sha1']==e['expected_sha1']
                    assert c['title']==e['file'] and c['license']=='Public domain'
                    assert not c.get('restrictions') and c.get('copyrighted')=='False'
                    assert c.get('hold_reason')=='incomplete creator/subject metadata'
                    assert 'Category:PD-Art (PD-old-100-expired)' in c['categories']
                    c['description']=e['verified_description']
                    c['rights_screen']='source_claim_public_domain'
                    c['license_url']='https://creativecommons.org/publicdomain/mark/1.0/'
                    c.pop('hold_reason',None)
                add(c,e['evidence'],True)
        except Exception as exc:errors.append(str(exc)[:300])
    # Search subject-specific Commons categories, including art and portrait subcategories.
    q=r['query'].removeprefix('Saints ').removeprefix('Saint ').removeprefix('Blessed ')
    for category in ('Paintings of Saint '+q, 'Saint '+q+' in art', 'Portraits of Saint '+q, 'Saint '+q, 'Paintings of '+q, q+' in art', 'Portraits of '+q, 'Photographs of '+q, q):
        if sum(bool(x.get('local_image')) for x in candidates)>=3:break
        try:
            for p in mwquery(generator='categorymembers',gcmtitle='Category:'+category,gcmtype='file',gcmlimit=20):
                title=p.get('title','').removeprefix('File:')
                if not title.lower().endswith(('.jpg','.jpeg','.png','.webp','.tif','.tiff')):continue
                if any(s in norm(title) for s in ('church entrance','parish church','schedule board','graveyard','baseball','reliquary','stained glass','statue','monument')):continue
                add(commons_candidate(p),'Subject-specific Commons category; not proof of identity or rights.')
                if sum(bool(x.get('local_image')) for x in candidates)>=3:break
        except Exception as exc:errors.append(str(exc)[:200])
    # Only title-constrained bitmap discovery; never stage book covers or tangential full-text matches.
    try:
        q=r['query'].removeprefix('Saints ').removeprefix('Saint ').removeprefix('Blessed ')
        for p in mwquery(generator='search',gsrnamespace=6,gsrsearch='intitle:"'+q.replace('"','')+'" filetype:bitmap',gsrlimit=12):
            if sum(bool(x.get('local_image')) for x in candidates)>=3:break
            title=p.get('title','').removeprefix('File:')
            if not title.lower().endswith(('.jpg','.jpeg','.png','.webp','.tif','.tiff')):continue
            if norm(q) not in norm(title):continue
            add(commons_candidate(p))
    except Exception as exc:errors.append(str(exc)[:300])
    return {'id':r['id'],'candidates':candidates,'errors':errors,'production_approved':False}
results=[]
with ThreadPoolExecutor(max_workers=3) as pool:
    for r in pool.map(process,plan['remaining']):
        results.append(r);(out/'report.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
        print(r['id'],sum(bool(c.get('local_image')) for c in r['candidates']),flush=True)
staged=[dict(c,id=r['id']) for r in results for c in r['candidates'] if c.get('local_image')]
for n,start in enumerate(range(0,len(staged),12),1):
    group=staged[start:start+12];sheet=Image.new('RGB',(1000,330*((len(group)+3)//4)),'#f4f1e9');draw=ImageDraw.Draw(sheet)
    for i,r in enumerate(group):
        raw=(out/r['local_image']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['optimized_sha256']
        with Image.open(io.BytesIO(raw)) as src:tile=ImageOps.contain(src.convert('RGB'),(232,240))
        x,y=i%4*250,i//4*330;sheet.paste(tile,(x+(250-tile.width)//2,y+(244-tile.height)//2))
        for j,key in enumerate(('id','title','provider')):draw.text((x+8,y+248+j*22),str(r.get(key,'')).encode('ascii','replace').decode()[:35],fill='#242124')
    buf=io.BytesIO();sheet.save(buf,'JPEG',quality=70,optimize=True)
    (contact/f'source-{n:02d}.b64').write_text(base64.b64encode(buf.getvalue()).decode())
    (contact/f'source-{n:02d}.json').write_text(json.dumps(group,ensure_ascii=False,indent=2))
(out/'summary.json').write_text(json.dumps({'processed':len(results),'staged_images':len(staged),'production_approved':0},indent=2))

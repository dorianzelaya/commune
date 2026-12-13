import base64,hashlib,io,json,sys
from pathlib import Path
from urllib.parse import urlencode
import re, copy
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageOps
from acquire import mwquery,commons_candidate,stage,met_candidate,api,MET,norm,request,IMAGE_HOSTS,CC0
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/review-274-plan.json').read_text())
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
images=out/'images';images.mkdir(exist_ok=True);contact=out/'contact';contact.mkdir(exist_ok=True)
IMAGE_HOSTS.update({'www.artic.edu','openaccess-cdn.clevelandart.org','cdn.loc.gov','www.loc.gov','tile.loc.gov'})
def catalog(url,**params):
    return json.loads(request(url+'?'+urlencode(params),8*1024*1024,{url.split('/')[2]}))
def screened_commons(p):
    # Commons sometimes supplies a canonical CC URL without a final slash.
    # Normalize only this known syntax; retain all underlying-work holds.
    p=copy.deepcopy(p)
    meta=(p.get('imageinfo') or [{}])[0].get('extmetadata',{})
    u=meta.get('LicenseUrl',{}).get('value','')
    if re.fullmatch(r'https?://creativecommons.org/licenses/by(?:-sa)?/(?:2\.0|2\.5|3\.0|4\.0)',u):
        meta['LicenseUrl']['value']=u+'/'
    return commons_candidate(p)
def process(r):
    candidates=[];errors=[];seen=set()
    rejected={x['source_url'] for x in plan['decisions'] if x['id']==r['id'] and x['decision']=='not_selected'}
    for prior in ('broad-report.json','precise-report.json','institutional-followup-report.json','archive-report.json','category-report.json','exact-report.json','targeted-report.json'):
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
        if c.get('rights_screen')!='hold' and sum(bool(x.get('local_image')) for x in candidates)<6:stage(c,images,r['id'],len(candidates))
    for e in plan['exact']:
        if e['id']!=r['id']:continue
        try:
            if e['provider']=='met':
                obj=api(MET+'/objects/'+str(e['object']))
                assert obj.get('objectID')==e['object']
                add(met_candidate(obj),e['evidence'],True)
            elif e['provider'] in ('heidelberg','nga'):
                # Preserve exact institutional targets until the corresponding direct image endpoint is verified.
                candidates.append(dict(e,rights_screen='hold',approval='not_approved',hold_reason='Direct institutional image endpoint needs verification'))
            elif e['provider']=='loc':
                # Specific verified catalog record; no generic rights inference.
                assert e['object']=='2017648511' and e['digital_id']=='cph.3a35595'
                url='https://cdn.loc.gov/service/pnp/cph/3a30000/3a35000/3a35500/3a35595v.jpg'
                IMAGE_HOSTS.add('cdn.loc.gov')
                add({'provider':'loc','object_id':e['object'],'title':e['title'],'artist':'Unknown photographer; copyright by Columbus Hospital, NY','date':'1939-09-25','credit':'Library of Congress, Prints and Photographs Division, LC-USZ62-35110','source_url':'https://www.loc.gov/pictures/item/'+e['object']+'/','original_url':url,'image_url':url,'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
            else:
                pages=mwquery(titles='File:'+e['file'],redirects=1)
                if len(pages)!=1:raise ValueError('exact file unresolved')
                c=screened_commons(pages[0])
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
    # Search a broader set of institutional catalogs before Commons.
    terms=r['terms']
    def relevant(title):
        t=' '+norm(title or '')+' '
        return any(len(norm(q))>=5 and ' '+norm(q)+' ' in t for q in terms)
    def count():return sum(bool(x.get('local_image')) for x in candidates)
    def museum_add(c):
        if relevant(c.get('title')):add(c)
    for q in terms:
        if count()>=6:break
        try:
            data=api(MET+'/search',hasImages='true',title='true',q=q)
            for oid in (data.get('objectIDs') or [])[:5]:
                if count()>=6:break
                obj=api(MET+'/objects/'+str(oid))
                if obj.get('objectID')==oid:museum_add(met_candidate(obj))
        except Exception as exc:errors.append('Met: '+str(exc)[:150])
        try:
            data=catalog('https://openaccess-api.clevelandart.org/api/artworks/',q=q,cc0=1,has_image=1,limit=20)
            for obj in data.get('data',[]):
                if count()>=6:break
                img=(obj.get('images') or {}).get('web') or {}
                if obj.get('share_license_status','').upper()!='CC0' or not img.get('url'):continue
                museum_add({'provider':'cleveland','title':obj['title'],'artist':'; '.join(c.get('description','') for c in obj.get('creators',[])) or 'Unknown','source_url':obj.get('url') or 'https://www.clevelandart.org/art/'+obj['accession_number'],'image_url':img['url'],'credit':obj.get('creditline'),'date':obj.get('creation_date'),'rights_screen':'source_claim_cc0','license':'CC0 1.0','license_url':CC0,'approval':'not_approved'})
        except Exception as exc:errors.append('Cleveland: '+str(exc)[:150])
        try:
            data=catalog('https://api.artic.edu/api/v1/artworks/search',q=q,limit=20,fields='id,title,artist_display,date_display,credit_line,is_public_domain,image_id',**{'query[term][is_public_domain]':'true'})
            iiif=data.get('config',{}).get('iiif_url','https://www.artic.edu/iiif/2')
            for obj in data.get('data',[]):
                if count()>=6:break
                if obj.get('is_public_domain') is not True or not obj.get('image_id'):continue
                museum_add({'provider':'artic','title':obj['title'],'artist':obj.get('artist_display') or 'Unknown','source_url':'https://www.artic.edu/artworks/'+str(obj['id']),'image_url':iiif+'/'+obj['image_id']+'/full/843,/0/default.jpg','credit':obj.get('credit_line'),'date':obj.get('date_display'),'rights_screen':'source_claim_cc0','license':'CC0 1.0','license_url':CC0,'approval':'not_approved'})
        except Exception as exc:errors.append('Chicago: '+str(exc)[:150])
    # Multilingual targeted searches for historic art, printed portraits, manuscripts, or documented sites.
    for q in terms:
        if count()>=6:break
        try:
            for p in mwquery(generator='search',gsrnamespace=6,gsrsearch='intitle:"'+q.replace('"','')+'" (portrait OR engraving OR manuscript OR painting OR photograph OR print) filetype:bitmap',gsrlimit=20):
                if count()>=6:break
                t=p.get('title','').removeprefix('File:')
                if not t.lower().endswith(('.jpg','.jpeg','.png','.webp','.tif','.tiff')):continue
                if re.search(r'\b(church|parish|school|college|hospital|street|road|logo|flag|plaque|monument|statue|stained glass|graveyard|chapel|facade|cemetery|baseball|football|soccer|tomb|reliquary)\b',norm(t)):continue
                if re.match(r'^\d{3,}',t):continue
                c=screened_commons(p)
                add(c,'Alternate-name title search; subject and rights require review.')
        except Exception as exc:errors.append('Commons: '+str(exc)[:150])
    return {'id':r['id'],'candidates':candidates,'errors':errors,'production_approved':False}
results=[]
with ThreadPoolExecutor(max_workers=4) as pool:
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

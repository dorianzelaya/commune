import base64,hashlib,io,json,sys
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse
from html.parser import HTMLParser
import re, copy
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw,ImageOps
from acquire import mwquery,commons_candidate,stage,met_candidate,api,MET,norm,request,IMAGE_HOSTS,CC0
root=Path(__file__).resolve().parents[2]
plan=json.loads((root/'tools/saints-artwork/review-7-manuscript-plan.json').read_text())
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
    for prior in ('manuscript-report.json','followup-report.json','remaining-report.json','held-source-report.json','final-target-report.json','context-report.json','publication-report.json','museum-report.json','historical-report.json','catalog-report.json','archival-report.json','broad-report.json','precise-report.json','institutional-followup-report.json','archive-report.json','category-report.json','exact-report.json','targeted-report.json'):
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
        if c.get('rights_screen')!='hold' and sum(bool(x.get('local_image')) for x in candidates)<12:stage(c,images,r['id'],len(candidates))
    for e in plan['exact']:
        if e['id']!=r['id']:continue
        try:
            if e['provider']=='met':
                obj=api(MET+'/objects/'+str(e['object']))
                assert obj.get('objectID')==e['object']
                add(met_candidate(obj),e['evidence'],True)
            elif e['provider']=='claret-archive':
                # Reference-only thumbnails from the exact archive page for publication comparison.
                host='www.cescvic.org'
                assert e['source_url']=='https://www.cescvic.org/secciones/sant-antoni-m-claret/vida-del-p-claret/'
                class Pics(HTMLParser):
                    def __init__(self):
                        super().__init__();self.urls=[]
                    def handle_starttag(self,tag,attrs):
                        a=dict(attrs)
                        if tag=='img':
                            for k in ('data-orig-src','data-src','src'):
                                if a.get(k):self.urls.append(a[k])
                        elif tag=='a' and a.get('href'):
                            self.urls.append(a['href'])
                parser=Pics();parser.feed(request(e['source_url'],5*1024*1024,{host}).decode('utf-8','replace'))
                urls=[]
                for raw in parser.urls:
                    u=urljoin(e['source_url'],raw);p=urlparse(u)
                    if p.scheme!='https' or p.hostname!=host or '/wp-content/uploads/' not in p.path:continue
                    if not re.search(r'\.(jpg|jpeg|png|webp)
                # Exact frontispiece linked in the 1914 US book; stage only.
                assert r['id']=='rose-philippine-duchesne'
                assert e['url']=='https://www.gutenberg.org/files/32165/32165-h/images/saint_duchesne.jpg'
                IMAGE_HOSTS.add('www.gutenberg.org')
                add({'provider':'gutenberg','title':'Mother Philippine Duchesne','artist':'Unknown portrait artist','credit':'G. E. M., Venerable Philippine Duchesne, New York: The America Press, 1914, frontispiece; Project Gutenberg 32165','date':'1914 publication','source_url':e['source_url'],'original_url':e['url'],'image_url':e['url'],'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
            elif e['provider']=='brugge':
                # Use only the exact manifest published by the museum, with a narrowly allowed host.
                assert e['manifest']=='https://dam.museabrugge.be/iiif/3/2607/manifest.json'
                host='dam.museabrugge.be'
                data=json.loads(request(e['manifest'],5*1024*1024,{host}))
                assert data.get('id')==e['manifest'] or data.get('@id')==e['manifest']
                canvases=data.get('items') or []
                assert len(canvases)==1,'unexpected canvas count; manual review required'
                body=canvases[0]['items'][0]['items'][0]['body']
                if isinstance(body,list):
                    assert len(body)==1
                    body=body[0]
                services=body.get('service') or []
                if services:
                    svc=services[0].get('id') or services[0].get('@id')
                    assert svc.startswith('https://'+host+'/')
                    url=svc.rstrip('/')+'/full/1200,/0/default.jpg'
                else:
                    url=body.get('id') or body.get('@id')
                    assert url.startswith('https://'+host+'/')
                IMAGE_HOSTS.add(host)
                add({'provider':'brugge','title':'Louis-Marie Grignon de Montfort','artist':'Van de Vyvere-Petyt lithographic workshop (catalog: Jacques Petyt)','date':'1890','credit':'Musea Brugge, 0020.GRO0336.III','source_url':e['source_url'],'original_url':url,'image_url':url,'manifest_url':e['manifest'],'manifest_rights':data.get('rights'),'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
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
                # Exact source hash and hold reason reviewed; stage for visual inspection ONLY.
                if e.get('stage_sha1'):
                    assert c['source_sha1']==e['stage_sha1'] and c['title']==e['file']
                    assert c.get('hold_reason')==e['stage_hold'] and c['license']==e['stage_license']
                    assert not c.get('restrictions')
                    assert not any(x in ' '.join(c.get('categories',[])).lower() for x in ('deletion requests','missing license','no permission','copyright violations','no source','missing permission'))
                    c['original_hold_reason']=c.pop('hold_reason')
                    c['rights_screen']='manual_review_pending_exact_evidence'
                    if e.get('stage_description'):c['description']=e['stage_description']
                # Narrow staging exception for the known 1904 US book scan only. This is not clearance.
                if e.get('verified_publication_sha1'):
                    assert r['id']=='katharine-drexel' and c['source_sha1']==e['verified_publication_sha1']
                    assert c['title']==e['file'] and c['license']=='No restrictions'
                    assert not c.get('restrictions') and c.get('hold_reason')=='unsupported or uncertain license'
                    assert 'landofsunshineha02newm' in c['description'] and '1904' in c['description']
                    c['rights_screen']='source_claim_public_domain_pending_publication_check'
                    c['source_license_original']=c['license']
                    c.pop('hold_reason',None)
                # Resolve one blank creator field against the authoritative catalog and exact source hash.
                if e.get('verified_creator_sha1'):
                    assert c['source_sha1']==e['verified_creator_sha1'] and c['title']==e['file']
                    assert c.get('hold_reason')=='incomplete creator/subject metadata' and not c.get('artist')
                    assert c.get('description') and not c.get('restrictions')
                    assert c['license']=='CC BY 4.0' and 'Category:CC-BY-4.0' in c['categories']
                    assert not any(x in ' '.join(c['categories']).lower() for x in ('deletion requests','missing license','no permission','copyright violations','no source','missing permission'))
                    c['artist']=e['verified_creator']
                    c['rights_screen']='source_claim_cc_attribution'
                    c.pop('hold_reason',None)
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
,p.path,re.I):continue
                    if re.search(r'logo|banner|icon|avatar|footer|header|social',p.path,re.I):continue
                    if u not in urls:urls.append(u)
                IMAGE_HOSTS.add(host)
                for u in urls[:30]:
                    # Separate reference evidence from approved assets. No source license is asserted.
                    candidate={'provider':'claret-archive','title':u.rsplit('/',1)[-1],'artist':'Unverified; archive reference only','source_url':e['source_url']+'#'+u.rsplit('/',1)[-1],'original_url':u,'image_url':u,'license':'Unverified; comparison only','rights_screen':'reference_only','approval':'not_approved','source_evidence':e['evidence']}
                    candidates.append(candidate)
                    stage(candidate,images,r['id'],len(candidates))
                    if sum(bool(x.get('local_image')) for x in candidates)>=16:break
            elif e['provider']=='gutenberg':
                # Exact frontispiece linked in the 1914 US book; stage only.
                assert r['id']=='rose-philippine-duchesne'
                assert e['url']=='https://www.gutenberg.org/files/32165/32165-h/images/saint_duchesne.jpg'
                IMAGE_HOSTS.add('www.gutenberg.org')
                add({'provider':'gutenberg','title':'Mother Philippine Duchesne','artist':'Unknown portrait artist','credit':'G. E. M., Venerable Philippine Duchesne, New York: The America Press, 1914, frontispiece; Project Gutenberg 32165','date':'1914 publication','source_url':e['source_url'],'original_url':e['url'],'image_url':e['url'],'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
            elif e['provider']=='brugge':
                # Use only the exact manifest published by the museum, with a narrowly allowed host.
                assert e['manifest']=='https://dam.museabrugge.be/iiif/3/2607/manifest.json'
                host='dam.museabrugge.be'
                data=json.loads(request(e['manifest'],5*1024*1024,{host}))
                assert data.get('id')==e['manifest'] or data.get('@id')==e['manifest']
                canvases=data.get('items') or []
                assert len(canvases)==1,'unexpected canvas count; manual review required'
                body=canvases[0]['items'][0]['items'][0]['body']
                if isinstance(body,list):
                    assert len(body)==1
                    body=body[0]
                services=body.get('service') or []
                if services:
                    svc=services[0].get('id') or services[0].get('@id')
                    assert svc.startswith('https://'+host+'/')
                    url=svc.rstrip('/')+'/full/1200,/0/default.jpg'
                else:
                    url=body.get('id') or body.get('@id')
                    assert url.startswith('https://'+host+'/')
                IMAGE_HOSTS.add(host)
                add({'provider':'brugge','title':'Louis-Marie Grignon de Montfort','artist':'Van de Vyvere-Petyt lithographic workshop (catalog: Jacques Petyt)','date':'1890','credit':'Musea Brugge, 0020.GRO0336.III','source_url':e['source_url'],'original_url':url,'image_url':url,'manifest_url':e['manifest'],'manifest_rights':data.get('rights'),'license':'Public domain','license_url':'https://creativecommons.org/publicdomain/mark/1.0/','rights_screen':'source_claim_public_domain','approval':'not_approved'},e['evidence'],True)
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
                # Exact source hash and hold reason reviewed; stage for visual inspection ONLY.
                if e.get('stage_sha1'):
                    assert c['source_sha1']==e['stage_sha1'] and c['title']==e['file']
                    assert c.get('hold_reason')==e['stage_hold'] and c['license']==e['stage_license']
                    assert not c.get('restrictions')
                    assert not any(x in ' '.join(c.get('categories',[])).lower() for x in ('deletion requests','missing license','no permission','copyright violations','no source','missing permission'))
                    c['original_hold_reason']=c.pop('hold_reason')
                    c['rights_screen']='manual_review_pending_exact_evidence'
                    if e.get('stage_description'):c['description']=e['stage_description']
                # Narrow staging exception for the known 1904 US book scan only. This is not clearance.
                if e.get('verified_publication_sha1'):
                    assert r['id']=='katharine-drexel' and c['source_sha1']==e['verified_publication_sha1']
                    assert c['title']==e['file'] and c['license']=='No restrictions'
                    assert not c.get('restrictions') and c.get('hold_reason')=='unsupported or uncertain license'
                    assert 'landofsunshineha02newm' in c['description'] and '1904' in c['description']
                    c['rights_screen']='source_claim_public_domain_pending_publication_check'
                    c['source_license_original']=c['license']
                    c.pop('hold_reason',None)
                # Resolve one blank creator field against the authoritative catalog and exact source hash.
                if e.get('verified_creator_sha1'):
                    assert c['source_sha1']==e['verified_creator_sha1'] and c['title']==e['file']
                    assert c.get('hold_reason')=='incomplete creator/subject metadata' and not c.get('artist')
                    assert c.get('description') and not c.get('restrictions')
                    assert c['license']=='CC BY 4.0' and 'Category:CC-BY-4.0' in c['categories']
                    assert not any(x in ' '.join(c['categories']).lower() for x in ('deletion requests','missing license','no permission','copyright violations','no source','missing permission'))
                    c['artist']=e['verified_creator']
                    c['rights_screen']='source_claim_cc_attribution'
                    c.pop('hold_reason',None)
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

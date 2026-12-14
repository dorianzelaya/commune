import json, hashlib, shutil, sys
from pathlib import Path
from PIL import Image
research, app = map(Path, sys.argv[1:])
def read(p): return json.loads(p.read_text())
m=read(research/'docs/saints-artwork-research/cleared-assets.json')
a=read(research/'docs/saints-artwork-research/integration-audit.json')
i=read(research/'tools/saints-artwork/inventory.json')
p=read(research/'docs/saints-artwork-research/final-profile-map.json')
assert m['production_approved'] is False
assert len(m['cleared'])==252 and len(m['shared_artwork'])==12
assert len(p)==264 and set(p)=={r['id'] for r in i['rows']}
held=set(a['held'])
assert held=={'isidore-the-farmer','rita-of-cascia','gregory-of-narek','charles-lwanga-and-companions'}
d=app/'frontend/public/saints-artwork'
old=read(d/'credits.json')
source={r['url']:r for r in m['cleared']}
for c in old:
    assert source[c['asset']]['sha256']==c['sha256']
    assert hashlib.sha256((app/'frontend/public'/c['asset'].lstrip('/')).read_bytes()).hexdigest()==c['sha256']
for r in m['cleared']:
    assert r['asset_path']=='frontend/public/saints-artwork/'+r['id']+'.webp'
    src=research/r['asset_path']
    assert hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
    with Image.open(src) as im:
        assert im.format=='WEBP'
        im.load()
    if r['id'] not in held: shutil.copyfile(src,d/src.name)
assert len(list(d.glob('*.webp')))==248
src=research/'tools/saints-artwork/integration'
for name,target in [('saintsArtwork.js','frontend/src/data/saintsArtwork.js'),('credits.json','frontend/public/saints-artwork/credits.json'),('resolver.js','frontend/src/utils/saintsArtwork.js'),('Detail.jsx','frontend/src/pages/saintsFeasts/Detail.jsx'),('check.mjs','frontend/scripts/check-saints-artwork.mjs')]:
    shutil.copyfile(src/name,app/target)
shutil.copyfile(research/'docs/saints-artwork-research/integration-audit.json',app/'docs/saints-artwork-integration-audit.json')
print('Verified all 252 original files; copied 248 eligible files; preserved 12 shared profiles and four holds.')

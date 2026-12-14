#!/usr/bin/env python3
import hashlib,io,sys
from pathlib import Path
from PIL import Image,ImageOps
from acquire import request
URL="https://upload.wikimedia.org/wikipedia/commons/5/58/Padre_Claret%2C_de_Jean_Laurent.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail"
SOURCE_SHA="b5183159fc38b0a0694615f21bba095f7dba78fb84df190214ff702a2417f927"
WEBP_SHA="6da469c8f6be51c9efd443a39ff535cbf2abb645c54b19abb057401d644dbd2e"
def main():
    if len(sys.argv)!=2: raise SystemExit("Usage: fetch_claret.py OUTPUT_DIR")
    out=Path(sys.argv[1])/"images";out.mkdir(parents=True,exist_ok=True)
    raw=request(URL,20*1024*1024,{"upload.wikimedia.org"})
    actual=hashlib.sha256(raw).hexdigest()
    if actual!=SOURCE_SHA: raise ValueError("source hash mismatch: "+actual)
    with Image.open(io.BytesIO(raw)) as src:
        src.load();image=ImageOps.exif_transpose(src).convert("RGB")
        image.thumbnail((1200,1200),Image.Resampling.LANCZOS)
        path=out/"anthony-mary-claret-1.webp"
        image.save(path,"WEBP",quality=87,method=4)
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=WEBP_SHA: raise ValueError("optimized hash mismatch: "+digest)
    print({"source_sha256":actual,"webp_sha256":digest},flush=True)
if __name__=="__main__":main()

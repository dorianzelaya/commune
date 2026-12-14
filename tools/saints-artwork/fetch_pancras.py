#!/usr/bin/env python3
"""Fetch exact reviewed Rijksmuseum Pancras source and verify hashes."""
import hashlib, io, sys
from pathlib import Path
from PIL import Image, ImageOps
from acquire import request
SOURCE_URL = "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/92/Beeld_van_heilige_Pancratius%2C_RP-P-OB-4480%28R%29.jpg/1280px-Beeld_van_heilige_Pancratius%2C_RP-P-OB-4480%28R%29.jpg?utm_source=commons.wikimedia.org&utm_campaign=imageinfo&utm_content=thumbnail"
SOURCE_SHA256 = "1b6be4e9a17a11134450139ea79957dc17a00ec07b9cbdf1b46b0506a12de205"
WEBP_SHA256 = "43afaad23c86628cc119c004957c72659e8727378af8880da83e5b333e315029"
def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: fetch_pancras.py OUTPUT_DIR")
    image_dir = Path(sys.argv[1]) / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    raw = request(SOURCE_URL, 20 * 1024 * 1024, {"thumb.wikimedia.org"})
    got = hashlib.sha256(raw).hexdigest()
    if got != SOURCE_SHA256:
        raise ValueError(f"Rijksmuseum source hash mismatch: {got}")
    with Image.open(io.BytesIO(raw)) as original:
        original.load()
        image = ImageOps.exif_transpose(original).convert("RGB")
        image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
        path = image_dir / "pancras-of-rome-1.webp"
        image.save(path, "WEBP", quality=87, method=4)
    output_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if output_hash != WEBP_SHA256:
        raise ValueError(f"Optimized asset hash mismatch: {output_hash}")
    print({"source_sha256": got, "webp_sha256": output_hash, "path": str(path)}, flush=True)
if __name__ == "__main__":
    main()

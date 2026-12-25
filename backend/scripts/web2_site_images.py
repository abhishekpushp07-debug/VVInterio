"""WEB2: site-only imagery (generated for the website — never library / vibe / WoA / inspiration / jewels / flats) → WebP sizes in object storage,
db.assets {site_image: True, site_tag, audience "Site"}. Idempotent per tag. Usage: python scripts/web2_site_images.py"""
import io
import sys
import uuid

import requests
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
import os  # noqa: E402

import supa1  # noqa: E402

J = "https://static.prod-images.emergentagent.com/jobs/01718ec4-b2a0-4d6b-ad5d-625a452c0d67/images/"
SRC = {
    "hero": ("2184e50be8ac3e40f842b094b9c548c6a1de7845bd0e9974111c37786ad71e7e", "A warm living room with terracotta and saffron cushions, a teal wall and evening light"),
    "kitchen": ("d31d9b30c9e8918c58f5885e3dfa3561eedbc86a78367067775d3aacdeaab89f", "A bright sage-green modular kitchen with a terracotta backsplash"),
    "wardrobe": ("f60674e0450971584ac0cd178949256968ab133d7600352a1c49222881866643", "A bedroom with a walnut and fluted-glass sliding wardrobe"),
    "living": ("11c57e9a3f8be0fb50d92785362a059539a363f2e35c38d074765867de2ae6f7", "A light-oak TV unit with lit niches on a teal wall"),
    "ceiling": ("910f01db22e9e8ce36979e243a6ea0a048da6e7aaf8b83bfde539ea4216a8865", "A layered false ceiling with warm cove light and wooden rafters"),
    "full_home": ("60c66e73b3973be2484c70335a11ef0afce4969719f118a7666215c904c24915", "An open living and dining space with cane chairs and a balcony garden"),
    "visit": ("06e9129908261aaa2af81423af94a90c479126fc3f577cbb0d6d96c5f9e101fd", "Fabric, veneer and brass samples on a studio table with a cup of chai"),
}
SIZES = {"thumb": 480, "w480": 480, "card": 960, "w960": 960, "large": 1600}

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
for tag, (h, alt) in SRC.items():
    raw = requests.get(J + h + ".jpeg", timeout=60).content
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    aid = (db.assets.find_one({"site_image": True, "site_tag": tag}, {"id": 1}) or {}).get("id") or uuid.uuid4().hex[:12]
    variants = {}
    for k, w in SIZES.items():
        x = im.copy()
        if x.width > w:
            x = x.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        x.save(buf, "WEBP", quality=78 if w < 1000 else 80, method=6)
        p = supa1.put_bytes(f"site/{tag}/{k}.webp", buf.getvalue(), "image/webp", "media")["path"]
        variants[k] = {"path": p, "mime": "image/webp", "width": x.width, "height": x.height, "bytes": buf.tell()}
    db.assets.update_one({"id": aid}, {"$set": {"id": aid, "site_image": True, "site_tag": tag, "audience": "Site", "kind": "site", "alt": alt, "width": im.width, "height": im.height,
                                                "variants": variants, "source": "WEB2 site imagery (generated for the website)", "source_key": f"web2-site:{tag}"}}, upsert=True)
    print(tag, aid, {k: v["bytes"] for k, v in variants.items()})

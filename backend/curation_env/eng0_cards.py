"""ENG0 picture cards (REQ-782/783): ~20 tags per Approved / Pre-approved picture from the LOCAL models + metadata only (no paid AI).
Runs in the curation venv:  $VV_CURATION_VENV/bin/python eng0_cards.py all   |   ... eng0_cards.py image <path>  (prints the card JSON)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pictures_clip as C  # noqa: E402

SETS = {
    "size_band": {"S": ["a small compact room in an apartment", "a tiny room with little floor space"], "M": ["a medium sized room in an apartment"],
                  "L": ["a large spacious room", "a very big luxurious open room"]},
    "shape": {"square": ["a square room"], "long": ["a long narrow room"]},
    "lighting": {"daylight": ["a room lit by daylight from a window"], "warm lamps": ["a room lit by warm evening lamps"], "cove lighting": ["a room with hidden LED cove lighting"],
                 "chandelier": ["a room with a chandelier or pendant light"]},
    "bed_type": {"upholstered bed": ["an upholstered fabric headboard bed"], "panelled bed": ["a bed with a tall wooden panelled headboard wall"], "platform bed": ["a low platform bed"],
                 "storage bed": ["a bed with storage drawers underneath"], "four-poster bed": ["a four-poster canopy bed"], "floating bed": ["a floating bed with hidden legs"],
                 "wingback bed": ["a wingback bed with a curved headboard"], "trestle bed": ["a simple wooden trestle bed frame"], "none": ["a room with no bed"]},
    "storage_type": {"sliding wardrobe": ["a sliding door wardrobe"], "hinged wardrobe": ["a hinged door wardrobe"], "wardrobe + loft": ["a wardrobe with loft cabinets up to the ceiling"],
                     "mirror-front wardrobe": ["a wardrobe with mirror doors"], "open + closed wardrobe": ["an open shelf wardrobe"], "TV wall unit": ["a TV wall unit with cabinets"],
                     "display showcase": ["a glass display showcase cabinet"], "crockery unit": ["a crockery cabinet in a dining room"], "sideboard": ["a low sideboard credenza"],
                     "none": ["a room with no cabinets"]},
    "sofa_type": {"L-shaped sectional": ["an L-shaped sectional sofa"], "U-shaped sectional": ["a U-shaped sectional sofa"], "3-seater": ["a three seater sofa"],
                  "2-seater": ["a small two seater sofa"], "3-seater + 2 armchairs": ["a sofa with two armchairs"], "3-seater + chaise": ["a sofa with a chaise lounge"], "none": ["a room with no sofa"]},
    "kitchen_shape": {"island": ["a kitchen with an island"], "U-shaped": ["a U-shaped kitchen"], "L-shaped": ["an L-shaped kitchen"], "parallel": ["a parallel galley kitchen"],
                      "straight": ["a straight single wall kitchen"], "none": ["a room that is not a kitchen"]},
    "ceiling_type": {"peripheral cove": ["a false ceiling with a cove light border"], "central raft with cove": ["a false ceiling with a central raised panel and cove light"],
                     "coffered grid": ["a coffered grid ceiling"], "wooden slat strip": ["a ceiling with wooden slats"], "double-layer stepped": ["a double layered stepped false ceiling"],
                     "tray with crown moulding": ["a tray ceiling with crown moulding"], "plain with track lights": ["a plain flat ceiling with track lights"]},
    "has_bed": {"yes": ["a photo of a bedroom with a bed clearly visible"], "no": ["a photo of a room without a bed"]},
    "has_wardrobe": {"yes": ["a photo of a bedroom with a tall built-in wardrobe clearly visible"], "no": ["a photo of a room without any wardrobe"]},
    "has_sofa": {"yes": ["a photo of a living room with a sofa clearly visible"], "no": ["a photo of a room without a sofa"]},
    "has_tv_unit": {"yes": ["a photo of a living room with a TV wall unit with cabinets"], "no": ["a photo of a living room without a TV unit"]},
    "has_crockery": {"yes": ["a photo of a dining room with a crockery cabinet or sideboard against the wall"], "no": ["a photo of a dining room with no cabinet"]},
    "has_ceiling_feature": {"yes": ["a photo showing a decorative false ceiling with cove lights"], "no": ["a photo where the ceiling is plain or not visible"]},
    "window_position": {"left": ["a window on the left wall"], "right": ["a window on the right wall"], "back": ["a window on the back wall"], "none": ["a room with no window visible"]},
}
KIT = {"kitchen_u": "U-shaped", "kitchen_l": "L-shaped", "kitchen_parallel": "parallel", "kitchen_straight": "straight", "kitchen_island": "island"}
ROOM = {"bedroom": "bedroom", "master_bedroom": "bedroom", "kids": "bedroom", "wardrobe_wall": "bedroom", "living": "living", "tv_wall": "living", "dining": "dining",
        "ceiling": "ceiling", **{k: "kitchen" for k in KIT}}
PUBLIC_OK = {"vv", "pixabay", "unsplash", "cc0", "pdm", "cc-by", "cc-by-sa"}


def feats():
    return {k: (list(v), C._group([v[x] for x in v])) for k, v in SETS.items()}


def card(p, e, F):
    out = {}
    for k, (labels, T) in F.items():
        pr = C._soft(100 * T @ e)
        i = int(np.argmax(pr))
        out[k] = {"v": labels[i], "p": round(float(pr[i]), 3)}
    lic = p.get("licence") or {}
    rc = p.get("room_class")
    sc = (p.get("size_class") or "").upper()
    band = out["size_band"]["v"]
    if sc in ("S", "M", "L") and band != sc:
        band = max(band, sc, key="SML".index)  # take the larger of model + metadata (never claims a picture is smaller than it looks)
    return {
        "id": p["id"], "room": ROOM.get(rc, rc), "room_class": rc, "size_band": band, "size_band_ft": {"S": "≤10×12 ft", "M": "10×12–13×14 ft", "L": "≥13×14 ft"}[band],
        "shape": out["shape"]["v"], "level": (p.get("level_fit") or [None])[0], "levels": p.get("level_fit") or [], "style": p.get("style"),
        "colours": [c.get("name") for c in (p.get("palette") or [])[:3]], "materials": p.get("materials") or [], "lighting": out["lighting"]["v"],
        "bed_type": out["bed_type"], "storage_type": out["storage_type"], "sofa_type": out["sofa_type"],
        "kitchen_shape": {"v": KIT[rc], "p": 1.0} if rc in KIT else out["kitchen_shape"], "ceiling_type": out["ceiling_type"],
        "presence": {k[4:]: out[k]["p"] if out[k]["v"] == "yes" else round(1 - out[k]["p"], 3) for k in out if k.startswith("has_")},
        "camera_angle": p.get("angle"), "window_position": out["window_position"]["v"], "quality": (p.get("quality") or {}).get("blur"),
        "dated": p.get("dated_clip"), "india_fit": p.get("indian_fit"), "source": p.get("source"), "licence": lic.get("label") or lic.get("code"),
        "public_allowed": (lic.get("code") or p.get("source")) in PUBLIC_OK, "status": p.get("status"), "by": "local models (OpenCLIP) + metadata",
    }


def run_all():
    from pymongo import MongoClient
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    F = feats()
    n = 0
    for p in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}}, {"_id": 0}):
        if not p.get("emb"):  # no stored embedding (VV originals): embed the stored card image locally
            import io
            from PIL import Image
            from storage import get_object
            a = db.assets.find_one({"id": p.get("asset_id")}, {"_id": 0, "variants": 1}) or {}
            path = ((a.get("variants") or {}).get("card") or {}).get("path")
            if not path:
                continue
            p["emb"] = C.embed([Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")])[0].astype(np.float16).tobytes()
        e = np.frombuffer(p["emb"], dtype=np.float16).astype(np.float32)
        e = e / np.linalg.norm(e)
        db.eng0_cards.replace_one({"id": p["id"]}, card(p, e, F), upsert=True)
        n += 1
    print(json.dumps({"cards": n, "no_embedding": db.pictures.count_documents({"status": {"$in": ["Approved", "Pre-approved"]}, "emb": None})}))


def run_image(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    c = C.classify([im])[0]
    e = np.frombuffer(c["emb"], dtype=np.float16).astype(np.float32)
    e = e / np.linalg.norm(e)
    p = {"id": os.path.basename(path), "room_class": c["room"][0]["id"], "level_fit": [s["id"].split("-")[0] for s in c["styles"][:1]], "style": c["styles"][0]["id"],
         "materials": c["materials"], "angle": c["angle"], "indian_fit": c["indian_fit"], "source": "vv", "licence": {"code": "vv", "label": "VV original (Owner)"}, "status": "Proof"}
    print(json.dumps(card(p, e, feats())))


if __name__ == "__main__":
    run_all() if sys.argv[1] == "all" else run_image(sys.argv[2])

"""FM4-A library depth from FREE sources (preview curation only; curation venv for source/sheets/apply).
  source CAT N      free sourcing into Candidates (Openverse, Pixabay, Unsplash, Wikimedia; credits + licence stored by pictures_job)
  sheets CAT ROUND  next <=60 unreviewed landscape Candidates of CAT → /app/test_reports/fm4a/CAT_rROUND_{a,b}.jpg + .json (model proposals shown)
  apply CAT ROUND   apply /app/test_reports/fm4a/CAT_rROUND_verdicts.json: "CAT/type/band/level" = approve with those truthful tags, "R:reason" = reject
  stats             approved / rejected per category and round
No paid AI; local OpenCLIP only for proposals. Approved = status Pre-approved, decided_by FM4-A visual review, fit card tagged reviewed {cat, type, band, level, room}."""
import io
import json
import os
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
from pymongo import MongoClient  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/test_reports/fm4a"
PHASE = os.environ.get("FM4_PHASE", "FM4-A")
VISUAL = f"{PHASE} visual review (E1)"
QUERIES = {
    "FC": ["false ceiling design", "gypsum false ceiling", "cove lighting ceiling", "pop ceiling design living room", "tray ceiling bedroom", "coffered ceiling room",
           "wooden slat ceiling", "recessed ceiling led strip", "false ceiling bedroom", "ceiling design hall"],
    "WR": ["sliding wardrobe bedroom", "built in wardrobe bedroom", "fitted wardrobe", "mirror wardrobe bedroom", "wardrobe with loft cabinets", "bedroom closet doors",
           "hinged door wardrobe", "white wardrobe bedroom", "wooden wardrobe bedroom"],
    "BED": ["platform bed bedroom", "upholstered bed bedroom", "four poster bed bedroom", "storage bed bedroom", "wooden bed bedroom", "panelled headboard bedroom",
            "wingback bed bedroom", "low bed minimalist bedroom", "double bed bedroom interior"],
    "KIT": ["small modular kitchen", "l shaped kitchen", "parallel kitchen", "galley kitchen", "u shaped kitchen", "one wall kitchen", "compact apartment kitchen",
            "modern kitchen cabinets", "white kitchen interior"],
    "TV": ["tv unit living room", "tv wall unit", "tv cabinet living room", "media wall living room", "floating tv console", "tv wall panel living room", "television stand living room"],
    "CR": ["crockery unit", "dining room sideboard", "china cabinet dining room", "display cabinet dining room", "home bar cabinet", "buffet sideboard dining", "glass display cabinet home"],
}
QUERIES_B = {  # FM4-B: Indian-home terms first for pooja / study
    "SOF": ["living room sofa", "sectional sofa living room", "l shaped sofa living room", "three seater sofa living room", "sofa and armchairs living room", "modern sofa interior", "chaise sofa living room", "cozy living room sofa"],
    "DIN": ["dining table interior", "dining room table chairs", "round dining table", "marble dining table", "dining area apartment", "glass dining table", "wooden dining table interior", "dining bench interior"],
    "STU": ["study nook", "home study desk", "study table bedroom", "home office corner desk", "desk with bookshelf home", "floating desk wall", "study room interior india", "window desk home"],
    "POO": ["pooja room", "mandir unit", "pooja cabinet", "home mandir", "pooja unit design", "puja room home", "home temple india wooden", "pooja niche"],
}
ROOM = {"SOF": "living", "DIN": "dining", "STU": "study", "POO": "pooja", "FC": "ceiling", "WR": "wardrobe", "BED": "bedroom", "KIT": "kitchen", "TV": "tv_wall", "CR": "dining"}
TYPES = {
    "SOF": {"L": "L-shaped sectional", "3a": "3-seater + 2 armchairs", "2": "2-seater", "3": "3-seater", "2a": "2-seater + 2 armchairs", "3c": "3-seater + chaise"},
    "DIN": {"rect": "rectangular dining table", "round": "round dining table", "bench": "bench + chairs dining", "ext": "extendable dining table", "oval": "oval dining table", "sq": "square dining table",
            "marble": "marble-top dining table", "glass": "glass-top dining table", "banq": "banquette corner dining", "drop": "drop-leaf dining table"},
    "STU": {"wds": "wall desk + open shelves", "flo": "floating desk", "dbs": "desk + bookshelf", "L": "corner L-desk", "win": "window desk", "fold": "fold-down wall desk", "doc": "desk + overhead cabinets", "nook": "study nook with pinboard"},
    "POO": {"wall": "wall-mounted pooja unit", "jaali": "pooja niche with jaali doors", "floor": "floor mandir with bells", "corner": "corner pooja unit", "ledge": "floating ledge + backlit panel",
            "cab": "pooja cabinet with drawers", "carved": "carved wood mandir", "marble": "marble pooja shelf"},
    "BED": {"pan": "panelled bed", "sto": "storage bed", "pla": "platform bed", "uph": "upholstered bed", "tre": "trestle bed", "fp": "four-poster bed", "flo": "floating bed", "wing": "wingback bed"},
    "WR": {"hin": "hinged wardrobe", "sli": "sliding wardrobe", "mir": "mirror-front wardrobe", "wl": "wardrobe + loft", "oc": "open + closed wardrobe", "loft": "loft storage", "lod": "loft over the door"},
    "FC": {"cove": "peripheral cove", "fpl": "floating panel + profile light", "raft": "central raft with cove", "track": "plain with track lights", "slat": "wooden slat strip",
           "tray": "tray with crown moulding", "cof": "coffered grid", "step": "double-layer stepped"},
    "KIT": {"L": "L-shaped", "U": "U-shaped", "I": "straight", "P": "parallel"},
    "TV": {"tvu": "TV wall unit with closed storage", "f2c": "floor-to-ceiling TV wall", "ftc": "floating TV console + wall shelves", "cred": "low credenza + panel"},
    "CR": {"cru": "crockery unit", "sb": "sideboard", "show": "display showcase", "wcs": "wall-hung crockery + sideboard", "bar": "bar + crockery unit"},
}
LEVEL = {"min": "minimal", "mod": "modern", "lux": "royal"}
PROPOSE = {"SOF": "sofa_type", "DIN": "room", "STU": "room", "POO": "room", "BED": "bed_type", "WR": "storage_type", "FC": "ceiling_type", "KIT": "kitchen_shape", "TV": "storage_type", "CR": "storage_type"}


def now():
    return datetime.now(timezone.utc).isoformat()


QUERIES2 = {
    "BED": ["bedroom interior design", "modern bedroom interior", "master bedroom interior", "apartment bedroom", "bed with headboard bedroom", "luxury bedroom interior",
            "scandinavian bedroom", "minimalist bedroom interior", "cozy bedroom interior", "hotel style bedroom"],
    "KIT": ["kitchen interior design", "modern kitchen interior", "apartment kitchen interior", "small kitchen interior", "minimalist kitchen", "luxury kitchen interior",
            "kitchen with cabinets and counter", "contemporary kitchen", "white modular kitchen", "grey kitchen cabinets"],
    "FC": ["living room interior ceiling lights", "bedroom interior false ceiling", "living room recessed lighting", "modern living room interior india", "hall interior design"],
    "WR": ["bedroom with wardrobe", "bedroom interior with closet", "wardrobe interior design", "bedroom storage cabinets"],
}


QUERIES3 = {
    "BED": ["bedroom", "bedroom design", "modern bedroom design", "bedroom decor", "bedroom furniture", "double bed", "bedroom apartment interior", "elegant bedroom", "contemporary bedroom", "grey bedroom"],
    "KIT": ["kitchen", "kitchen design", "modern kitchen", "kitchen furniture", "kitchen decor", "white kitchen", "dark kitchen cabinets", "kitchen remodel", "home kitchen", "wooden kitchen"],
    "CR": ["dining room", "dining room interior", "modern dining room", "dining room furniture", "dining area apartment", "dining room cabinet"],
    "TV": ["living room tv", "living room with television", "modern living room interior", "tv room", "living room furniture", "lounge interior television"],
}


QUERIES4 = {
    "TV": ["indian living room tv unit", "living room interior india", "tv unit design india", "apartment living room tv wall", "modern hall interior tv"],
    "BED": ["indian bedroom interior", "bedroom interior india", "master bedroom india", "bedroom wardrobe india", "bedroom false ceiling india"],
    "FC": ["false ceiling india", "pop design hall", "gypsum ceiling living room india", "ceiling design bedroom india", "living room ceiling lights india"],
    "KIT": ["modular kitchen india", "indian kitchen interior", "kitchen design india", "small indian kitchen", "parallel kitchen india"],
}


QUERIES5 = {
    "BED": ["bedroom interior", "white bedroom", "bedroom wall decor", "bedroom lamp bed", "comfortable bedroom", "beige bedroom", "blue bedroom", "wood bedroom", "luxury bed", "bedroom pillows interior"],
    "KIT": ["kitchen counter", "kitchen sink window", "kitchen cabinet design", "black kitchen", "green kitchen", "kitchen backsplash", "kitchen shelves interior", "kitchen apartment"],
    "TV": ["tv living room interior", "living room television wall", "flat screen tv living room", "tv cabinet", "media console living room", "television interior"],
    "FC": ["ceiling lighting living room", "led ceiling living room", "ceiling lamp living room interior", "bedroom ceiling light", "recessed lights living room"],
    "CR": ["sideboard", "buffet cabinet", "dining sideboard interior", "display cabinet", "china cabinet", "credenza dining"],
    "WR": ["wardrobe", "closet bedroom", "sliding door closet", "bedroom cupboard", "built-in closet"],
}


QUERIES_B2 = {
    "STU": ["work from home desk", "desk by the window", "bedroom desk setup", "minimal desk setup", "wooden desk room", "home workspace", "desk shelves wall", "reading corner desk"],
    "SOF": ["living room couch", "grey couch living room", "beige sofa living room", "velvet sofa interior", "apartment living room couch", "living room interior design", "white sofa living room", "leather sofa living room"],
    "DIN": ["dining room interior design", "dining table apartment", "dining table pendant light", "modern dining table chairs", "small dining table", "dining nook", "dining space home", "family dining table"],
    "WR": ["wardrobe bedroom interior", "closet doors bedroom", "built in wardrobe white", "walk in closet", "bedroom cabinets", "sliding closet doors"],
    "FC": ["bedroom ceiling design", "false ceiling bedroom", "living room ceiling design", "cove lighting living room", "ceiling lights bedroom interior"],
    "CR": ["sideboard dining room", "dining room cabinet interior", "crockery cabinet", "glass cabinet dining", "buffet table dining room"],
}


QUERIES_B3 = {
    "SOF": ["sofa cushions living room", "modern living room", "living room decor", "minimalist living room", "scandinavian living room", "living room plants sofa", "bright living room", "living room with rug"],
    "DIN": ["dining room", "dining chairs", "dining room decor", "dining table set", "scandinavian dining room", "dining room lighting", "minimalist dining room", "dining area"],
    "WR": ["bedroom closet", "wardrobe doors", "clothes cabinet bedroom", "bedroom built-ins", "dressing room", "closet design"],
}


QUERIES_B4 = {
    "SOF": ["couch", "sofa", "living room", "lounge room", "family room interior", "apartment interior living", "living space", "sitting room"],
    "DIN": ["dinner table room", "dining", "eat-in kitchen dining table", "breakfast nook", "dining room chandelier", "wooden table chairs room"],
    "WR": ["closet", "wardrobe", "bedroom storage", "cupboard bedroom", "master bedroom closet", "bedroom wall unit"],
    "STU": ["study", "study room", "home office", "workspace room", "desk", "kids study table"],
}


QUERIES_B5 = {
    "DIN": ["dining room table", "kitchen table chairs", "modern dining area", "round table chairs interior", "dining room window", "dining room plants", "dining table flowers interior", "apartment dining room"],
    "SOF": ["sectional couch", "living room couch pillows", "green sofa", "blue sofa living room", "corner sofa", "living room sectional", "sofa interior design", "modern couch"],
}


QUERIES_B7 = {"POO": ["pooja room home", "mandir cabinet home", "wooden mandir living room", "pooja unit apartment", "home mandir design wooden", "pooja corner home interior"]}


def sourceb(cat, n, providers, tag=""):
    if tag == "b7":
        QUERIES_B[cat] = QUERIES_B7[cat]
        providers_id = f"{providers}_{tag}"
    elif tag == "b6":
        QUERIES_B[cat] = QUERIES_B5[cat]
        providers_id = f"{providers}_{tag}"
    elif tag == "b5":
        QUERIES_B[cat] = QUERIES_B4[cat]
        providers_id = f"{providers}_{tag}"
    elif tag == "b4":
        QUERIES_B[cat] = QUERIES_B3[cat]
        providers_id = f"{providers}_{tag}"
    elif tag:
        QUERIES_B[cat] = QUERIES_B2[cat]
        providers_id = f"{providers}_{tag}"
    else:
        providers_id = providers
    import pictures_job as J
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    plan = [{"style": None, "room": ROOM[cat], "q": q, "short": q} for q in QUERIES_B[cat]]
    print(J.run(f"fm4b_{cat}_{providers_id}", plan, target_new=n, providers=providers.split("+")))


def source2(cat, n, rnd="2"):
    if rnd == "5":
        QUERIES2[cat] = QUERIES5[cat]
    elif rnd == "6":
        pass
    elif rnd == "4":
        QUERIES2[cat] = QUERIES4[cat]
    elif rnd != "2":
        QUERIES2[cat] = QUERIES3[cat]
    import pictures_job as J
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    plan = [{"style": None, "room": ROOM[cat], "q": q, "short": q} for q in QUERIES2[cat]]
    if rnd == "6":  # Unsplash only: the best free yield in rounds 1-5
        plan = [{"style": None, "room": ROOM[cat], "q": q, "short": q} for q in QUERIES2.get(cat, []) + QUERIES5.get(cat, [])]
    print(J.run(f"fm4a_{cat}_{rnd}", plan, target_new=n, providers=["unsplash"] if rnd == "6" else ["pixabay", "unsplash", "openverse"]))


def source(cat, n):
    import pictures_job as J
    orig = J.settings
    J.settings = lambda: {**orig(), "pre_approval": False}
    plan = [{"style": None, "room": ROOM[cat], "q": q, "short": q} for q in QUERIES[cat]]
    print(J.run(f"fm4a_{cat}", plan, target_new=n, providers=["openverse", "pixabay", "unsplash", "wikimedia"]))


ROOM_OK = {"SOF": {"living"}, "DIN": {"dining", "living"}, "BED": {"bedroom"}, "WR": {"bedroom"}, "KIT": {"kitchen"}, "TV": {"living"}, "CR": {"dining", "living"}}
SRC_ORDER = {"unsplash": 0, "pixabay": 1, "openverse": 2, "wikimedia": 3}


def queue(cat):
    q = {"batch_id": {"$regex": f"^fm4[ab]_{cat}(_|$)"}, "status": "Candidate", "fm4a": {"$exists": False}}
    rows = [p for p in db.pictures.find(q, {"_id": 0}).sort("created_at", 1) if (p.get("width") or 0) / max(p.get("height") or 1, 1) >= 1.2]
    if cat in ROOM_OK:  # round 2+: the local model must see the target room first (close-ups and other rooms wait at the end)
        rows.sort(key=lambda p: (p.get("room_class") not in ROOM_OK[cat] or (p.get("room_conf") or 0) < 0.6, SRC_ORDER.get(p["source"], 4)))
    return rows


def thumb(p):
    from PIL import Image
    from storage import get_object
    if p.get("asset_id"):
        a = db.assets.find_one({"id": p["asset_id"]}, {"_id": 0, "variants": 1}) or {}
        path = ((a.get("variants") or {}).get("card") or {}).get("path")
        if path:
            return Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")
    import requests
    url = (p.get("display") or {}).get("card") or (p.get("display") or {}).get("src")
    return Image.open(io.BytesIO(requests.get(url, timeout=30).content)).convert("RGB")


def proposal(cat, p, F):
    import fit_cards as FC
    import numpy as np
    e = np.frombuffer(p["emb"], np.float16).astype(np.float32)
    t = FC.tags(e / np.linalg.norm(e), F)
    v = t[PROPOSE[cat]] if PROPOSE[cat] != "room" else {"v": p.get("room_class"), "p": p.get("room_conf") or 0}
    return {"type": f"{v['v']} {v['p']:.0%}", "band": t["size_band"]["v"], "level": f"{t['level_clip']['v']} {t['level_clip']['p']:.0%}"}


def sheets(cat, rnd):
    from PIL import Image, ImageDraw, ImageFont
    import fit_cards as FC
    os.makedirs(OUT, exist_ok=True)
    rows = queue(cat)[:60]
    F = FC.feats()
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15) if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") else ImageFont.load_default()
    idx = []
    for half, part in (("a", rows[:30]), ("b", rows[30:])):
        if not part:
            continue
        W, H, cols = 330, 270, 6
        sheet = Image.new("RGB", (W * cols, H * ((len(part) + cols - 1) // cols)), "white")
        d = ImageDraw.Draw(sheet)
        for i, p in enumerate(part):
            n = len(idx) + 1
            try:
                im = thumb(p)
                im.thumbnail((W - 6, H - 50))
            except Exception:  # noqa: BLE001
                im = Image.new("RGB", (W - 6, H - 50), "grey")
            x, y = (i % cols) * W, (i // cols) * H
            sheet.paste(im, (x + 3, y + 3))
            pr = proposal(cat, p, F)
            d.rectangle([x + 3, y + 3, x + 52, y + 26], fill="black")
            d.text((x + 7, y + 5), f"#{n}", fill="white", font=font)
            d.text((x + 4, y + H - 46), f"{pr['type']} · {pr['band']}", fill="black", font=font)
            d.text((x + 4, y + H - 26), f"{pr['level']} · {p['source']}", fill="black", font=font)
            idx.append({"n": n, "id": p["id"], "source": p["source"], "query": p.get("query"), "w": p.get("width"), "h": p.get("height"), "proposal": pr})
        sheet.save(f"{OUT}/{cat}_r{rnd}_{half}.jpg", quality=72)
    json.dump(idx, open(f"{OUT}/{cat}_r{rnd}.json", "w"), indent=1)
    print(len(idx), "on sheets;", len(queue(cat)) - len(idx), "more waiting")


def apply(cat, rnd):
    import fit_cards as FC
    import numpy as np
    idx = {str(x["n"]): x for x in json.load(open(f"{OUT}/{cat}_r{rnd}.json"))}
    ver = json.load(open(f"{OUT}/{cat}_r{rnd}_verdicts.json"))
    assert set(ver) == set(idx), "every picture on the sheet needs its own verdict"
    F = FC.feats()
    ok = bad = 0
    for k, v in ver.items():
        p = db.pictures.find_one({"id": idx[k]["id"]}, {"_id": 0})
        if v.startswith("R:"):
            db.pictures.update_one({"id": p["id"]}, {"$set": {"status": "Rejected", "reject_reasons": [v[2:].strip()], "decided_by": VISUAL, "decided_at": now(),
                                                              "fm4a": {"round": rnd, "cat": cat, "phase": PHASE, "verdict": "rejected", "reason": v[2:].strip()}}})
            bad += 1
            continue
        c, t, band, lvl, *room = v.split("/")
        assert c in TYPES and t in TYPES[c] and band in ("S", "M", "L") and lvl in LEVEL, (k, v)
        rv = {"cat": c, "type": TYPES[c][t], "band": band, "level": LEVEL[lvl], "room": room[0] if room else {"SOF": "living", "DIN": "dining", "STU": "study", "POO": "pooja", "FC": "ceiling", "WR": "bedroom", "BED": "bedroom", "KIT": "kitchen", "TV": "living", "CR": "dining"}[c]}
        db.pictures.update_one({"id": p["id"]}, {"$set": {"status": "Pre-approved", "auto_approved": False, "decided_by": VISUAL, "decided_at": now(), "level_fit": [rv["level"]],
                                                          "fm4a": {"round": rnd, "cat": cat, "phase": PHASE, "verdict": "approved", **rv}}})
        if p.get("asset_id"):
            db.assets.update_one({"id": p["asset_id"]}, {"$set": {"classification": "approved picture"}})
        p = db.pictures.find_one({"id": p["id"]}, {"_id": 0})
        e = np.frombuffer(p["emb"], np.float16).astype(np.float32)
        cd = FC.card(p, e / np.linalg.norm(e), F)
        cd.update({"size_band": band, "levels": [rv["level"]], "level": rv["level"], "reviewed": rv, "by": VISUAL})
        db.fit_cards.replace_one({"id": p["id"]}, cd, upsert=True)
        ok += 1
    print(json.dumps({"cat": cat, "round": rnd, "approved": ok, "rejected": bad}))


def stats():
    out = {}
    for p in db.pictures.find({"fm4a": {"$exists": True}}, {"_id": 0, "fm4a": 1}):
        k = f"{p['fm4a']['cat']} r{p['fm4a']['round']}"
        out.setdefault(k, {"approved": 0, "rejected": 0})[p["fm4a"]["verdict"]] += 1
    tot = {"approved": sum(v["approved"] for v in out.values()), "rejected": sum(v["rejected"] for v in out.values())}
    print(json.dumps({"rounds": out, "total": tot, "waiting": {c: len(queue(c)) for c in QUERIES}}, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    t0 = time.time()
    {"source": lambda: source(sys.argv[2], int(sys.argv[3])), "sourceb": lambda: sourceb(sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else ""), "source2": lambda: source2(sys.argv[2], int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "2"), "sheets": lambda: sheets(sys.argv[2], int(sys.argv[3])),
     "apply": lambda: apply(sys.argv[2], int(sys.argv[3])), "stats": stats}[cmd]()
    print(f"{time.time() - t0:.0f}s")

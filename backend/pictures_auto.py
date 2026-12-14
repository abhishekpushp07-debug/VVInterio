"""ID1.26 Auto-approval v2 (preview curation only; zero paid AI). A picture is auto-approved only when ALL agree:
(a) OpenCLIP ViT-B-32 room top-1 with confidence + margin, (b) a second local model (SigLIP ViT-B-16) with the same top-1, (c) the search query's room,
(d) provider metadata keywords (tags / alt text / title) → same room family, plus confusion guards and a commercial-interior veto. Anything else → "Unsure" (stays in the queue).
Run: python pictures_auto.py classify | calibrate | apply"""
import io
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
from pymongo import MongoClient  # noqa: E402

import pictures_taxonomy as T  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FAMILY = {"living": "living", "tv_wall": "tv", "dining": "dining", "master_bedroom": "bedroom", "bedroom": "bedroom", "kids": "kids", "study": "study",
          "wardrobe_wall": "wardrobe", "ceiling": "ceiling", "pooja": "pooja", "foyer": "foyer", "balcony": "balcony", "utility": "utility", "bath": "bath",
          **{k: "kitchen" for k in T.ROOM_IDS if k.startswith("kitchen")}}
KW = {"living": r"living|lounge|sofa|couch|sitting room|family room", "tv": r"\btv\b|television|media (wall|unit)|entertainment", "dining": r"dining",
      "bedroom": r"bed ?room|\bbed\b|master bed", "kids": r"\bkids?\b|child|nursery|playroom", "study": r"home office|study|\bdesk\b|workspace",
      "wardrobe": r"wardrobe|closet|dressing", "ceiling": r"ceiling", "pooja": r"pooja|puja|mandir|prayer room", "foyer": r"entr(y|ance)|foyer|hallway",
      "balcony": r"balcony|terrace|patio", "utility": r"laundry|utility", "bath": r"bath|toilet|shower|washroom|vanity", "kitchen": r"kitchen"}
COMMERCIAL = r"hotel|restaurant|\bcafe|caf\u00e9|showroom|\bstore\b|\bshop\b|lobby|\bbar\b|museum|church|\bmall\b|airport|station|classroom|hospital|cowork|conference|office building|exhibition|\bpub\b"
GUARD = {"tv": {"conf": 0.97, "need": r"tv (unit|wall|cabinet|console)|media (wall|unit)|entertainment (unit|wall|center|centre)|tv room|living room", "veto": r"vintage|retro|antique|amplifier|\bold\b|repair"}, "dining": {"conf": 0.95, "veto": r"island|bar stool|barstool|banquet|party|wedding|event|restaurant"},
         "bedroom": {"conf": 0.9, "veto": r"pillow|duvet|bedding|bed linen|\bsheets?\b|blanket|breakfast|cushion"}, "ceiling": {"conf": 0.97}, "utility": {"conf": 0.97},
         "study": {"conf": 0.95}, "pooja": {"conf": 0.97, "veto": r"exterior|dome|monument"}, "foyer": {"conf": 0.95}}
DEFAULT = {"conf": 0.9, "margin": 0.5, "siglip_conf": 0.5, "not_room": 0.1}


def meta_text(p):
    return " ".join([p.get("title") or "", " ".join(t for t in (p.get("tags") or []) if t), p.get("query") or ""]).lower()


def meta_families(p):
    t = " ".join([p.get("title") or "", " ".join(t for t in (p.get("tags") or []) if t)]).lower()
    return {f for f, rx in KW.items() if re.search(rx, t)}


def fam_pick(p):
    """Model A at room-family level (kitchen shapes summed, master + other bedroom summed) → (family, best class in it, family prob, margin)."""
    alt = p.get("room_alt") or []
    agg = {}
    for a in alt:
        f = FAMILY.get(a["id"])
        agg[f] = agg.get(f, 0) + a["p"]
    if not agg:
        return FAMILY.get(p.get("room_class")), p.get("room_class"), p.get("room_conf") or 0, 0
    fam, pf = max(agg.items(), key=lambda kv: kv[1])
    other = max((v for k, v in agg.items() if k != fam), default=0)
    best = max((a for a in alt if FAMILY.get(a["id"]) == fam), key=lambda a: a["p"])["id"]
    return fam, best, round(pf, 3), round(pf - other, 3)


def decide(p, th=DEFAULT):
    """→ (auto: bool, reasons: list of what disagreed). Agreement is checked per room family (a kitchen of any shape, any bedroom)."""
    why = []
    if p.get("room_set_by"):
        return False, ["designer changed the room"]
    fam, r, pf, margin = fam_pick(p)
    g = GUARD.get(fam, {})
    if pf < max(th["conf"], g.get("conf", 0)):
        why.append("model A not confident")
    if margin < th["margin"]:
        why.append("model A margin small")
    s = p.get("siglip") or {}
    if FAMILY.get(s.get("room")) != fam or s.get("p", 0) < th["siglip_conf"]:
        why.append("model B disagrees")
    if FAMILY.get(p.get("query_room")) != fam:
        why.append("search room differs")
    mf = meta_families(p)
    if fam not in mf:
        why.append("metadata does not name this room")
    txt = meta_text(p)
    if re.search(COMMERCIAL, txt):
        why.append("commercial interior")
    if re.search(r"illustration|\bicon\b|vector|clipart|clip art|drawing|cartoon|archival|black and white photograph", txt):
        why.append("not a photograph of a finished room")
    if g.get("need") and not re.search(g["need"], txt):
        why.append("confusion guard: required words missing")
    if g.get("veto") and re.search(g["veto"], txt) and not (fam == "bedroom" and re.search(r"bed ?room|interior", txt)):
        why.append("confusion guard")
    if ((p.get("quality") or {}).get("people") or 0) > 0.2 or (p.get("people_clip") or 0) > 0.2:
        why.append("person in the picture")
    if (p.get("detail_clip") or 0) > 0.6:
        why.append("close-up detail, not a room")
    if (p.get("odd_clip") or 0) > 0.1:
        why.append("unusual photo")
    if (p.get("not_room") or 0) > th["not_room"]:
        why.append("may not be a home")
    return not why, why


def _img(p):
    from PIL import Image
    try:
        if p.get("asset_id"):
            from storage import get_object
            a = db.assets.find_one({"id": p["asset_id"]}, {"variants": 1})
            data = get_object(a["variants"]["card"]["path"])[0]
        else:
            import requests
            data = requests.get((p.get("display") or {}).get("thumb"), timeout=20).content
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:  # noqa: BLE001
        return None


def classify(limit=5000):
    """Second model over every kept / reviewed picture without a SigLIP opinion (stored copies or transient Unsplash thumbnails; nothing new is stored)."""
    import pictures_clip as C
    q = {"status": {"$in": ["Candidate", "Approved", "Pre-approved"]}, "siglip": {"$exists": False}, "test_only": {"$ne": True}}
    docs = list(db.pictures.find(q, {"id": 1, "asset_id": 1, "display": 1}).limit(limit))
    n = 0
    for i in range(0, len(docs), 24):
        part = docs[i:i + 24]
        with ThreadPoolExecutor(8) as ex:
            imgs = list(ex.map(_img, part))
        ok = [(d, im) for d, im in zip(part, imgs) if im is not None]
        if not ok:
            continue
        for (d, _), r in zip(ok, C.rooms_siglip([im for _, im in ok])):
            db.pictures.update_one({"id": d["id"]}, {"$set": {"siglip": r}})
            n += 1
    return n


def calibrate():
    """Precision of the agreement rule on the human-reviewed pictures (db.picture_reviews), for a few threshold sets."""
    rows = [r for rv in db.picture_reviews.find({"id": {"$in": ["q433_sample1", "q433_sample2"]}}) for r in rv["rows"]]
    truth = {r["id"]: (None if r["not_home"] else r["truth"]) for r in rows}
    docs = {d["id"]: d for d in db.pictures.find({"id": {"$in": list(truth)}}, {"_id": 0, "emb": 0})}
    out = []
    for conf in (0.85, 0.9, 0.95):
        for margin in (0.3, 0.5, 0.7):
            th = {**DEFAULT, "conf": conf, "margin": margin}
            sel = []
            for pid, t in truth.items():
                d = docs.get(pid)
                if d:
                    d = {**d, "room_set_by": None}
                    if decide(d, th)[0]:
                        sel.append(FAMILY.get(t) == fam_pick(d)[0])
            out.append({"conf": conf, "margin": margin, "auto": len(sel), "wrong": sel.count(False), "precision": round(sel.count(True) / len(sel), 3) if sel else None})
    return {"reviewed": len(truth), "grid": out}


def recheck(th=DEFAULT):
    """Demote earlier auto-approvals that fail a tightened rule (back to the queue as Unsure)."""
    n = 0
    for d in db.pictures.find({"status": "Pre-approved", "auto_approved": True, "test_only": {"$ne": True}}, {"_id": 0, "emb": 0}):
        ok, why = decide(d, th)
        if not ok:
            db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Candidate", "auto_approved": False, "unsure": True, "unsure_reasons": why, "decided_by": None}})
            n += 1
    return n


PEOPLE = [["a photo of people in a room", "a person standing in a kitchen", "a family sitting together", "a child in bed", "a hand holding something"],
          ["an empty interior with no people", "a furnished room with nobody in it", "an interior design photograph without people"]]
DETAIL = [["a close-up detail photo of bedding, pillows or a single object", "a close-up of a sink, tap or shower head", "a product photo of a faucet", "a still life detail shot"],
          ["a wide photo of a whole furnished room", "an interior photograph showing the entire room", "a wide angle photo of a home interior"]]
ODD = [["a surreal photo with an animal in a living room", "a photo manipulation", "a christmas decorated room", "a hotel room with two beds", "a public laundromat with many washing machines",
        "a shop, office or restaurant interior"], ["a normal everyday home interior photograph"]]


DATED = [["a contemporary apartment interior photograph", "a modern Indian apartment with clean lines and good light", "a recently designed minimalist home interior"],
         ["a dated traditional ornate interior with cherry wood cabinets", "an old-fashioned American country bedroom with floral bedding", "the exterior of a house",
          "a vintage 1990s kitchen with dark wood cabinets", "an old hotel room"]]
BED = [["a small compact bedroom with a single or double bed against the wall"], ["a standard double bedroom with space around the bed"],
       ["a large spacious master bedroom with a seating area"]]


def extras(force=False):
    """People / close-up / odd-photo probabilities from the stored OpenCLIP embedding (no image download, local model)."""
    import numpy as np
    import pictures_clip as C
    q = {"emb": {"$exists": True}, **({} if force else {"people_clip": {"$exists": False}})}
    docs = list(db.pictures.find(q, {"id": 1, "emb": 1}))
    if not docs:
        return 0
    E = np.stack([np.frombuffer(d["emb"], np.float16).astype(np.float32) for d in docs])
    out = {k: C._soft(100 * E @ C._group(g).T)[:, 0] for k, g in (("people_clip", PEOPLE), ("detail_clip", DETAIL), ("odd_clip", ODD))}
    out["dated_clip"] = C._soft(100 * E @ C._group(DATED).T)[:, 1]  # ID3 REQ-690: probability the picture looks dated / ornate / exterior
    bed = C._soft(100 * E @ C._group(BED).T)  # ID2.14 bedroom size class (compact / standard / large)
    for i, d in enumerate(docs):
        db.pictures.update_one({"id": d["id"]}, {"$set": {**{k: round(float(v[i]), 3) for k, v in out.items()}, "bed_size": ["compact", "standard", "large"][int(bed[i].argmax())]}})
    return len(docs)


def record_audit(name, ids, wrong_ids):
    """Store a staff contact-sheet audit of auto-approved pictures; wrong ones go back to the queue."""
    now = datetime.now(timezone.utc).isoformat()
    db.picture_reviews.update_one({"id": name}, {"$set": {"id": name, "n": len(ids), "wrong": len(wrong_ids), "ids": ids, "wrong_ids": wrong_ids, "at": now}}, upsert=True)
    db.pictures.update_many({"id": {"$in": wrong_ids}}, {"$set": {"status": "Candidate", "auto_approved": False, "unsure": True, "unsure_reasons": ["audit: wrong room"], "decided_by": None}})


def dedupe():
    """Near-duplicate guard (pHash ≤ 6 bits) across Approved + Pre-approved: the person-approved / better-ranked one stays, the other is rejected as a duplicate."""
    docs = list(db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}, "phash": {"$exists": True}}, {"id": 1, "phash": 1, "status": 1, "rank": 1}))
    docs.sort(key=lambda d: (d["status"] != "Approved", d.get("rank") or 99))  # person-approved first, then lower rank = better
    kept, n = [], 0
    for d in docs:
        h = int(d["phash"], 16)
        orig = next((k for k in kept if bin(k[1] ^ h).count("1") <= 6), None)
        if orig and d["status"] != "Approved":  # never auto-reject a person's approval
            db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Rejected", "reject_reasons": ["duplicate"], "dup_of": orig[0], "auto_approved": False}})
            n += 1
        else:
            kept.append((d["id"], h))
    return n


def apply(th=DEFAULT):
    now = datetime.now(timezone.utc).isoformat()
    auto = unsure = 0
    for d in db.pictures.find({"status": "Candidate", "test_only": {"$ne": True}}, {"_id": 0, "emb": 0}):
        ok, why = decide(d, th)
        if ok:
            import random
            fam, cls, pf, _ = fam_pick(d)
            db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Pre-approved", "auto_approved": True, "decided_by": "Auto-approved by studio", "decided_at": now,
                                                              "room_class": cls, "room_conf": pf, "room_family": fam,
                                                              "auto_rule": "v2", "ping_pending": d["source"] == "unsplash", "unsure": False, "sample_review": random.random() < 0.1}})
            auto += 1
        else:
            db.pictures.update_one({"id": d["id"]}, {"$set": {"unsure": True, "unsure_reasons": why}})
            unsure += 1
    return {"auto_approved": auto, "unsure": unsure, "duplicates_removed": dedupe()}


if __name__ == "__main__":
    print({"classify": classify, "calibrate": calibrate, "apply": apply, "recheck": recheck, "dedupe": dedupe, "extras": extras}[sys.argv[1]]())

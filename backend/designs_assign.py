"""ID2 picture assignment (preview curation step, local models only, zero paid AI): style match (OpenCLIP text↔image) + palette distance → coherence;
one picture per room slot, hero never shared, a picture used by at most 3 designs, off-palette pictures never used (REQ-678–681).
Run: python designs_assign.py vv | assign | report"""
import os
import sys

import numpy as np
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
from pymongo import MongoClient  # noqa: E402

import pictures_quality as Q  # noqa: E402
from designs import live_check  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PAL_MAX = 0.11  # REQ-680: mean nearest-colour distance above this → not used for the design
MAX_USES = 2  # ID3 REQ-689 (was 3)
DATED_MAX = 0.5  # REQ-690
HERITAGE = r"heritage|haveli|mughal|durbar|palace|carved|rosewood|chettinad|brocade|jharokha|manor"
SOURCE_BONUS = {"vv_upload": 0.3, "vv": 0.25, "unsplash": 0.08}  # REQ-691 preference order
SLOT_OF = {"living": "living", "dining": "dining", "master_bedroom": "master_bedroom", "bedroom": "bedroom", "kids": "kids", "study": "study", "pooja": "pooja",
           "foyer": "foyer", "balcony": "balcony", "bath": "bath", "wardrobe_wall": "wardrobe_wall", "tv_wall": "tv_wall", "ceiling": "ceiling",
           **{k: "kitchen" for k in ("kitchen_straight", "kitchen_l", "kitchen_u", "kitchen_parallel", "kitchen_island")}}
CAPTION = {"Living room": "living", "Master bedroom": "master_bedroom", "Dining": "dining", "Study": "study", "Bathroom": "bath", "Puja": "pooja"}
ORDER = ["living", "kitchen", "master_bedroom", "dining", "bedroom", "bath", "study", "wardrobe_wall", "foyer", "tv_wall", "kids", "balcony", "pooja", "ceiling"]
POOL_Q = {"status": {"$in": ["Approved", "Pre-approved"]}, "test_only": {"$ne": True}, "reported": {"$ne": True}, "source": {"$ne": "vault"}, "design_exclude": {"$exists": False}}
DETAIL = [["a close-up detail photo of bedding, pillows or a single object", "a close-up of a sink, tap or cushion", "a still life detail shot"],
          ["a wide photo of a whole furnished room", "an interior photograph showing the entire room", "a wide angle photo of a home interior"]]


def vv_pictures():
    """Register the VV-owned editorial room images of the 15 original designs as library pictures of their own design (AI label + VV credit)."""
    n = 0
    for st in db.indesign_styles.find({"order": {"$lte": 5}}, {"_id": 0, "id": 1, "editorial": 1}):
        b = db.boards.find_one({"code": st["editorial"]}, {"_id": 0, "images": 1, "palette": 1, "roles": 1}) or {}
        for im in b.get("images") or []:
            room = CAPTION.get(im.get("caption"))
            if im.get("kind") != "room" or not room or im.get("status") != "ready" or not im.get("asset_id"):
                continue
            pid = f"vv-{im['asset_id'][:12]}"
            if db.pictures.find_one({"id": pid}, {"_id": 1}):
                continue
            a = db.assets.find_one({"id": im["asset_id"]}, {"_id": 0, "width": 1, "height": 1}) or {}
            db.pictures.insert_one({"id": pid, "source": "vv", "source_id": im["asset_id"], "asset_id": im["asset_id"], "status": "Approved", "room_class": room, "room_conf": 1.0,
                                    "title": f"{im.get('caption')} — VV Interio concept", "width": a.get("width") or im.get("w"), "height": a.get("height") or im.get("h"),
                                    "credit": {"name": "VV Interio", "text": "Concept imagery: VV Interio (AI)"}, "licence": {"code": "vv", "label": "VV Interio owned"},
                                    "ai_label": "AI concept — VV Interio", "design_only": [st["id"]], "decided_by": "ID2 import", "rank": 0,
                                    "palette": [{"hex": r["hex"], "name": r.get("name"), "share": 0.2} for r in (b.get("roles") or []) if r.get("hex")][:5]})
            n += 1
    return n


def prompt(d):
    lvl = {"minimal": "minimalist", "modern": "modern", "royal": "luxury"}[d["theme"]]
    cols = ", ".join(p["name"] for p in (d.get("palette_named") or [])[:4])
    return [f"a {lvl} {', '.join(d.get('mood_words', [])[:3])} interior with {', '.join(d.get('materials', [])[:3])}, colours {cols}",
            f"a {(d.get('keywords') or [d['name']])[0]} in {d['name'].lower()} style", f"{d['name']} {lvl} interior, {', '.join(d.get('signature', [])[:2])}"]


def _score(ds, pics):
    """Coherence (style z-score + palette) and the hard filters (palette, style, close-up, dated unless heritage, per-design excludes, VV own design only)."""
    import re

    import pictures_clip as C
    T = C._group([prompt(d) for d in ds])
    E = np.array([np.frombuffer(p["emb"], np.float16).astype(np.float32) if p.get("emb") else np.zeros(T.shape[1]) for p in pics], float)
    S = E @ T.T
    Z = (S - S.mean(1, keepdims=True)) / (S.std(1, keepdims=True) + 1e-6)
    P = np.array([[Q.palette_distance(p["palette"], d["palette"]) or 1 for d in ds] for p in pics])
    COH = 0.6 / (1 + np.exp(-Z)) + 0.4 * (1 - np.minimum(1, P / PAL_MAX))
    det = C._soft(100 * E @ C._group(DETAIL).T)[:, 0]  # probability the picture is a close-up detail, not a room
    det[[i for i, p in enumerate(pics) if p["source"] == "vv"]] = 0  # VV concept room images are whole-room shots (no embedding stored)
    COH = COH - 0.35 * det[:, None]
    ok = (P <= PAL_MAX) & (Z > 0) & (det[:, None] < 0.6)
    heritage = np.array([bool(re.search(HERITAGE, " ".join([d["name"], *(d.get("mood_words") or []), *(d.get("materials") or []), *(d.get("story") or [])[:1]]).lower())) for d in ds])
    dated = np.array([(p.get("dated_clip") or 0) > DATED_MAX for p in pics])
    ok &= ~(dated[:, None] & ~heritage[None, :])  # dated pictures only for heritage briefs
    COH = COH + np.array([SOURCE_BONUS.get(p["source"], 0) for p in pics])[:, None]
    ai = {p["id"]: i for i, p in enumerate(pics)}
    for j, d in enumerate(ds):
        for x in d.get("exclude") or []:
            if x in ai:
                ok[ai[x], j] = False
    for i, p in enumerate(pics):
        if p["source"] == "vv":  # VV-owned pictures: only their own design, always first
            for j, d in enumerate(ds):
                ok[i, j] = d["id"] in p["design_only"]
                COH[i, j] = 1.0 if ok[i, j] else 0
    return COH, ok, det


PIC_PROJ = {"_id": 0, "id": 1, "emb": 1, "palette": 1, "room_class": 1, "source": 1, "design_only": 1, "rank": 1, "asset_id": 1, "dated_clip": 1, "bed_size": 1}


def save(ds, pics, ai, COH, rooms, which):
    out = {"Live": 0, "Draft": 0}
    for j in which:
        d = ds[j]
        r = rooms[d["id"]]
        status, miss = live_check(r)
        pid_list = [x for v in r.values() for x in v]
        scores = {x: round(float(COH[ai[x], j]), 3) for x in pid_list if x in ai}
        card = [r[s][0] for s in ["living", "kitchen", "master_bedroom", "bedroom", "dining", "bath", "study", "wardrobe_wall", "foyer", "tv_wall", "kids", "balcony", "pooja", "ceiling"] if r.get(s)][:6]
        db.indesign_styles.update_one({"id": d["id"]}, {"$set": {"rooms": r, "scores": scores, "hero": (r.get("living") or [None])[0], "card_set": card, "status": status,
                                                                  "missing": miss, "coherence": round(float(np.mean(list(scores.values()))), 3) if scores else None,
                                                                  "kitchen_shape": next((pics[ai[x]]["room_class"] for x in r.get("kitchen", []) if x in ai), None)}})
        out[status] += 1
    return out


def refill(snapshot=None):
    """Fill only the Draft designs' empty room slots from the current pool (same filters + sharing rules as assign); Live designs keep their pictures.
    Optional snapshot (json of {id: {rooms}}) restores every design's rooms first."""
    import json
    ds = list(db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0}).sort([("theme", 1), ("order", 1)]))
    if snapshot:
        snap = json.load(open(snapshot))
        for d in ds:
            d["rooms"] = snap[d["id"]]["rooms"]
    pics = [p for p in db.pictures.find(POOL_Q, PIC_PROJ) if p.get("room_class") in SLOT_OF and p.get("palette")]
    ai = {p["id"]: i for i, p in enumerate(pics)}
    COH, ok, det = _score(ds, pics)
    rooms = {d["id"]: {k: [x for x in v if x in ai] for k, v in (d.get("rooms") or {}).items()} for d in ds}
    rooms = {k: {s: v for s, v in r.items() if v} for k, r in rooms.items()}
    uses, users, share = {}, {}, {}
    for j, d in enumerate(ds):
        for x in {x for v in rooms[d["id"]].values() for x in v}:
            for k in users.get(x, []):
                share[(min(j, k), max(j, k))] = share.get((min(j, k), max(j, k)), 0) + 1
            users.setdefault(x, []).append(j)
            uses[x] = uses.get(x, 0) + 1
    hero_of = {r["living"][0] for r in rooms.values() if r.get("living")}
    todo = [j for j, d in enumerate(ds) if live_check(rooms[d["id"]])[0] == "Draft"]
    for j in todo:
        d = ds[j]
        for slot in ORDER:
            if rooms[d["id"]].get(slot):
                continue
            cls = [k for k, v in SLOT_OF.items() if v == slot] if slot not in ("master_bedroom", "bedroom") else ["master_bedroom", "bedroom"]
            taken = {x for v in rooms[d["id"]].values() for x in v}
            best = sorted((i for i, p in enumerate(pics) if p["room_class"] in cls and ok[i, j] and p["id"] not in taken and uses.get(p["id"], 0) < MAX_USES
                           and all(share.get((min(j, k), max(j, k)), 0) < 1 for k in users.get(p["id"], []) if ds[k]["theme"] == d["theme"])
                           and not (slot == "living" and (p["id"] in hero_of or det[i] > 0.3))), key=lambda i: -COH[i, j])
            if best:
                x = pics[best[0]]["id"]
                rooms[d["id"]][slot] = [x]
                for k in users.get(x, []):
                    share[(min(j, k), max(j, k))] = share.get((min(j, k), max(j, k)), 0) + 1
                users.setdefault(x, []).append(j)
                uses[x] = uses.get(x, 0) + 1
    out = save(ds, pics, ai, COH, rooms, range(len(ds)) if snapshot else todo)
    return {**out, "refilled": {ds[j]["code"]: live_check(rooms[ds[j]["id"]]) for j in todo}, "max_uses": max(uses.values(), default=0)}


def assign():
    ds = list(db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0}).sort([("theme", 1), ("order", 1)]))
    pics = [p for p in db.pictures.find(POOL_Q, PIC_PROJ) if p.get("room_class") in SLOT_OF and p.get("palette")]
    ai = {p["id"]: i for i, p in enumerate(pics)}
    COH, ok, det = _score(ds, pics)
    uses, hero_of, users, share = {}, set(), {}, {}

    def distinct_ok(pid, j):  # REQ-692: two designs of a level share at most 1 picture
        return all(share.get((min(j, k), max(j, k)), 0) < 1 for k in users.get(pid, []) if ds[k]["theme"] == ds[j]["theme"])

    def use(pid, j):
        for k in users.get(pid, []):
            share[(min(j, k), max(j, k))] = share.get((min(j, k), max(j, k)), 0) + 1
        users.setdefault(pid, []).append(j)
        uses[pid] = uses.get(pid, 0) + 1
    rooms = {d["id"]: {} for d in ds}
    for j, d in enumerate(ds):  # curator pins (curation pass): a person chose this picture for this design
        for x in d.get("pins") or []:
            if x in ai and uses.get(x, 0) < MAX_USES:
                slot = SLOT_OF[pics[ai[x]]["room_class"]]
                rooms[d["id"]].setdefault(slot, [x])
                use(x, j)
                ok[ai[x], j] = True
                COH[ai[x], j] = max(COH[ai[x], j], 0.75)
    for slot in ORDER:
        cls = [k for k, v in SLOT_OF.items() if v == slot] if slot not in ("master_bedroom", "bedroom") else ["master_bedroom", "bedroom"]
        idx = [i for i, p in enumerate(pics) if p["room_class"] in cls]
        order = sorted(range(len(ds)), key=lambda j: sum(ok[i, j] for i in idx))
        for j in order:
            if rooms[ds[j]["id"]].get(slot):
                continue
            taken = {x for v in rooms[ds[j]["id"]].values() for x in v}
            fit = {"master_bedroom": ("large",), "bedroom": ("standard", "compact"), "kids": ("compact", "standard")}.get(slot)  # ID2.14 size class
            best = sorted((i for i in idx if ok[i, j] and pics[i]["id"] not in taken and uses.get(pics[i]["id"], 0) < MAX_USES and distinct_ok(pics[i]["id"], j)
                           and not (slot == "living" and (pics[i]["id"] in hero_of or det[i] > 0.3))), key=lambda i: -(COH[i, j] + (0.05 if fit and pics[i].get("bed_size") in fit else 0)))
            if best:
                pid = pics[best[0]]["id"]
                rooms[ds[j]["id"]][slot] = [pid]
                use(pid, j)
                if slot == "living":
                    hero_of.add(pid)
    out = save(ds, pics, ai, COH, rooms, range(len(ds)))
    return {**out, "pictures_used": len(uses), "max_uses": max(uses.values(), default=0), "pool": len(pics)}


def report():
    import collections
    c = collections.Counter((d["theme"], d.get("status")) for d in db.indesign_styles.find({}, {"theme": 1, "status": 1}))
    miss = collections.Counter(m for d in db.indesign_styles.find({"status": "Draft"}, {"missing": 1}) for m in d.get("missing", []))
    return {"by_level": dict(c), "missing": miss.most_common()}



def suggest(code, slots, n=10):
    """Curation pass helper: best-fitting waiting candidates (Unsure) for a Draft design's missing rooms — a person approves them in the queue."""
    import pictures_clip as C
    d = db.indesign_styles.find_one({"code": code}, {"_id": 0})
    T = C._group([prompt(d)])
    cls = [k for k, v in SLOT_OF.items() if v in slots] + (["master_bedroom", "bedroom"] if "bedroom" in slots else [])
    rows = [p for p in db.pictures.find({"status": "Candidate", "room_class": {"$in": cls}, "emb": {"$exists": True}, "test_only": {"$ne": True}},
                                        {"_id": 0, "id": 1, "emb": 1, "palette": 1, "room_class": 1, "people_clip": 1, "odd_clip": 1, "detail_clip": 1}) if p.get("palette")]
    rows = [p for p in rows if (p.get("people_clip") or 0) <= 0.2 and (p.get("odd_clip") or 0) <= 0.1 and (p.get("detail_clip") or 0) <= 0.6]
    out = []
    for p in rows:
        pd = Q.palette_distance(p["palette"], d["palette"])
        if pd <= PAL_MAX:
            out.append((float(np.frombuffer(p["emb"], np.float16).astype(np.float32) @ T[0]), p["id"], p["room_class"]))
    return sorted(out, reverse=True)[:n]


POSTER_REUSE = 2
WET = [["a bathroom with a toilet, shower, bathtub or washbasin", "a washroom with tiles and a WC"],
       ["a living room with a sofa", "a bedroom with a bed", "a kitchen with cabinets", "a dining room with a table", "a study with a desk", "an entrance foyer"]]


def poster_stores(only=None):
    """Poster gap fix: design posters are baked files, so Unsplash (hotlink-only) can never fill them. Each design board gets a pool of stored copies
    (Pixabay / Openverse / Wikimedia / VV) that pass the same palette + style + contemporary filters as the design's pictures; its own stored pictures first.
    Stored on the board as poster_stored (production needs no model)."""
    ds = list(db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0}).sort([("theme", 1), ("order", 1)]))  # all 72: same z-scores as assign()
    pics = [p for p in db.pictures.find({**POOL_Q, "asset_id": {"$exists": True}, "source": {"$nin": ["unsplash", "pexels", "vault", "vv"]}}, PIC_PROJ)
            if p.get("room_class") in SLOT_OF and p.get("palette") and SLOT_OF[p["room_class"]] not in ("bath", "ceiling", "balcony", "pooja")]
    COH, ok, det = _score(ds, pics)
    import pictures_clip as C
    E = np.array([np.frombuffer(p["emb"], np.float16).astype(np.float32) if p.get("emb") else np.zeros(512) for p in pics], float)
    wet = C._soft(100 * E @ C._group(WET).T)[:, 0]  # bathroom / toilet shots mis-filed as rooms never go on a poster
    out, taken = {}, {}
    for d in ds:  # a design's own stored pictures count first, so the pool never repeats them beyond the cap
        for x in {x for v in (d.get("rooms") or {}).values() for x in v}:
            taken[(d["theme"], x)] = taken.get((d["theme"], x), 0) + (d["order"] >= 6)
        if only and d["order"] >= 6 and d["code"] not in only:  # boards not refreshed keep their pool, which still counts towards the reuse cap
            own = {x for v in (d.get("rooms") or {}).values() for x in v}
            for x in (db.boards.find_one({"type": "design", "design_id": d["id"]}, {"poster_stored": 1}) or {}).get("poster_stored") or []:
                if x not in own:
                    taken[(d["theme"], x)] = taken.get((d["theme"], x), 0) + 1
    for j, d in enumerate(ds):
        if d["order"] < 6:  # the 15 originals keep their editorial boards (MB1 poster_pool)
            continue
        if only and d["code"] not in only:  # ID3: refresh only the listed boards (the others' pools were counted up front)
            continue
        own = {x for v in (d.get("rooms") or {}).values() for x in v}
        idx = sorted((i for i in range(len(pics)) if ok[i, j] and det[i] < 0.3 and wet[i] < 0.35), key=lambda i: -(COH[i, j] + (0.5 if pics[i]["id"] in own else 0)))
        ids = []
        for i in idx:  # variety: outside its own pictures, a stored copy appears in at most 2 posters of a level
            x = pics[i]["id"]
            if x in own or taken.get((d["theme"], x), 0) < POSTER_REUSE:
                ids.append(x)
                taken[(d["theme"], x)] = taken.get((d["theme"], x), 0) + (x not in own)  # own pictures were counted up front
            if len(ids) >= 12:
                break
        db.boards.update_one({"type": "design", "design_id": d["id"]}, {"$set": {"poster_stored": ids}})
        out[d["code"]] = len(ids)
    return out


def board_pools():
    """MB1 fix (ID2): editorial-board posters only use pictures that match the board's style (OpenCLIP z-score across all boards) and palette;
    stored on the board as poster_pool so production needs no model."""
    import pictures_clip as C
    bs = list(db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "name": 1, "mood_words": 1, "materials": 1, "roles": 1, "story": 1}))
    T = C._group([[f"a {b['name']} interior", f"{b['name']} style room with {', '.join((b.get('materials') or [])[:3])}",
                   f"a {', '.join((b.get('mood_words') or [])[:3])} {b['name']} home interior"] for b in bs])
    pics = [p for p in db.pictures.find({**POOL_Q, "emb": {"$exists": True}, "asset_id": {"$exists": True}},
                                        {"_id": 0, "id": 1, "emb": 1, "palette": 1, "detail_clip": 1, "people_clip": 1, "odd_clip": 1}) if p.get("palette")]
    E = np.stack([np.frombuffer(p["emb"], np.float16).astype(np.float32) for p in pics])
    S = E @ T.T
    Z = (S - S.mean(1, keepdims=True)) / (S.std(1, keepdims=True) + 1e-6)
    out = {}
    for j, b in enumerate(bs):
        hexes = [r["hex"] for r in (b.get("roles") or []) if isinstance(r, dict) and r.get("hex")]
        keep = [(float(Z[i, j]), p["id"]) for i, p in enumerate(pics) if Z[i, j] > 0.5 and (p.get("detail_clip") or 0) <= 0.6 and (p.get("people_clip") or 0) <= 0.2
                and (p.get("odd_clip") or 0) <= 0.1 and hexes and Q.palette_distance(p["palette"], hexes) <= PAL_MAX]
        ids = [x for _, x in sorted(keep, reverse=True)][:40]
        db.boards.update_one({"code": b["code"]}, {"$set": {"poster_pool": ids}})
        out[b["code"]] = len(ids)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "refill":
        print(refill(sys.argv[2] if len(sys.argv) > 2 else None))
        sys.exit()
    print({"vv": vv_pictures, "assign": assign, "report": report, "pools": board_pools, "poster_stores": poster_stores}[sys.argv[1]]())

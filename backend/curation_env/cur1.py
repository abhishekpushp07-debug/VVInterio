"""CUR1 CTO picture review — resumable steps (run with the curation env for steps that need the models; DB-only steps work in either env).
  snapshot  before-state (Live designs, heroes, frozen PDF hashes, AI log, status counts) → db.ops_evidence cur1_before (once)
  gates     every Candidate: clear gate fail → Rejected; two-model agreement + gates pass → Pre-approved "CTO review — local models"; rest → visual queue
  sheets    numbered contact sheets of the visual queue → /app/test_reports/cur1/sheet_NNN.jpg (+ .json index)
  decide    apply a builder decision file (sheet number → exceptions) → "CTO review — visual"
  report    after-state + diff
Progress is logged in db.cur1_log; every step is idempotent and only touches status "Candidate" pictures (plus new sourcing batches)."""
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pictures_auto as AU  # noqa: E402

db = AU.db
SHOWN = ["Approved", "Pre-approved"]
HERITAGE = {"kerala", "rajasthani", "chettinad", "indian-traditional", "indo-boho"}
OUT = "/app/test_reports/cur1"
LOCAL, VISUAL = "CTO review — local models", "CTO review — visual"


def now():
    return datetime.now(timezone.utc).isoformat()


def log(step, **kw):
    db.cur1_log.insert_one({"step": step, "at": now(), **kw})
    print(step, json.dumps(kw, default=str)[:1500], flush=True)


def counts():
    st = Counter(d["status"] for d in db.pictures.find({"test_only": {"$ne": True}}, {"status": 1}))
    shown = list(db.pictures.find({"status": {"$in": SHOWN}, "source": {"$ne": "vault"}}, {"room_class": 1, "room_family": 1, "style": 1, "style_tags": 1, "room_alt": 1}))
    rooms = Counter(d.get("room_family") or AU.FAMILY.get(d.get("room_class")) for d in shown)
    styles = Counter()
    for d in shown:
        for s in {d.get("style"), *(d.get("style_tags") or [])} & HERITAGE:
            styles[s] += 1
    return {"status": dict(st), "shown": len(shown), "rooms": dict(rooms), "heritage_styles": {s: styles.get(s, 0) for s in sorted(HERITAGE)}}


def frozen_pdfs():
    """Frozen Selection PDFs: projects.sels.<unit>.versions[] → ref → (path, sha256 recorded at freeze, bytes)."""
    out = {}
    for f in db.projects.find({"sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for u, s in (f.get("sels") or {}).items():
            for v in (s or {}).get("versions") or []:
                out[f"{f['id']}/{u}/{v['ref']}"] = [v.get("pdf_path"), v.get("pdf_hash"), v.get("bytes")]
    return out


def designs_state():
    return {d["id"]: {k: d.get(k) for k in ("status", "hero", "card_set", "rooms")}
            for d in db.indesign_styles.find({}, {"_id": 0, "id": 1, "status": 1, "hero": 1, "card_set": 1, "rooms": 1})}


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def snapshot():
    if db.ops_evidence.find_one({"id": "cur1_before"}):
        return log("snapshot", note="already taken")
    d, f = designs_state(), frozen_pdfs()
    s = {"id": "cur1_before", "at": now(), "counts": counts(), "designs": d, "designs_hash": h(d), "frozen_pdfs": f, "frozen_hash": h(f),
         "live": sum(1 for x in d.values() if x["status"] == "Live"), "ai_calls": db.ai_calls.count_documents({})}
    db.ops_evidence.insert_one(s)
    log("snapshot", live=s["live"], designs_hash=s["designs_hash"], frozen=len(f), frozen_hash=s["frozen_hash"], ai_calls=s["ai_calls"], counts=s["counts"])


def gate_fail(p):
    """Clear gate failures (REQ-720) → reason, else None."""
    txt = AU.meta_text(p)
    q = p.get("quality") or {}
    if not p.get("licence") or not p.get("credit"):
        return "no licence or credit"
    if max(q.get("people") or 0, p.get("people_clip") or 0) > 0.6:
        return "people as main subject"
    if (p.get("detail_clip") or 0) > 0.85:
        return "close-up detail, not a room"
    if (p.get("not_room") or 0) > 0.5 or (p.get("siglip") or {}).get("not_room", 0) > 0.5:
        return "not a home interior"
    if re.search(AU.COMMERCIAL, txt) and (p.get("not_room") or 0) > 0.1:
        return "commercial interior"
    if re.search(r"illustration|\bicon\b|vector|clipart|clip art|drawing|cartoon|render(ing)? of a floor plan|black and white photograph", txt):
        return "not a photograph of a finished room"
    if (p.get("dated_clip") or 0) > 0.5 and p.get("query_style") not in HERITAGE:
        return "dated / ornate-traditional or house exterior (no heritage brief)"
    return None


def local_ok(p):
    fam, cls, pf, margin = AU.fam_pick(p)
    s = p.get("siglip") or {}
    g = AU.GUARD.get(fam, {})
    agree = AU.FAMILY.get(s.get("room")) == fam and s.get("p", 0) >= 0.6 and pf >= max(0.85, g.get("conf", 0) - 0.05) and margin >= 0.4
    soft = (max((p.get("quality") or {}).get("people") or 0, p.get("people_clip") or 0) > 0.2 or (p.get("detail_clip") or 0) > 0.6
            or (p.get("odd_clip") or 0) > 0.1 or (p.get("not_room") or 0) > 0.1 or (p.get("dated_clip") or 0) > 0.3 or re.search(AU.COMMERCIAL, AU.meta_text(p)))
    return (agree and not soft), fam, cls, pf


def shown_hashes():
    return [(d["id"], int(d["phash"], 16)) for d in db.pictures.find({"status": {"$in": SHOWN}, "phash": {"$exists": True}}, {"id": 1, "phash": 1})]


def near_dup(p, kept):
    if not p.get("phash"):
        return None
    x = int(p["phash"], 16)
    return next((i for i, k in kept if bin(k ^ x).count("1") <= 6), None)


def tile_img(p):
    from PIL import Image
    im = AU._img(p)
    return im.convert("RGB") if im is not None else Image.new("RGB", (256, 192), (230, 225, 215))


def sheet(rows, path, title, cols=6, tw=256, th=192):
    """rows = [(picture doc, label)] → numbered contact sheet (#n top-left, label bottom) + json index {n: id}."""
    from concurrent.futures import ThreadPoolExecutor

    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=15) if hasattr(ImageFont, "load_default") else None
    n = len(rows)
    rws = (n + cols - 1) // cols
    W, H = cols * tw, rws * (th + 4) + 30
    S = Image.new("RGB", (W, H), (250, 248, 244))
    d = ImageDraw.Draw(S)
    d.text((6, 6), title, fill=(20, 20, 20), font=font)
    with ThreadPoolExecutor(8) as ex:
        imgs = list(ex.map(tile_img, [p for p, _ in rows]))
    for i, ((p, label), im) in enumerate(zip(rows, imgs)):
        im = im.copy()
        im.thumbnail((tw - 4, th - 4))
        x, y = (i % cols) * tw, 30 + (i // cols) * (th + 4)
        S.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        d.rectangle([x + 2, y + 2, x + 34, y + 20], fill=(20, 20, 20))
        d.text((x + 5, y + 3), str(i + 1), fill=(255, 255, 255), font=font)
        d.rectangle([x + 2, y + th - 20, x + tw - 4, y + th - 2], fill=(255, 255, 255))
        d.text((x + 5, y + th - 19), label[:34], fill=(20, 20, 20), font=font)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    S.save(path, quality=72)
    json.dump({str(i + 1): p["id"] for i, (p, _) in enumerate(rows)}, open(path.rsplit(".", 1)[0] + ".json", "w"))
    return path


def label(p):
    fam = AU.fam_pick(p)[0]
    b = AU.FAMILY.get((p.get("siglip") or {}).get("room"))
    return f"{fam}" + ("" if b == fam else f" / B:{b}")


def sample_rejects(k=8):
    import random
    random.seed(7)
    kept = shown_hashes()
    by = {}
    for p in db.pictures.find({"status": "Candidate", "test_only": {"$ne": True}, "cur1": {"$exists": False}}, {"_id": 0, "emb": 0}):
        why = "near-dup" if near_dup(p, kept) else gate_fail(p)
        if why:
            by.setdefault(why, []).append(p)
    rows = [(p, w[:20] + " | " + label(p)) for w, ps in sorted(by.items()) for p in random.sample(ps, min(k, len(ps)))]
    print(sheet(rows, f"{OUT}/gate_sample.jpg", "CUR1 gate-reject sample (reason | model A room)"))


def make_sheets(per=48):
    """Numbered sheets of the visual queue, grouped by model A's room (resumable: pictures keep their sheet number)."""
    docs = list(db.pictures.find({"status": "Candidate", "cur1": "visual", "cur1_sheet": {"$exists": False}}, {"_id": 0, "emb": 0}))
    docs.sort(key=lambda p: (AU.fam_pick(p)[0] or "", p["id"]))
    last = max([x.get("cur1_sheet", 0) for x in db.pictures.find({"cur1_sheet": {"$exists": True}}, {"cur1_sheet": 1})] or [0])
    made = []
    for i in range(0, len(docs), per):
        n = last + 1 + i // per
        part = docs[i:i + per]
        sheet([(p, label(p)) for p in part], f"{OUT}/sheet_{n:03d}.jpg", f"CUR1 visual sheet {n} — label = model A room / B: SigLIP if different")
        db.pictures.update_many({"id": {"$in": [p["id"] for p in part]}}, {"$set": {"cur1_sheet": n}})
        made.append(n)
    log("sheets", made=made, pictures=len(docs))


def best_class(p, fam):
    alt = [a for a in (p.get("room_alt") or []) if AU.FAMILY.get(a["id"]) == fam]
    if alt:
        return max(alt, key=lambda a: a["p"])["id"]
    return next(k for k, v in AU.FAMILY.items() if v == fam)


def decide_sheet(n, reject=None, room=None, default="approve", default_reason="room and style confirmed visually", style=None):
    """Builder decision for sheet n: every tile gets `default`; `reject` = {tile: reason}; `room` = {tile: room family} (approve with the corrected room)."""
    idx = json.load(open(f"{OUT}/sheet_{n:03d}.json"))
    reject, room = {str(k): v for k, v in (reject or {}).items()}, {str(k): v for k, v in (room or {}).items()}
    style = {str(k): v for k, v in (style or {}).items()}
    kept = shown_hashes()
    out = Counter()
    for t, pid in idx.items():
        p = db.pictures.find_one({"id": pid, "status": "Candidate"}, {"_id": 0, "emb": 0})
        if not p:
            continue
        why = reject.get(t) or (None if default == "approve" or t in room else default_reason)
        if not why and near_dup(p, kept):
            why = "near-duplicate of a shown picture"
        if why:
            db.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected", "reject_reasons": [why], "decided_by": VISUAL, "decided_at": now(), "cur1": "visual-rejected", "unsure": False}})
            out["rejected"] += 1
            continue
        fam = room.get(t) or AU.fam_pick(p)[0]
        if not p.get("licence") or not p.get("credit"):
            out["skipped: no licence"] += 1
            continue
        db.pictures.update_one({"id": pid}, {"$set": {"status": "Pre-approved", "auto_approved": False, "decided_by": VISUAL, "decided_at": now(), "room_class": best_class(p, fam),
                                                      "room_family": fam, "room_set_by": VISUAL if t in room else None, "ping_pending": p["source"] == "unsplash", "unsure": False,
                                                      "cur1": "visual-approved", "decision_reason": f"visual: {fam}" + (" (room corrected)" if t in room else "") + f", style {p.get('style')}"}})
        if t in style:  # builder confirmed the heritage style visually
            db.pictures.update_one({"id": pid}, {"$set": {"style": style[t], "style_set_by": VISUAL, "decision_reason": f"visual: {fam}, style {style[t]} (confirmed)"},
                                                 "$addToSet": {"style_tags": style[t]}})
        if p.get("phash"):
            kept.append((pid, int(p["phash"], 16)))
        out["approved"] += 1
    log("decide", sheet=n, **out)


def precision_sheets(k=150, seed=713):
    import random
    r1 = set((db.ops_evidence.find_one({"id": "cur1_precision_r1"}) or {}).get("sample") or [])
    ids = sorted(d["id"] for d in db.pictures.find({"cur1": {"$in": ["local", "local-reviewed", "visual-approved"]}, "status": "Pre-approved"}, {"id": 1}) if d["id"] not in r1)
    random.seed(seed)
    pick = random.sample(ids, min(k, len(ids)))
    docs = {d["id"]: d for d in db.pictures.find({"id": {"$in": pick}}, {"_id": 0, "emb": 0})}
    for i in range(0, len(pick), 48):
        part = [docs[x] for x in pick[i:i + 48]]
        sheet([(p, f"{p.get('room_family')} | {p.get('style')}") for p in part], f"{OUT}/precision_{i // 48 + 1}.jpg",
              f"CUR1 precision sample {i // 48 + 1} — label = approved room | style ({len(pick)} random of {len(ids)} newly Pre-approved)")
    db.ops_evidence.update_one({"id": "cur1_precision"}, {"$set": {"id": "cur1_precision", "population": len(ids), "sample": pick, "at": now()}}, upsert=True)
    log("precision_sheets", population=len(ids), sample=len(pick))


def precision_record(wrong):
    """wrong = {"<sheet>-<tile>": reason}; wrong ones are rejected with the audit reason."""
    ev = db.ops_evidence.find_one({"id": "cur1_precision"})
    ids = [json.load(open(f"{OUT}/precision_{k.split('-')[0]}.json"))[k.split("-")[1]] for k in wrong]
    for pid, why in zip(ids, wrong.values()):
        db.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected", "reject_reasons": ["precision audit: " + why], "decided_by": VISUAL, "cur1": "audit-rejected"}})
    rate = round(100 * len(ids) / len(ev["sample"]), 2)
    db.ops_evidence.update_one({"id": "cur1_precision"}, {"$set": {"wrong": dict(zip(ids, wrong.values())), "wrong_pct": rate}})
    log("precision", sample=len(ev["sample"]), wrong=len(ids), wrong_pct=rate)


def local_review_sheets(per=48):
    """Precision audit failed for the local-model rule → every local approval goes through visual review too (sheets L01..)."""
    docs = sorted(db.pictures.find({"cur1": "local", "status": "Pre-approved"}, {"_id": 0, "emb": 0}), key=lambda p: (p.get("room_family") or "", p["id"]))
    for i in range(0, len(docs), per):
        part = docs[i:i + per]
        sheet([(p, f"{p.get('room_family')} | {p.get('style')}") for p in part], f"{OUT}/local_{i // per + 1:02d}.jpg",
              f"CUR1 local-model approvals, visual re-check {i // per + 1} — label = room | style")
    log("local_review_sheets", pictures=len(docs), sheets=(len(docs) + per - 1) // per)


def local_review(n, reject=None, room=None):
    idx = json.load(open(f"{OUT}/local_{n:02d}.json"))
    reject, room = {str(k): v for k, v in (reject or {}).items()}, {str(k): v for k, v in (room or {}).items()}
    out = Counter()
    for t, pid in idx.items():
        p = db.pictures.find_one({"id": pid, "cur1": "local", "status": "Pre-approved"}, {"_id": 0, "emb": 0})
        if not p:
            continue
        if t in reject:
            db.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected", "reject_reasons": [reject[t]], "decided_by": VISUAL, "decided_at": now(), "cur1": "local-review-rejected",
                                                          "auto_approved": False}})
            out["rejected"] += 1
            continue
        st = {"decided_by": VISUAL, "decided_at": now(), "cur1": "local-reviewed", "decision_reason": "OpenCLIP + SigLIP agree; confirmed visually"}
        if t in room:
            st.update({"room_family": room[t], "room_class": best_class(p, room[t]), "room_set_by": VISUAL, "decision_reason": f"room corrected visually to {room[t]}"})
        db.pictures.update_one({"id": pid}, {"$set": st})
        out["kept"] += 1
    log("local_review", sheet=n, **out)


def rules_check():
    """REQ-723: hero used by one design only; ≤2 designs per picture; two designs of a level share ≤1 picture."""
    ds = list(db.indesign_styles.find({"status": "Live"}, {"_id": 0, "id": 1, "theme": 1, "hero": 1, "rooms": 1}))
    heroes = Counter(d.get("hero") for d in ds if d.get("hero"))
    users = {}
    for d in ds:
        for pid in {p for v in (d.get("rooms") or {}).values() for p in (v or [])}:
            users.setdefault(pid, []).append(d)
    pair = Counter()
    for pid, us in users.items():
        for i, a in enumerate(us):
            for b in us[i + 1:]:
                if a["theme"] == b["theme"]:
                    pair[tuple(sorted((a["id"], b["id"])))] += 1
    return {"hero_shared": sum(1 for n in heroes.values() if n > 1), "pictures_in_3plus_designs": sum(1 for us in users.values() if len(us) > 2),
            "same_level_pairs_sharing_2plus": sum(1 for n in pair.values() if n > 1), "design_pictures": len(users)}


def report():
    from storage import get_object
    b = db.ops_evidence.find_one({"id": "cur1_before"})
    d, f = designs_state(), frozen_pdfs()
    used = {p for x in d.values() for v in (x.get("rooms") or {}).values() for p in (v or [])} | {x["hero"] for x in d.values() if x.get("hero")}
    shown = {"status": {"$in": SHOWN}, "source": {"$ne": "vault"}}
    bytes_ok = 0
    for k, (path, hsh, _) in f.items():
        if path and hsh and hashlib.sha256(get_object(path)[0]).hexdigest() == hsh:
            bytes_ok += 1
    r = {"id": "cur1_after", "at": now(), "counts_before": b["counts"], "counts_after": counts(),
         "designs_changed": sorted(k for k in d if d[k] != b["designs"].get(k)), "live_before": b["live"], "live_after": sum(1 for x in d.values() if x["status"] == "Live"),
         "design_pictures_not_shown": db.pictures.count_documents({"id": {"$in": list(used)}, "status": {"$nin": SHOWN}}),
         "frozen_pdfs": len(f), "frozen_meta_unchanged": f == b["frozen_pdfs"], "frozen_bytes_match_hash": bytes_ok,
         "rights_missing": db.pictures.count_documents({**shown, "$or": [{"licence": {"$in": [None, ""]}}, {"credit": {"$in": [None, ""]}}]}),
         "unsplash_with_stored_bytes": db.pictures.count_documents({**shown, "source": "unsplash", "asset_id": {"$exists": True}}),
         "stored_copy_sources_without_asset": db.pictures.count_documents({**shown, "source": {"$in": ["pixabay", "openverse", "wikimedia"]}, "asset_id": {"$exists": False}}),
         "ai_calls_before": b["ai_calls"], "ai_calls_after": db.ai_calls.count_documents({}),
         "ai_calls_since_snapshot": list(db.ai_calls.find({"at": {"$gte": b["at"]}}, {"_id": 0, "kind": 1, "ok": 1, "ms": 1, "at": 1})),
         "rules": rules_check(), "decided_by": dict(Counter(x.get("decided_by") for x in db.pictures.find({"cur1": {"$exists": True}}, {"decided_by": 1}))),
         "cur1_paths": dict(Counter(x.get("cur1") for x in db.pictures.find({"cur1": {"$exists": True}}, {"cur1": 1})))}
    db.ops_evidence.replace_one({"id": "cur1_after"}, r, upsert=True)
    print(json.dumps({k: v for k, v in r.items() if k != "_id"}, indent=1, default=str))


def gates(query=None, dry=False):
    q = {"status": "Candidate", "test_only": {"$ne": True}, "cur1": {"$exists": False}, **(query or {})}
    kept = shown_hashes()
    out = Counter()
    for p in db.pictures.find(q, {"_id": 0, "emb": 0}):
        dup = near_dup(p, kept)
        why = "near-duplicate of a shown picture" if dup else gate_fail(p)
        if why:
            out["rejected: " + why] += 1
            if not dry:
                db.pictures.update_one({"id": p["id"]}, {"$set": {"status": "Rejected", "reject_reasons": [why], "dup_of": dup, "decided_by": LOCAL, "decided_at": now(),
                                                                  "cur1": "gate", "unsure": False, "auto_approved": False}})
            continue
        ok, fam, cls, pf = local_ok(p)
        if ok:
            out["pre-approved (two models agree)"] += 1
            if not dry:
                db.pictures.update_one({"id": p["id"]}, {"$set": {"status": "Pre-approved", "auto_approved": True, "decided_by": LOCAL, "decided_at": now(), "room_class": cls,
                                                                  "room_conf": pf, "room_family": fam, "auto_rule": "cur1", "ping_pending": p["source"] == "unsplash",
                                                                  "unsure": False, "cur1": "local", "decision_reason": "OpenCLIP + SigLIP agree; all gates pass"}})
                if p.get("phash"):
                    kept.append((p["id"], int(p["phash"], 16)))
        else:
            out["visual queue"] += 1
            if not dry:
                db.pictures.update_one({"id": p["id"]}, {"$set": {"cur1": "visual"}})
    log("gates" + (" (dry run)" if dry else ""), **{k: v for k, v in out.items()})
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "snapshot":
        snapshot()
    elif cmd == "gates":
        gates(dry="--dry" in sys.argv)
    elif cmd == "counts":
        print(json.dumps(counts(), indent=1))
    elif cmd == "sample_rejects":
        sample_rejects()
    elif cmd == "report":
        report()
    elif cmd == "local_sheets":
        local_review_sheets()
    elif cmd == "local_review":
        local_review(int(sys.argv[2]), **json.loads(sys.argv[3]))
    elif cmd == "precision_sheets":
        precision_sheets(seed=int(sys.argv[2]) if len(sys.argv) > 2 else 713)
    elif cmd == "precision":
        precision_record(json.loads(sys.argv[2]))
    elif cmd == "sheets":
        make_sheets()
    elif cmd == "decide":  # decide <sheet> '<json {"reject":{tile:reason},"room":{tile:family},"default":"approve|reject"}>'
        decide_sheet(int(sys.argv[2]), **json.loads(sys.argv[3]))

"""ID1 resumable sourcing job (preview curation only; needs pictures_clip). Run: python pictures_job.py run --target 2000  |  python pictures_job.py batch --id <batch> --style japandi --room living --cap 30.
Cursor, counts and the stop flag live in db.picture_jobs; provider calls are budgeted in db.picture_usage. Zero paid AI: OpenCLIP runs locally on CPU."""
import argparse
import logging
import os
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
from pymongo import MongoClient  # noqa: E402

import pictures_quality as Q  # noqa: E402
import pictures_sources as S  # noqa: E402
import pictures_taxonomy as T  # noqa: E402

log = logging.getLogger("pictures_job")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
KEPT = ["Candidate", "Approved", "Pre-approved"]
MIN_SIDE, BLUR_MIN, TEXT_MAX, TEXT_CLIP_MAX, PEOPLE_MAX, NOT_ROOM_MAX = 1600, 35.0, 0.035, 0.5, 0.5, 0.5
ASPECT = (0.45, 2.2)
DUP_HAM, DUP_COS = 6, 0.95
STRICT = {"tv_wall": 0.95, "ceiling": 0.95, "utility": 0.95, "study": 0.95}  # classes the sample review showed are easily confused


def now():
    return datetime.now(timezone.utc).isoformat()


def settings():
    s = db.picture_settings.find_one({"id": "settings"}, {"_id": 0}) or {}
    return {"pre_approval": False, "room_conf_min": 0.8, "not_room_max": 0.15, "style_min": 0.0, "sample_rate": 0.1, **s}


# ---------- provider budget ----------
def budget_ok(p):
    lim = S.LIMITS[p]
    u = db.picture_usage.find_one({"provider": p}) or {}
    span = 3600 if lim["per"] == "hour" else 60
    t0 = u.get("window_start_ts", 0)
    if time.time() - t0 >= span:
        return True
    used = u.get("window_count", 0)
    rem = u.get("remaining")
    if rem is not None and rem <= lim["reserve"]:
        return False
    return used < lim["limit"] - lim["reserve"]


def ping_budget():
    """Download pings may use the search reserve but never the last call of the hour."""
    u = db.picture_usage.find_one({"provider": "unsplash"}) or {}
    if time.time() - u.get("window_start_ts", 0) >= 3600:
        return True
    rem = u.get("remaining")
    return (rem is None or rem > 1) and u.get("window_count", 0) < S.LIMITS["unsplash"]["limit"] - 1


def note_call(p, rate, ok=True, kind="search"):
    lim = S.LIMITS[p]
    span = 3600 if lim["per"] == "hour" else 60
    u = db.picture_usage.find_one({"provider": p}) or {}
    reset = time.time() - u.get("window_start_ts", 0) >= span
    upd = {"$inc": {"total_calls": 1, f"calls_{kind}": 1, "errors": 0 if ok else 1, "window_count": 1}, "$set": {"provider": p, "last_call_at": now(), "per": lim["per"], "limit": rate.get("limit") or lim["limit"]}}
    if reset:
        upd["$set"].update(window_start_ts=time.time(), window_start=now())
        upd["$inc"].pop("window_count")
        upd["$set"]["window_count"] = 1
    if rate.get("remaining") is not None:
        upd["$set"]["remaining"] = rate["remaining"]
    elif reset:
        upd["$set"]["remaining"] = None
    db.picture_usage.update_one({"provider": p}, upd, upsert=True)


# ---------- duplicate index ----------
class DupIndex:
    def __init__(self):
        self.ids, self.hashes, self.embs = [], [], []
        for d in db.pictures.find({"status": {"$in": KEPT}}, {"id": 1, "phash": 1, "emb": 1}):
            if d.get("phash"):
                self.add(d["id"], d["phash"], np.frombuffer(d["emb"], np.float16).astype(np.float32) if d.get("emb") else None)

    def add(self, pid, ph, emb):
        self.ids.append(pid)
        self.hashes.append(int(ph, 16))
        self.embs.append(emb if emb is not None else np.zeros(512, np.float32))

    def find(self, ph, emb):
        if not self.ids:
            return None
        h = int(ph, 16)
        for i, x in enumerate(self.hashes):
            if bin(h ^ x).count("1") <= DUP_HAM:
                return self.ids[i]
        if emb is not None:
            sims = np.stack(self.embs) @ emb
            i = int(np.argmax(sims))
            if sims[i] >= DUP_COS:
                return self.ids[i]
        return None


def style_pal(style_id):
    for s in T.STYLES:
        if s[0] == style_id:
            if s[5]:
                return s[5]
    d = db.indesign_styles.find_one({"id": style_id}, {"palette": 1})
    if d and d.get("palette"):
        p = d["palette"]
        return eval(p) if isinstance(p, str) else p  # noqa: S307 — stored as a python list literal by the importer
    return None


_PAL = {}


def rank_styles(clip_styles, pal):
    out = []
    top = max(x["p"] for x in clip_styles) or 1
    for x in clip_styles:
        if x["id"] not in _PAL:
            _PAL[x["id"]] = style_pal(x["id"])
        dist = Q.palette_distance(pal, _PAL[x["id"]])
        score = 0.75 * x["p"] / top + 0.25 * (1 - min(1.0, (dist or 0.5) * 2.5))
        out.append({**x, "pal_d": dist, "score": round(score, 3)})
    return sorted(out, key=lambda s: -s["score"])


def reject(row, ctx, reasons, extra=None):
    doc = {"id": uuid.uuid4().hex[:12], **{k: row.get(k) for k in ("source", "source_id", "title", "width", "height", "credit", "licence", "landing_url", "display", "preview_url", "store_url", "download_location", "provider", "tags")},
           "status": "Rejected", "reject_reasons": reasons, "query": ctx["q"], "query_style": ctx["style"], "query_room": ctx["room"], "batch_id": ctx["batch"], "created_at": now(), "auto": True, **(extra or {})}
    if row["source"] not in ("unsplash", "pexels"):
        doc.pop("display", None)
    db.pictures.insert_one(doc)
    return doc


def _download(row):
    url = row.get("store_url") if row["source"] in S.STORED else row["preview_url"]
    try:
        data, mime = S.fetch_bytes(url)
        img = Q.load(data, 1024)
        return data, mime, img, None
    except Exception as e:  # noqa: BLE001
        return None, None, None, f"{type(e).__name__}"


def process(rows, ctx, dup, clip, cfg):
    """Gate → classify → de-duplicate → store copy (non-Unsplash) → insert Candidate. Returns new kept count."""
    from media import make_asset
    fresh = []
    for r in rows:
        if db.pictures.find_one({"source": r["source"], "source_id": r["source_id"], "status": {"$ne": "Superseded"}}, {"_id": 1}):
            continue
        if not S.licence_ok(r):
            reject(r, ctx, ["licence not allowed"])
            continue
        w, h = r.get("width") or 0, r.get("height") or 0
        if max(w, h) < MIN_SIDE:
            reject(r, ctx, ["low resolution"])
            continue
        if not (ASPECT[0] <= w / max(h, 1) <= ASPECT[1]):
            reject(r, ctx, ["extreme aspect ratio"])
            continue
        fresh.append(r)
    if not fresh:
        return 0
    with ThreadPoolExecutor(2 if fresh[0]["source"] == "wikimedia" else 8) as ex:
        got = list(ex.map(_download, fresh))
    ok = [(r, g) for r, g in zip(fresh, got) if g[2] is not None]
    for r, g in zip(fresh, got):
        if g[2] is None:
            reject(r, ctx, [f"download failed ({g[3]})"])
    if not ok:
        return 0
    cls = clip.classify([g[2] for _, g in ok])
    kept, todo = 0, []
    for (r, (data, mime, img, _)), c in zip(ok, cls):
        m = Q.metrics(img)
        reasons = []
        if m["blur"] < BLUR_MIN:
            reasons.append("blurred")
        if m["text"] > TEXT_MAX or c["text_clip"] > TEXT_CLIP_MAX:
            reasons.append("watermark / text overlay")
        if c["people"] > PEOPLE_MAX:
            reasons.append("people as main subject")
        if c["not_room"] > NOT_ROOM_MAX:
            reasons.append("not a home interior")
        emb = np.frombuffer(c["emb"], np.float16).astype(np.float32)
        info = {"room_class": c["room"][0]["id"], "room_conf": c["room"][0]["p"], "room_alt": c["room"], "not_room": c["not_room"], "quality": {"blur": m["blur"], "text": m["text"], "text_clip": c["text_clip"], "people": c["people"]},
                "phash": m["phash"], "palette": m["palette"], "focal": m["focal"], "indian_fit": c["indian_fit"]}
        if not reasons:
            d = dup.find(m["phash"], emb)
            if d:
                reasons.append("duplicate")
                info["dup_of"] = d
        if reasons:
            reject(r, ctx, reasons, info)
            continue
        styles = rank_styles(c["styles"], m["palette"])
        primary = ctx["style"] if ctx["style"] in [s["id"] for s in styles[:3]] else styles[0]["id"]
        pid = uuid.uuid4().hex[:12]
        doc = {"id": pid, **{k: r.get(k) for k in ("source", "source_id", "title", "width", "height", "credit", "licence", "landing_url", "provider", "tags")},
               **info, "emb": c["emb"], "styles": styles, "style": primary, "style_tags": [], "level_fit": next(s[2] for s in T.STYLES if s[0] == primary),
               "angle": c["angle"], "angle_p": c["angle_p"], "materials": c["materials"], "size_class": Q.size_class(r["width"], r["height"]),
               "status": "Candidate", "query": ctx["q"], "query_style": ctx["style"], "query_room": ctx["room"], "batch_id": ctx["batch"], "rank": 2, "created_at": now()}
        if r["source"] not in S.STORED:
            doc["display"] = r["display"]
            doc["download_location"] = r.get("download_location")
        dup.add(pid, m["phash"], emb)
        todo.append((r, data, mime, doc, info))

    def store(t):
        r, data, mime, doc, info = t
        if r["source"] not in S.STORED:
            return t, None, None
        try:
            asset = make_asset(f"pictures/{r['source']}", f"pictures/{r['source']}/{r['source_id']}", data, mime if mime in ("image/jpeg", "image/png", "image/webp") else "image/jpeg",
                               {"picture": {"id": doc["id"], "source": r["source"], "licence": r["licence"], "credit": r["credit"], "landing_url": r["landing_url"]}})
            return t, asset, None
        except Exception as e:  # noqa: BLE001
            return t, None, type(e).__name__
    with ThreadPoolExecutor(6) as ex:
        stored = list(ex.map(store, todo))
    for (r, data, mime, doc, info), asset, err in stored:
        if err:
            reject(r, ctx, [f"store failed ({err})"], info)
            continue
        if asset:
            asset.update({"audience": "Private", "rights": f"{r['licence']['label']} ({r['source']})", "classification": "in review"})
            db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
            doc["asset_id"] = asset["id"]
            doc["stored"] = {"w": asset["width"], "h": asset["height"]}
        db.pictures.insert_one(doc)
        kept += 1
    return kept


def regate(reasons=("people as main subject", "watermark / text overlay"), limit=2000):
    """Re-check rejections made by an earlier, stricter gate: the old record is kept as Superseded (never deleted) and the picture is processed again."""
    import pictures_clip as clip
    dup, cfg, n = DupIndex(), settings(), 0
    docs = list(db.pictures.find({"status": "Rejected", "auto": True, "reject_reasons": {"$not": {"$elemMatch": {"$nin": list(reasons)}}}}, {"_id": 0, "emb": 0}).limit(limit))
    for d in docs:
        row = None
        try:
            if d["source"] == "unsplash":
                row = {**{k: d.get(k) for k in ("source", "source_id", "title", "width", "height", "credit", "licence", "landing_url", "display", "preview_url", "tags")},
                       "download_location": d.get("download_location") or f"https://api.unsplash.com/photos/{d['source_id']}/download"}
            elif d["source"] == "pixabay":
                row, rate = S.pixabay_by_id(d["source_id"])
                note_call("pixabay", rate, kind="lookup")
            elif d["source"] == "openverse":
                row, _ = S.openverse_by_id(d["source_id"])
                note_call("openverse", {}, kind="lookup")
            elif d["source"] == "wikimedia":
                rows, _ = S.wikimedia_pageid(d["source_id"])
                note_call("wikimedia", {}, kind="lookup")
                row = rows[0] if rows else None
        except Exception as e:  # noqa: BLE001
            log.warning("regate lookup failed %s %s", d["source"], type(e).__name__)
        if not row:
            continue
        db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Superseded", "superseded_at": now(), "superseded_reason": "re-gated after the people / text check was corrected"}})
        n += process([row], {"q": d.get("query"), "style": d.get("query_style"), "room": d.get("query_room"), "batch": d.get("batch_id")}, dup, clip, cfg)
        while not budget_ok("pixabay"):
            time.sleep(5)
    return {"checked": len(docs), "kept": n}


def reclassify():
    """Re-run the room classifier on stored embeddings after a prompt update; designer-set room classes are never touched."""
    import pictures_clip as clip
    q = {"status": "Candidate", "emb": {"$exists": True}, "room_set_by": {"$exists": False}}
    docs = list(db.pictures.find(q, {"id": 1, "emb": 1, "room_class": 1}))
    changed = dropped = 0
    for i in range(0, len(docs), 256):
        part = docs[i:i + 256]
        res = clip.rooms_from_emb(np.stack([np.frombuffer(d["emb"], np.float16).astype(np.float32) for d in part]))
        for d, r in zip(part, res):
            upd = {"room_class": r["room"][0]["id"], "room_conf": r["room"][0]["p"], "room_alt": r["room"], "not_room": r["not_room"], "reclassified_at": now()}
            if r["not_room"] > NOT_ROOM_MAX:
                upd.update(status="Rejected", reject_reasons=["not a home interior"], auto=True)
                dropped += 1
            changed += upd["room_class"] != d["room_class"]
            db.pictures.update_one({"id": d["id"]}, {"$set": upd})
    return {"checked": len(docs), "room_changed": changed, "rejected_not_room": dropped}


def drain_pings(limit=10):
    n = 0
    while n < limit and ping_budget():
        d = db.pictures.find_one_and_update({"source": "unsplash", "ping_pending": True, "status": {"$in": ["Approved", "Pre-approved"]}},
                                            {"$set": {"ping_pending": False, "ping_claimed_at": now()}}, projection={"id": 1, "download_location": 1})
        if not d:
            break
        try:
            code, rate = S.unsplash_ping(d["download_location"])
            note_call("unsplash", rate, code < 400, "ping")
            ok = code < 400
        except Exception:  # noqa: BLE001
            note_call("unsplash", {}, False, "ping")
            ok = False
        db.pictures.update_one({"id": d["id"]}, {"$set": {"pinged_at": now()}} if ok else {"$set": {"ping_pending": True}})
        if not ok:
            break
        n += 1
    return n


def classified():
    return db.pictures.count_documents({"status": {"$in": KEPT}, "room_class": {"$exists": True}})


def run(job_id, plan, target_new=None, target_total=None, providers=None):
    import pictures_clip as clip
    provs = [p for p, on in S.enabled().items() if on and (not providers or p in providers)]
    job = db.picture_jobs.find_one({"id": job_id}) or {}
    cursor = job.get("cursor") or {p: 0 for p in provs}
    db.picture_jobs.update_one({"id": job_id}, {"$set": {"id": job_id, "state": "running", "pid": os.getpid(), "started_at": now(), "stop": False, "plan_size": len(plan),
                                                         "target_new": target_new, "target_total": target_total, "providers": provs},
                                                "$setOnInsert": {"new": 0, "calls": 0, "created_at": now()}}, upsert=True)
    dup, cfg = DupIndex(), settings()
    new = job.get("new", 0) if target_total else 0
    idle = 0
    try:
        while True:
            j = db.picture_jobs.find_one({"id": job_id}, {"stop": 1})
            if j.get("stop"):
                state = "stopped"
                break
            if (target_new and new >= target_new) or (target_total and classified() >= target_total):
                state = "done"
                break
            if all(cursor.get(p, 0) >= len(plan) * 3 for p in provs):
                state = "plan exhausted"
                break
            moved = False
            for p in provs:
                if cursor.get(p, 0) >= len(plan) * 3 or not budget_ok(p):
                    continue
                i = cursor.get(p, 0)
                ctx = {**plan[i % len(plan)], "batch": job_id}
                page = 1 + i // len(plan)
                try:
                    per = min(30, target_new) if (target_new and p == "unsplash") else None
                    rows, rate = S.FETCH[p](ctx["short"] if p in ("openverse", "wikimedia", "pixabay") else ctx["q"], page, **({"per_page": per} if per else {}))
                    note_call(p, rate)
                except Exception as e:  # noqa: BLE001
                    note_call(p, {}, False)
                    log.warning("%s search failed: %s", p, type(e).__name__)
                    rows = []
                if target_new:
                    rows = rows[: max(1, target_new - new) * 2]
                cursor[p] = i + 1
                k = process(rows, ctx, dup, clip, cfg)
                new += k
                db.picture_jobs.update_one({"id": job_id}, {"$set": {"cursor": cursor, "new": new, "last_query": f"{p}: {ctx['q']}", "updated_at": now()}, "$inc": {"calls": 1}})
                moved = True
                if p == "openverse" or p == "wikimedia":
                    time.sleep(1.0)
                if target_new and new >= target_new:
                    break
            drain_pings()
            if not moved:
                idle += 1
                if target_new and idle > 2:
                    state = "waiting for provider budget"
                    break
                time.sleep(30)
            else:
                idle = 0
    except Exception as e:  # noqa: BLE001
        log.exception("job failed")
        state = f"failed: {type(e).__name__}: {str(e)[:200]}"
    if settings()["pre_approval"]:  # ID1.26: second model + agreement rule over the new candidates
        import pictures_auto
        pictures_auto.classify()
        pictures_auto.apply()
    import pictures_auto
    pictures_auto.extras()  # people / close-up / dated / bedroom size class for the new pictures (ID2.14, ID3 REQ-690)
    db.picture_jobs.update_one({"id": job_id}, {"$set": {"state": state, "finished_at": now(), "new": new, "classified_total": classified()}})
    return state


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "batch", "pings", "regate", "reclassify"])
    ap.add_argument("--id", default="sourcing")
    ap.add_argument("--target", type=int, default=2000)
    ap.add_argument("--cap", type=int, default=30)
    ap.add_argument("--style")
    ap.add_argument("--room")
    ap.add_argument("--providers")
    a = ap.parse_args()
    provs = a.providers.split(",") if a.providers else None
    if a.mode == "reclassify":
        print(reclassify())
        sys.exit(0)
    if a.mode == "regate":
        print(regate())
        sys.exit(0)
    if a.mode == "pings":
        print(drain_pings(50))
        sys.exit(0)
    plan = T.search_plan(a.style, a.room)
    if a.mode == "run":
        print(run(a.id, plan, target_total=a.target, providers=provs))
    else:
        print(run(a.id, plan, target_new=a.cap, providers=provs))

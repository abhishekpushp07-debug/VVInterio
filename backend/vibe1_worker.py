"""VIBE1 worker — never in the API process. Run niced: nice -n 10 python vibe1_worker.py compose | render [N]
compose: (re)compose every approved board into db.vibe_boards, keeping reviews; a board whose pictures changed goes back to review.
render: renders composed boards without a current render → object storage (asset) + measured gates. Resumable: each board is committed on its own."""
import hashlib
import io
import os
import sys
from datetime import datetime, timezone

from PIL import Image

import vibe1_compose as V
import vibe1_render as R
from media import make_asset
from storage import get_object

VERSION = 1


def now():
    return datetime.now(timezone.utc).isoformat()


def sig(vb):
    return "|".join(f"{r['room']}:" + ",".join(p["picture_id"] for p in r["pictures"]) for r in vb["rows"])


def compose(d):
    blocked = {(x["vibe_id"], x["picture_id"]) for x in d.vibe_rejects.find({}, {"_id": 0, "vibe_id": 1, "picture_id": 1})}
    out = V.compose_all(d, blocked=blocked, frozen=V.frozen_approved(d, blocked))
    n = {"new": 0, "changed": 0, "same": 0}
    for vb in out:
        old = d.vibe_boards.find_one({"id": vb["id"]}, {"_id": 0, "sig": 1, "review": 1, "status": 1, "place": 1}) or {}
        s = sig(vb)
        keep = old.get("sig") == s
        n["same" if keep else ("changed" if old else "new")] += 1
        doc = {**vb, "sig": s, "version": VERSION, "composed_at": now()}
        if keep and old.get("review"):
            doc["review"], doc["status"] = old["review"], old["status"] if vb["status"] == "composed" else vb["status"]
        else:
            doc["review"] = None
            doc["render"] = None
            doc["poster_checked_at"] = doc["poster_checked_render"] = None  # V2.9: a recomposed board must be checked again
        d.vibe_boards.update_one({"id": vb["id"]}, {"$set": doc, "$setOnInsert": {"created_at": now()}}, upsert=True)
    live = {b["code"] for b in d.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0, "code": 1})}
    n["source_held"] = d.vibe_boards.update_many({"source_code": {"$nin": list(live)}, "status": {"$ne": "source_held"}},  # MBR6: its room board is Held — hidden, kept for restore
                                                 {"$set": {"status": "source_held", "poster_checked_at": None, "poster_checked_render": None, "held_at": now()}}).modified_count
    print(n, flush=True)


def fetcher(d):
    def fetch(aid):
        a = d.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        best = v.get("original") or v.get("large")
        return Image.open(io.BytesIO(get_object(best["path"])[0])) if best else None
    return fetch


def render(d, limit):
    fetch, done = fetcher(d), 0
    for vb in d.vibe_boards.find({"status": {"$in": ["composed", "approved"]}, "render": None}, {"_id": 0}).sort("id", 1).limit(limit):
        jpg, gates, meta = R.render(vb, fetch)
        key = f"vibe1/{vb['id']}/{hashlib.sha1(jpg).hexdigest()[:16]}"  # one asset per distinct render
        asset = make_asset("vibe1", key, jpg, "image/jpeg", {"vibe_board": vb["id"], "label": "Home vibe board"})
        d.assets.update_one({"source_key": key}, {"$setOnInsert": asset}, upsert=True)
        asset = d.assets.find_one({"source_key": key}, {"_id": 0, "id": 1})
        ok = all(gates.values())
        st = {"render": {"asset_id": asset["id"], "at": now(), **meta}, "gates": {**vb["gates"], **gates},
              "poster_checked_at": None, "poster_checked_render": None}  # V2.9: every new render needs its own whole-poster check
        if not ok:
            st["status"] = "gate_failed"
        d.vibe_boards.update_one({"id": vb["id"], "sig": vb["sig"]}, {"$set": st})  # never writes a stale status; a recomposed board (new sig) is left for the next run
        done += 1
        d.vibe_jobs.update_one({"id": "render"}, {"$set": {"done_last": done, "at": now()}}, upsert=True)
    print({"rendered": done}, flush=True)


if __name__ == "__main__":
    os.nice(10)
    db = V.db()
    compose(db) if sys.argv[1] == "compose" else render(db, int(sys.argv[2]) if len(sys.argv) > 2 else 10_000)

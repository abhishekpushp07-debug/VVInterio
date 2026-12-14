"""OPS1 Q-704 proof — run with the curation env: /root/vv-curation-venv/bin/python curation_env/prove_batch.py [--batch <batch_id>]
1) --batch: figures of a real sourcing batch started from the studio (POST /api/pictures/batch → curation env child process);
   without it: model B (SigLIP) + auto-approval v2 over every pending Candidate (no SigLIP opinion yet);
2) 5 previously classified pictures are re-run through both models on the same input each model first saw (OpenCLIP: stored original at 1024 px; SigLIP: card) and compared."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pictures_auto as AU  # noqa: E402
import pictures_clip as C  # noqa: E402
import pictures_quality as Q  # noqa: E402
import torch  # noqa: E402  (proves this process is the curation env)
from storage import get_object  # noqa: E402

db = AU.db
ap = argparse.ArgumentParser()
ap.add_argument("--batch")
a = ap.parse_args()


def original(p):
    v = db.assets.find_one({"id": p["asset_id"]}, {"variants": 1})["variants"]
    return Q.load(get_object(v["original"]["path"])[0], 1024)


if a.batch:
    job = db.picture_jobs.find_one({"id": a.batch}, {"_id": 0, "cursor": 0})
    q = {"batch_id": a.batch, "status": {"$ne": "Rejected"}}
    pend = [d["id"] for d in db.pictures.find(q, {"id": 1})]
    res = {"batch": a.batch, "job_state": job["state"], "job_python": "curation env child (see /tmp/%s.log)" % a.batch, "pending": len(pend),
           "classified_by_openclip": db.pictures.count_documents({**q, "emb": {"$exists": True}, "room_class": {"$exists": True}}),
           "classified_by_siglip": db.pictures.count_documents({**q, "siglip": {"$exists": True}}),
           "auto_approved": db.pictures.count_documents({**q, "status": "Pre-approved", "auto_approved": True}),
           "unsure": db.pictures.count_documents({**q, "unsure": True}), "rejected_by_gate": db.pictures.count_documents({"batch_id": a.batch, "status": "Rejected"})}
else:
    pend = [d["id"] for d in db.pictures.find({"status": "Candidate", "siglip": {"$exists": False}, "test_only": {"$ne": True}}, {"id": 1})]
    res = {"pending": len(pend), "classified_by_siglip": AU.classify()}

old = list(db.pictures.find({"status": "Pre-approved", "auto_approved": True, "siglip": {"$exists": True}, "asset_id": {"$exists": True}, "test_only": {"$ne": True},
                             "id": {"$nin": pend}}, {"_id": 0, "id": 1, "asset_id": 1, "room_alt": 1, "styles": 1, "siglip": 1}).sort("id", 1).limit(5))
imgs = [original(p) for p in old]
A = C.classify(imgs)
B = C.rooms_siglip([AU._img(p) for p in old])  # SigLIP's stored opinion was made on the card variant (pictures_auto.classify)
rows = [{"id": p["id"], "room_before": p["room_alt"][0]["id"], "room_now": x["room"][0]["id"], "style_before": max(p["styles"], key=lambda s: s["p"])["id"],
         "style_now": x["styles"][0]["id"], "siglip_before": p["siglip"]["room"], "siglip_now": y["room"]} for p, x, y in zip(old, A, B)]
same = sum(r["room_before"] == r["room_now"] and r["siglip_before"] == r["siglip_now"] and r["style_before"] == r["style_now"] for r in rows)
res.update({"python": sys.executable, "torch": torch.__version__, "recheck": rows, "recheck_same": f"{same}/{len(rows)}"})
print(json.dumps(res, indent=1))
db.ops_evidence.update_one({"id": "ops1_q704"}, {"$set": {"id": "ops1_q704", **res, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)

"""OPS1 Q-704 proof — run with the curation env: /root/vv-curation-venv/bin/python curation_env/prove_batch.py
1) model B (SigLIP) classifies every pending Candidate (no SigLIP opinion yet, ≥20), then auto-approval v2 decides them;
2) 5 previously classified pictures are re-run through both models and their stored room / style / SigLIP labels compared."""
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import pictures_auto as AU  # noqa: E402
import pictures_clip as C  # noqa: E402

db = AU.db
import torch  # noqa: E402  (proves this process is the curation env)

prev = db.ops_evidence.find_one({"id": "ops1_q704"}) or {}
pend = [d["id"] for d in db.pictures.find({"status": "Candidate", "siglip": {"$exists": False}, "test_only": {"$ne": True}}, {"id": 1})]
n = AU.classify()
auto = unsure = 0
for d in db.pictures.find({"id": {"$in": pend}, "siglip": {"$exists": True}}, {"_id": 0, "emb": 0}):
    ok, why = AU.decide(d)
    if ok:
        fam, cls, pf, _ = AU.fam_pick(d)
        db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Pre-approved", "auto_approved": True, "decided_by": "Auto-approved by studio", "auto_rule": "v2",
                                                          "decided_at": datetime.now(timezone.utc).isoformat(), "room_class": cls, "room_conf": pf, "room_family": fam,
                                                          "ping_pending": d["source"] == "unsplash", "unsure": False}})
        auto += 1
    else:
        db.pictures.update_one({"id": d["id"]}, {"$set": {"unsure": True, "unsure_reasons": why}})
        unsure += 1

old = list(db.pictures.find({"status": "Pre-approved", "auto_approved": True, "siglip": {"$exists": True}, "asset_id": {"$exists": True}, "test_only": {"$ne": True},
                             "id": {"$nin": pend}}, {"_id": 0, "id": 1, "asset_id": 1, "display": 1, "room_alt": 1, "style": 1, "styles": 1, "siglip": 1}).sort("id", 1).limit(5))
imgs = [AU._img(p) for p in old]
A = C.classify(imgs)
B = C.rooms_siglip(imgs)
rows = []
for p, a, b in zip(old, A, B):
    rows.append({"id": p["id"], "room_before": p["room_alt"][0]["id"], "room_now": a["room"][0]["id"], "style_before": max(p["styles"], key=lambda s: s["p"])["id"], "style_now": a["styles"][0]["id"],
                 "siglip_before": p["siglip"]["room"], "siglip_now": b["room"]})
same = sum(r["room_before"] == r["room_now"] and r["siglip_before"] == r["siglip_now"] and r["style_before"] == r["style_now"] for r in rows)
res = {"python": sys.executable, "torch": torch.__version__, "pending": len(pend), "classified_by_siglip": n, "auto_approved": auto, "unsure": unsure,
       "recheck": rows, "recheck_same": f"{same}/{len(rows)}"}
if not pend and prev.get("pending"):  # re-check only run: keep the batch figures from the real batch
    res.update({k: prev[k] for k in ("pending", "classified_by_siglip", "auto_approved", "unsure")})
print(json.dumps(res, indent=1))
db.ops_evidence.update_one({"id": "ops1_q704"}, {"$set": {"id": "ops1_q704", **res, "at": datetime.now(timezone.utc).isoformat()}}, upsert=True)

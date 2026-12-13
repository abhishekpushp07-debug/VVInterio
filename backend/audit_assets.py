"""X9.09 audit: every non-supplied asset (free refs, CC0 imports, discovery, AI concept / editorial) carries the asset review template fields.
Known values are filled from records; anything unknown is flagged private 'Unreviewed'. Usage: python audit_assets.py [--apply]"""
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FIELDS = ("provider", "licence", "landingURL", "authorisationEvidence", "permittedUses")
AI = "AI generated — VV Interio"


def derive(a, refs, cc0):
    src = a["source"]
    if src in ("editorial", "concept"):
        return {"provider": "VV Interio (AI)", "licence": AI, "landingURL": AI, "authorisationEvidence": f"Generated in-app ({src}); model recorded in asset meta", "permittedUses": "studio concept review; families after designer approval"}
    if src == "freepack":
        r = refs.get(a["id"])
        if r and r.get("licence") and r.get("source_url"):
            return {"provider": r.get("source"), "licence": r["licence"], "landingURL": r["source_url"], "authorisationEvidence": f"Owner free pack record {r['code']} (chip: {r.get('chip')})",
                    "permittedUses": r.get("role") or "Inspiration only", "originalCreator": r.get("credit")}
        return None
    if src == "cc0":
        x = cc0.get(a["id"])
        if x and x.get("licence") in ("cc0", "pdm") and x.get("landing_url"):
            return {"provider": x.get("provider"), "licence": x["licence"].upper(), "landingURL": x["landing_url"], "authorisationEvidence": f"Official API ({x['source']}) licence field", "permittedUses": "studio reference after review", "originalCreator": x.get("creator")}
        return None
    if src == "discovery":
        rv = a.get("review") or {}
        return rv if all(rv.get(k) for k in FIELDS) else None
    return "supplied"


def run(apply):
    refs = {r["asset_id"]: r for r in db.free_refs.find({}, {"_id": 0})}
    cc0 = {x["asset_id"]: x for x in db.cc0_imports.find({}, {"_id": 0})}
    c = Counter()
    for a in db.assets.find({"source": {"$in": ["freepack", "cc0", "discovery", "editorial", "concept"]}}, {"_id": 0, "id": 1, "source": 1, "review": 1, "audience": 1}):
        rv = derive(a, refs, cc0)
        complete = isinstance(rv, dict) and all(rv.get(k) for k in FIELDS)
        c[(a["source"], "complete" if complete else "unreviewed")] += 1
        if apply:
            if complete:
                db.assets.update_one({"id": a["id"]}, {"$set": {"review": {**(a.get("review") or {}), **rv, "audited_at": datetime.now(timezone.utc).isoformat()}}})
            else:
                db.assets.update_one({"id": a["id"]}, {"$set": {"audience": "Private", "classification": "unreviewed", "rights": "Unreviewed"}})
    return {f"{k[0]}:{k[1]}": v for k, v in sorted(c.items())}


if __name__ == "__main__":
    out = run("--apply" in sys.argv)
    print(json.dumps(out, indent=1))
    with open("/app/memory/asset_audit_log.jsonl", "a") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "apply": "--apply" in sys.argv, "counts": out}) + "\n")

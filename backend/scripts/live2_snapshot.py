"""LIVE1 phase 38 before/after snapshot (id, name, site + hash per record) (read only): per-record hashes of families, deals, payments, agreements, documents, measurements, VV visits/logs and files.
  python scripts/vvc3_snapshot.py          → writes vvc3/snap_before.json (only if missing — the before-snapshot is never overwritten)
  python scripts/vvc3_snapshot.py --diff   → vvc3/snap_diff.json: changed / gone per collection (new records are counted, not judged)"""
import asyncio
import hashlib
import json
import os
import sys

from core import db

OUT = "/app/memory/product/live2"
COLLS = {"families": ("projects", {"kind": "family"}), "deals": ("deals", {}), "payments": ("payments", {}), "agreements": ("agreements", {}),
         "documents": ("family_docs", {}), "measurements": ("measurements", {}), "visits": ("visits", {}), "vvc1_adopted": ("vvc1_adopted", {}),
         "hj_jewels": ("hj_jewels", {}), "vibe_boards": ("vibe_boards", {}), "boards": ("boards", {}), "pre5_versions": ("pre5_versions", {}),
         "hearts": ("card1_selections", {}), "media_missing": ("media_missing", {}), "sessions": ("sessions", {}), "brand": ("brand", {}), "present_sessions": ("present_sessions", {}), "hj_items_approved": ("hj_items", {"status": "approved"})}


async def snap():
    out = {}
    for name, (c, q) in COLLS.items():
        rows = {}
        async for d in db[c].find(q, {"_id": 0}):
            k = str(d.get("id") or d.get("key") or json.dumps(d, sort_keys=True, default=str)[:80])
            rows[k] = {"name": d.get("name") or d.get("title") or d.get("family_name") or d.get("code"), "site": d.get("project_scope") or d.get("site_id") or d.get("project_id") or d.get("family_id"),
                       "h": hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:20]}
        out[name] = rows
    return out


async def main():
    os.makedirs(OUT, exist_ok=True)
    now = await snap()
    if "--diff" in sys.argv:
        before = json.load(open(f"{OUT}/snap_before.json"))
        rep = {k: {"before": len(v), "now": len(now[k]), "changed": [{"id": i, **v[i]} for i in sorted(v) if i in now[k] and now[k][i]["h"] != v[i]["h"]][:50],
                   "gone": [{"id": i, **v[i]} for i in sorted(v) if i not in now[k]][:200], "new": len(set(now[k]) - set(v))} for k, v in before.items()}
        json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
        print(json.dumps({k: (v["before"], v["now"], len(v["changed"]), len(v["gone"]), v["new"]) for k, v in rep.items()}))
    elif not os.path.exists(f"{OUT}/snap_before.json"):
        json.dump(now, open(f"{OUT}/snap_before.json", "w"))
        print(json.dumps({k: len(v) for k, v in now.items()}))
    else:
        print("snap_before.json exists — kept")


asyncio.run(main())

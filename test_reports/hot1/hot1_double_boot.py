"""JRN-527: two 'servers' run the boot prepare step at the same time over 12 fresh TEST flat types → 0 duplicate looks."""
import asyncio
import json
import subprocess
import sys
import time

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")

if len(sys.argv) > 1 and sys.argv[1] == "boot":
    from looks import prepare_all
    t = time.perf_counter()
    print(json.dumps({"server": sys.argv[2], "note": asyncio.run(prepare_all("Auto-prepare")), "s": round(time.perf_counter() - t, 2)}), flush=True)
    sys.exit(0)

from pymongo import MongoClient  # noqa: E402
import os  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
src = db.layouts.find_one({"key": {"$regex": "^GM-"}, "variant_of": None}, {"_id": 0})
rev = db.layout_revs.find_one({"layout_id": src["id"], "rev": src["current_rev"]}, {"_id": 0})
ids = []
for i in range(12):
    lid = f"testhot1{i:04d}"
    ids.append(lid)
    db.layouts.insert_one({**src, "id": lid, "key": f"TEST-HOT1-{i}", "code": f"TH{i}", "site_id": "test_hot1_site", "test_only": True, "current_rev": 1})
    db.layout_revs.insert_one({**rev, "id": f"{lid}r1", "layout_id": lid, "rev": 1})
try:
    t0 = time.perf_counter()
    ps = [subprocess.Popen([sys.executable, __file__, "boot", n], stdout=subprocess.PIPE, text=True) for n in ("A", "B")]
    outs = [json.loads(p.communicate()[0].strip().splitlines()[-1]) for p in ps]
    from collections import Counter
    c = Counter((p["layout_id"], p["theme"], p["style_no"]) for p in db.packages.find({"layout_id": {"$in": ids}}, {"_id": 0, "layout_id": 1, "theme": 1, "style_no": 1}))
    live = db.indesign_styles.count_documents({"status": {"$ne": "Draft"}})
    pk = [p["id"] for p in db.packages.find({"layout_id": {"$in": ids}}, {"id": 1})]
    revs = Counter(r["package_id"] for r in db.package_revs.find({"package_id": {"$in": pk}}, {"package_id": 1}))
    act = db.packages.count_documents({"layout_id": {"$in": ids}, "active_rev": {"$ne": None}})
    second = json.loads(subprocess.run([sys.executable, __file__, "boot", "C"], capture_output=True, text=True).stdout.strip().splitlines()[-1])
    after = db.packages.count_documents({"layout_id": {"$in": ids}})
    print(json.dumps({"servers": outs, "wall_s": round(time.perf_counter() - t0, 2), "flat_types": len(ids), "expected_looks": len(ids) * live, "looks": sum(c.values()),
                      "duplicate_looks": sum(1 for v in c.values() if v > 1), "revisions_per_look_max": max(revs.values()), "active": act,
                      "third_boot": second, "looks_after_third_boot": after}, indent=1))
finally:
    pk = [p["id"] for p in db.packages.find({"layout_id": {"$in": ids}}, {"id": 1})]
    print("cleanup", db.package_revs.delete_many({"package_id": {"$in": pk}}).deleted_count, db.packages.delete_many({"id": {"$in": pk}}).deleted_count,
          db.layout_revs.delete_many({"layout_id": {"$in": ids}}).deleted_count, db.layouts.delete_many({"id": {"$in": ids}}).deleted_count)

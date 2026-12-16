"""FM4-B pictures pack v5 = the committed v4 pack + only the visually approved FM4-B pictures and their assets; production pack v5 re-exported (fit cards of the pack pictures).
python scripts/fm4b_pack.py OLD_PICTURES_PACK OLD_PROD_PACK → added / removed per collection (removed must be 0)"""
import gzip
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from bson import json_util  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import pictures_pack  # noqa: E402
import prod_pack  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
p = json_util.loads(gzip.open(sys.argv[1], "rt").read())
C = p["collections"]
have = {n: {x["id"] for x in C[n]} for n in ("pictures", "assets")}
pics = [x for x in db.pictures.find({"fm4a.phase": "FM4-B", "fm4a.verdict": "approved", "status": "Pre-approved"}, {"_id": 0, "emb": 0}) if x["id"] not in have["pictures"]]
aids = [x["asset_id"] for x in pics if x.get("asset_id")]
assets = [a for a in db.assets.find({"id": {"$in": aids}}, {"_id": 0}) if a["id"] not in have["assets"]]
C["pictures"] += pics
C["assets"] += assets
p["version"] = pictures_pack.VERSION
p["exported_at"] = datetime.now(timezone.utc).isoformat()
with gzip.open(pictures_pack.PACK, "wt") as f:
    f.write(json_util.dumps(p))
print("pictures pack", {"pictures_added": len(pics), "assets_added": len(assets), "posters_unchanged": len(C["poster_renders"]), "version": p["version"]})
prod_pack.export()
old = json_util.loads(gzip.open(sys.argv[2], "rt").read())["collections"]
new = prod_pack.read_pack()["collections"]
diff = {n: {"added": len({x["id"] for x in new.get(n, [])} - {x["id"] for x in old.get(n, [])}),
            "removed": len({x["id"] for x in old.get(n, [])} - {x["id"] for x in new.get(n, [])})} for n in set(old) | set(new)}
print("production pack", prod_pack.VERSION, diff)

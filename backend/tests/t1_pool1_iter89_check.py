# POOL1 iter89: check review hearts img vs pool card image for the same picture; search q=none detail
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from test_pool1_review import client, all_pool, DB  # noqa: E402

O = client("owner@vvinterio.test")
fam, unit = sys.argv[1], sys.argv[2]
r = O.get(f"/families/{fam}/review").json()
print("hearts", json.dumps(r.get("hearts"), indent=1)[:900])
d = O.get(f"/pool/flats/{unit}", params={"family_id": fam, "source": "library", "per": 3}).json()
x = d["items"][0]
print("pool card", {k: x.get(k) for k in ("key", "title", "thumb", "large", "asset_id", "hearted")})
p = DB.pictures.find_one({"id": "99d77c20b81a"}, {"_id": 0, "id": 1, "title": 1, "url": 1, "urls": 1, "image": 1, "src": 1, "asset_id": 1})
print("db pic", json.dumps(p, default=str)[:600])
n = O.get(f"/pool/flats/{unit}", params={"q": "none", "per": 5}).json()
print("q=none", n["total"], [(i["key"], i["title"], i.get("room"), i.get("style")) for i in n["items"]])

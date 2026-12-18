# POOL1 iter89: build a tscheck world for UI testing; prints fam/unit/session + first library card without asset_id
import json
import sys

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/e1_tests")
from test_pool1_review import client  # noqa: E402
from insp2_helpers import world  # noqa: E402

O = client("owner@vvinterio.test")
w = world(O)
d = O.get(f"/pool/flats/{w['unit']}", params={"family_id": w["fam"], "source": "library", "per": 96}).json()
noasset = [(i, x["key"], x["title"]) for i, x in enumerate(d["items"]) if not x.get("asset_id")]
print(json.dumps({"fam": w["fam"], "unit": w["unit"], "session": w["session"], "noasset": noasset[:5], "n_noasset": len(noasset)}))

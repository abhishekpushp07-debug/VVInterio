"""GAL2 browser-check fixtures (tscheck flats in the standing uitest GAL1 society). Prints JSON ids. Run: python e1_tests/gal2_ui_prep.py"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for
from gal2_borrow import borrow
o = client_for("owner@vvinterio.test")
b = borrow(o, "ui", towers=("Olive", "Marine", "Pearl"))
ol, pe = b["Olive"], b["Pearl"]
o.put(f"/vv/models/{ol['model']}/gallery", json={"url": "http://127.0.0.1:8765/olive/"})
o.put(f"/vv/models/{pe['model']}/gallery", json={"url": "http://127.0.0.1:8765/broken/"})
for _ in range(60):
    if o.get(f"/vv/models/{ol['model']}/gallery").json()["auto"]["state"] == "imported": break
    time.sleep(1)
out = {"marine_model": b["Marine"]["model"]}
for k, m in (("olive", ol), ("pearl", pe)):
    sid = o.post(f"/vv/customers/{m['customer']}/present", json={"unit_id": m["unit"]}).json()["id"]
    o.patch(f"/present/{sid}", json={"chapter": "flat"})
    out[k] = sid
for _ in range(10): o.get(f"/present2/{out['pearl']}/gallery"); time.sleep(1)
out["pearl_auto"] = o.get(f"/vv/models/{pe['model']}/gallery").json()["auto"]
out["pearl_gal"] = o.get(f"/present2/{out['pearl']}/gallery").json()
print(json.dumps(out)[:1500])

"""Iter17 helper: python iter17_force.py fail|restore CODE SLOT — forces a failed image (test hook) or restores the saved entry."""
import json
import sys
import urllib.request

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from smoke_api import A, login
from p7_fixture import db

act, code, slot = sys.argv[1:4]
f = f"/tmp/iter17_{code}_{slot}.json"
if act == "fail":
    im = next(i for i in db.boards.find_one({"code": code})["images"] if i["slot"] == slot)
    json.dump(im, open(f, "w"))
    t = login("designer@vvinterio.test")
    req = urllib.request.Request(A + f"/editorial/{code}/images/{slot}/retry", method="POST", headers={"Authorization": f"Bearer {t}", "X-VV-Force-Gen-Failure": "1", "User-Agent": "vv-smoke/1.0"})
    print(json.loads(urllib.request.urlopen(req, timeout=60).read())["ok"])
else:
    im = json.load(open(f))
    db.boards.update_one({"code": code, "images.slot": slot}, {"$set": {"images.$": im}})
    print("restored", next(i for i in db.boards.find_one({"code": code})["images"] if i["slot"] == slot)["status"])

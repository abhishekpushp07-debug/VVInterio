# Iteration 20: confirm UI fixture and save its Selection PDF for visual check of room page hero + tiles block
import sys
import urllib.request
sys.path.insert(0, "/app/backend/tests")
from smoke_api import A, call, login
from p7_fixture import db, op

C = login("consultant@vvinterio.test")
fid = sys.argv[1]
fb = call("GET", f"/families/{fid}/moodboards", token=C)[1]
r2 = next(r for r in fb["rooms"] if r["room"] == "Bedroom 2")
wabi = db.boards.find_one({"type": "editorial", "name": "Wabi-Sabi"})["code"]
op(C, fid, {"op": "board_room", "room_id": r2["room_id"], "value": wabi})
s, c = call("POST", f"/families/{fid}/confirm", token=C)
print(s, {k: c.get(k) for k in ("ref", "template_version", "id")})
ref = c.get("ref") or c.get("id")
req = urllib.request.Request(A + f"/families/{fid}/selections/{ref}/pdf", headers={"Authorization": "Bearer " + C, "User-Agent": "vv"})
open("/tmp/i20.pdf", "wb").write(urllib.request.urlopen(req, timeout=120).read())
p = db.projects.find_one({"id": fid}, {"_id": 0})
import json
print(json.dumps(p, default=str)[:0])

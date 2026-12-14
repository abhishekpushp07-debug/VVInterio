# Iteration 20 UI setup: TEST_ family fixture + present session at moodboards chapter. Usage: python setup_iter20_ui.py [cleanup <fid>]
import sys
import time
sys.path.insert(0, "/app/backend/tests")
from smoke_api import call, login
from p7_fixture import db, fixture

if len(sys.argv) > 2 and sys.argv[1] == "cleanup":
    db.projects.delete_one({"id": sys.argv[2]})
    db.present_sessions.delete_many({"fid": sys.argv[2]})
    print("cleaned", sys.argv[2])
    sys.exit()
C = login("consultant@vvinterio.test")
f = fixture(C, "TEST_P9 UI", "91" + str(int(time.time()) % 100000).zfill(5) + "844", swaps=0, extra=False)
s, p = call("POST", f"/families/{f['id']}/present", token=C)
sid = p.get("id") or p.get("sid")
print(call("PATCH", f"/present/{sid}", {"chapter": "moodboards"}, C)[0])
print("FID", f["id"], "SID", sid)

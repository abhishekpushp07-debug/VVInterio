"""Iteration 15 UI setup: TEST P7 UI15 family with present session. Usage: python setup_iter15_ui.py [cleanup <fid>]"""
import sys
import time

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from smoke_api import call, login
from p7_fixture import db, fixture

if len(sys.argv) > 2 and sys.argv[1] == "cleanup":
    fid = sys.argv[2]
    db.projects.delete_one({"id": fid})
    db.sel_shares.delete_many({"family_id": fid})
    print("cleaned", fid)
else:
    t = login("consultant@vvinterio.test")
    f = fixture(t, "TEST P7 UI15", "94" + str(int(time.time()) % 100000).zfill(5) + "715")
    s, p = call("POST", f"/families/{f['id']}/present", {}, t)
    print("FID", f["id"], "SID", p.get("id"), s)

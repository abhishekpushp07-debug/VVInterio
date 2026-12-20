"""REL2 speed budget: warm timings (3 runs each, through the preview URL). Usage: python e1_tests/rel2_speed.py [--tower ID] [--project ID] → markdown rows."""
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def timed(o, method, path, budget, label, runs=3, **kw):
    getattr(o, method)(path, timeout=120, **kw)  # warm
    ts = []
    for _ in range(runs):
        t = time.perf_counter()
        r = getattr(o, method)(path, timeout=120, **kw)
        ts.append(time.perf_counter() - t)
        assert r.status_code == 200, (path, r.status_code, r.text[:200])
    worst = max(ts)
    print(f"| {label} | `{method.upper()} {path.split('?')[0]}` | {statistics.median(ts) * 1000:.0f} ms | {worst * 1000:.0f} ms | {budget * 1000:.0f} ms | {'✅' if worst <= budget else '❌'} | {len(r.content) // 1024} KB |")
    return worst


o = client_for("owner@vvinterio.test")
sid = db.present_sessions.find_one({"ended_at": None, "family_id": {"$exists": True}, "unit_id": {"$ne": None}}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])["id"]
vv = db.present_sessions.find_one({"ended_at": None, "id": arg("--sid", "42762828a734")}, {"_id": 0, "id": 1}) or {"id": sid}
VV = arg("--project", "ffc6b02ece33")  # Veena Vatika (604+ customers)
tower = arg("--tower") or max(db.units.distinct("tower_id", {"site_id": VV}), key=lambda t: db.units.count_documents({"tower_id": t}))
model = db.models.find_one({"spaces.2": {"$exists": True}}, {"_id": 0, "id": 1})["id"]
project = VV
asset = db.assets.find_one({"variants.large": {"$exists": True}}, {"_id": 0, "id": 1})["id"]
print("| Screen | Call | Median | Worst | Budget | OK | Size |\n|---|---|---|---|---|---|---|")
timed(o, "patch", f"/present/{vv['id']}", 0.7, "Present chapter switch", json={"chapter": "inspiration"})
timed(o, "get", f"/vv/models/{model}", 1.5, "Studio model page")
timed(o, "get", f"/vv/customers?project={VV}", 1.5, f"VV Customers ({db.projects.count_documents({'kind': 'family', 'project_scope': VV})})")
timed(o, "get", f"/vv/towers/{tower}", 1.5, f"Tower page ({db.units.count_documents({'tower_id': tower})} flats)")
timed(o, "get", f"/vv/projects/{project}/flat-picker", 1.5, "Flat picker")
timed(o, "get", f"/hrt1/{vv['id']}/heart", 0.7, "Heart")
timed(o, "get", f"/media/{asset}/large", 0.2, "Image viewer step (large, cached)")
timed(o, "get", f"/book2/{vv['id']}/draft.pdf", 20, "Draft book PDF", runs=1)

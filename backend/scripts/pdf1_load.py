"""PD1.6: PDF1 load check — /api/health p95 while a 100-page tscheck PDF is processed (JRN-988, Q-1383), 3 timed 40-page jobs (Q-1380),
and the SPEC1 guard around it all (films, links, plans, meetings, fit results, placements… 0 changed).
python scripts/pdf1_load.py → memory/product/pdf1/load.json"""
import asyncio
import json
import os
import sys
import time
import uuid

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(HERE, "e1_tests"), os.path.join(HERE, "scripts")]
import httpx  # noqa: E402
from conftest import client_for  # noqa: E402
from pdf1_helpers import make_pdf  # noqa: E402
from spec1_helpers import cat, society  # noqa: E402
import spec1_guard  # noqa: E402


def p95(xs):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(0.95 * len(xs)))], 1)


def health():
    t = time.perf_counter()
    httpx.get("http://localhost:8001/api/health", timeout=30)
    return (time.perf_counter() - t) * 1000


def run(o, tid, pdf, name, during=None):
    t0 = time.time()
    j = o.post(f"/spec-pdf/tower/{tid}", files={"file": (name, pdf, "application/pdf")}).json()
    while (s := o.get(f"/spec-pdf/jobs/{j['id']}").json()["job"])["status"] not in ("done", "failed"):
        if during is not None:
            during.append(health())
            time.sleep(0.2)
        else:
            time.sleep(0.5)
    return {"id": j["id"], "status": s["status"], "pages": s["pages"], "seconds": round(time.time() - t0, 1), "counts": s["counts"], "mb": round(len(pdf) / 1e6, 1)}


def main():
    o = client_for("owner@vvinterio.test")
    S = society(o, f"pdf-load-{uuid.uuid4().hex[:4]}", towers="T1", flats=("101",))
    tid = S["towers"]["T1"]
    own = {S["sid"], tid, S["flats"]["T1"]["101"]}
    loop = asyncio.get_event_loop()
    own |= set(loop.run_until_complete(spec1_guard.db.units.distinct("layout_id", {"id": {"$in": list(own)}})))
    time.sleep(5)
    a = loop.run_until_complete(spec1_guard.snap(own))
    base = [health() for _ in range(30)]
    during = []
    big = run(o, tid, make_pdf(pages=100, seed=7), "tscheck load 100 pages.pdf", during)
    trials = [run(o, tid, make_pdf(pages=40, seed=20 + k), f"tscheck 40 pages {k + 1}.pdf") for k in range(3)]
    d = o.get(f"/spec-pdf/jobs/{trials[0]['id']}").json()
    o.post(f"/spec-pdf/jobs/{trials[0]['id']}/add", json={"ids": [c["id"] for c in d["pages"][0]["candidates"][:2]], "category_id": cat(o, "Bed")["id"]})
    b = loop.run_until_complete(spec1_guard.snap(own))
    res = {"p100": big, "health": {"baseline_p95_ms": p95(base), "during_p95_ms": p95(during), "calls_during": len(during), "p95_increase_ms": round(p95(during) - p95(base), 1)},
           "p40": {"trials": trials, "seconds": max(t["seconds"] for t in trials)},
           "guard": {"collections": spec1_guard.GUARD, "changed": [c for c in spec1_guard.GUARD if a[c] != b[c]], "excluded": "the load check's own new tscheck society"},
           "note": "Generated tscheck PDFs (2 photos + banner + icon per page). A real ~30 MB vendor catalogue is the Owner's human check."}
    json.dump(res, open("/app/memory/product/pdf1/load.json", "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("health", "guard")}), big["seconds"], [t["seconds"] for t in trials])


if __name__ == "__main__":
    main()

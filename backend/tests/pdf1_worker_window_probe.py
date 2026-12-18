# PDF1 worker exit-window probe: upload at various delays after the worker becomes idle; measure time to done without polling
import sys
import os
import time
sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/e1_tests")
from test_pdf1_iter86_fixes import DB, login, client, upload, make_pdf, wait  # noqa
import uuid

c = client(login("owner@vvinterio.test"))
r = c.post("/sim/societies", json={"name": f"tscheck-pdf1-probe-{uuid.uuid4().hex[:5]}", "city": "Pune"})
sid = r.json()["id"]
c.post(f"/sim/societies/{sid}/towers", json={"names": "T1"})
tid = c.get(f"/sim/societies/{sid}").json()["towers"][0]["id"]
for delay in [float(x) for x in sys.argv[1:]]:
    a = upload(c, tid, "tscheck probe-a.pdf", make_pdf(pages=1, seed=7))
    while DB.pdf_jobs.find_one({"id": a["id"]})["status"] != "done":
        time.sleep(0.05)
    time.sleep(delay)
    b = upload(c, tid, f"tscheck probe-{delay}.pdf", make_pdf(pages=1, seed=8))
    t0 = time.time()
    st = None
    while time.time() - t0 < 25:
        st = DB.pdf_jobs.find_one({"id": b["id"]})["status"]
        if os.environ.get("POLL"):
            c.get(f"/spec-pdf/tower/{tid}")
        if st == "done":
            break
        time.sleep(0.2)
    msg = f"delay {delay}: {st} after {time.time() - t0:.1f}s (no polling)"
    if st != "done":
        d = wait(c, b["id"], secs=30)
        msg += f" -> with job polling: {d['job']['status']} at {time.time() - t0:.1f}s"
    print(msg, flush=True)

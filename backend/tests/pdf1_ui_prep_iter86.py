# PDF1 iter86 UI prep: tscheck society, a non-ASCII named PDF (done) and a PDF marked failed (for 'Run again')
import sys
import time
import uuid
sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/e1_tests")
from test_pdf1_iter86_fixes import DB, login, client, upload, make_pdf, wait  # noqa: E402

c = client(login("owner@vvinterio.test"))
sid = c.post("/sim/societies", json={"name": f"tscheck-pdf1-ui86-{uuid.uuid4().hex[:5]}", "city": "Pune"}).json()["id"]
c.post(f"/sim/societies/{sid}/towers", json={"names": "T1"})
tid = c.get(f"/sim/societies/{sid}").json()["towers"][0]["id"]
a = upload(c, tid, "tscheck Häfele — 2026 ₹ catalogue.pdf", make_pdf(pages=2, seed=11))
b = upload(c, tid, "tscheck failed catalogue.pdf", make_pdf(pages=3, seed=12))
wait(c, a["id"]); wait(c, b["id"])
DB.pdf_jobs.update_one({"id": b["id"]}, {"$set": {"status": "failed", "error": "Processing stopped: Test. Upload the PDF again."}})
print(tid, a["id"], b["id"])

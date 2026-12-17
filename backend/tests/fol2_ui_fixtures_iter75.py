# FOL2 UI fixtures (iteration 75): prints numbers for silent (note), silent2 (callback), today (callback today), overdue.
import sys
from datetime import timedelta

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/e1_tests")
from test_fol2_notes_iter75 import CB, DB, client_for, ok, silent_quote, today  # noqa: E402

c = client_for("consultant@vvinterio.test")
out = {}
for k in ("note", "cb", "today", "overdue"):
    fid, q = silent_quote(c, f"fol2-ui75-{k}")
    out[k] = (q["number"], fid)
for k, d in (("today", 1), ("overdue", 1)):
    n = ok(c.post(f"/quotations/{out[k][0]}/follow-up-notes", json={"chip": CB, "callback_on": (today() + timedelta(days=d)).isoformat()}))
    DB.followup_notes.update_one({"id": n["id"]}, {"$set": {"callback_on": (today() - timedelta(days=0 if k == "today" else 2)).isoformat()}})
for k, (num, fid) in out.items():
    print(k, num, fid)

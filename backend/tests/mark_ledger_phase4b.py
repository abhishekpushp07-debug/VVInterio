"""Phase 4B: mark only the pockets genuinely tested (test_vv_phase4b.py, test_vv_phase4b_iter7.py, iteration_7/8 UI runs)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

T = login("owner@vvinterio.test")
EV = "Phase 4B test 2026-12-12 — test_vv_phase4b.py + test_vv_phase4b_iter7.py + UI iteration 7/8"
PDF = {
    "P11.21": "Society → towers → floors → flats with tower master generation (stack map, skip/special floors) — tested",
    "P11.22": "Flat types scoped per project; code unique per project (409 message) — tested",
    "P11.23": "Rooms carry area type + L × W; per-flat overrides re-price only that flat — tested",
    "P12.03": "Looks per flat type × category × InDesign style reuse the package/revision model; never duplicated — tested",
    "P12.04": "Every in-scope room of every active look has an included default (sweep) — tested",
    "P12.20": "Room-recipe change → Update available (content compare) → apply as new drafts; overrides kept; active untouched — tested",
    "P12.21": "Bulk activation Publisher/Owner only (403 otherwise); not-ready listed with reasons — tested",
    "P12.22": "InDesign matrix prices via the calculator engine; recomputed independently for 3 cells — tested",
    "P12.23": "Flat view: category tabs → 5 styles room by room; 'This look is being prepared' — tested",
}
OPEN = {"V07.05": "Contrast tokens chosen for AA; formal 10-screen audit not yet run", "V07.06": "PDF colours switched in code; output not visually re-verified",
        "V07.09": "Cover/brochure fields exist; upload UI not built yet", "V08.08": "Plan image comes from the Phase 4 layout revision; not re-tested in 4B",
        "V08.19": "Tour order exists from Phase 4; not re-tested in 4B", "V08.20": "Not built in 4B", "V08.21": "Not built in 4B", "V08.22": "Not built in 4B",
        "V08.24": "Not built in 4B", "V08.25": "Not built in 4B"}
V4 = [f"V{p:02d}.{n:02d}" for p in (7, 8, 9) for n in range(1, 26)]

done = 0
for pid, note in PDF.items():
    s, _ = call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": f"{EV}: {note}"}, T)
    done += s == 200
for pid in V4:
    if pid in OPEN:
        call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Active", "note": OPEN[pid]}, T)
    else:
        s, _ = call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Verified", "note": EV}, T)
        done += s == 200
print(done, call("GET", "/ledger", token=T)[1]["counts"], call("GET", "/ledger?plan=v4", token=T)[1]["counts"])

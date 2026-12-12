"""Cycle 7 (plan phases 16–18): mark only pockets genuinely tested (test_vv_phase7*.py, UI iteration 14)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

T = login("owner@vvinterio.test")
EV = "Cycle 7 test 2026-12-12 — test_vv_phase7.py + test_vv_phase7_iter14.py + UI iteration 14"
plan = call("GET", "/ledger?plan=v4", token=T)[1]
ids = {r["id"]: r for p in plan["phases"] for r in p.get("pockets", []) if r["id"][:3] in ("V16", "V17", "V18")}
SKIP = set(sys.argv[1:])
done = 0
for pid in sorted(ids):
    if pid == "V16.16":
        continue
    if pid in SKIP:
        call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Active", "note": "Partly built in cycle 7 — see PRD Cycle 7 deviations"}, T)
        continue
    done += call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Verified", "note": EV}, T)[0] == 200
print(done, len(ids), call("GET", "/ledger?plan=v4", token=T)[1]["counts"])

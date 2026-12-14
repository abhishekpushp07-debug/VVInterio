"""Cycle 6 (plan phases 13–15): mark only pockets genuinely tested (test_vv_phase6*.py, UI iterations 12–13)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

T = login("owner@vvinterio.test")
EV = "Cycle 6 test 2026-12-12 — test_vv_phase6.py + iter12/iter13 + UI iterations 12–13"
VERIFIED = [f"V13.{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 21, 22, 23, 25)]
VERIFIED += [f"V14.{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25)]
VERIFIED += [f"V15.{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 21, 22, 23, 24, 25)]
ACTIVE = {"V13.16": "Compare shows up to 3 styles room by room; single-area picker not in the chapter yet",
          "V13.24": "Alt text on images and keyboard-reachable buttons; full keyboard / screen-reader audit pending",
          "V15.17": "Grid renders 48 items quickly in UI tests; formal 5-trial timing not recorded"}
PDF = {"P16.18": "Compare up to 3 styles side by side, room by room — tested", "P16.21": "Room-by-room tour of a style before choosing — tested",
       "P16.22": "One style chosen per family flat, revision pinned — tested", "P17.07": "Alternatives = approved for the category AND the look's level — tested",
       "P17.11": "Included option kept; Restore included — tested", "P17.20": "Single 'Use in my flat' action into the family's selection — tested",
       "P19.11": "Apply to rooms… lists matching rooms — tested", "P19.12": "Already-matching rooms flagged, others offered — tested",
       "P19.16": "Restore one included choice — tested", "P19.18": "Two-device edits rejected: 'Updated on another device — reload' — tested"}
done = 0
for pid in VERIFIED:
    done += call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Verified", "note": EV}, T)[0] == 200
for pid, note in ACTIVE.items():
    call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Active", "note": note}, T)
for pid, note in PDF.items():
    done += call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": f"{EV}: {note}"}, T)[0] == 200
print(done, call("GET", "/ledger", token=T)[1]["counts"], call("GET", "/ledger?plan=v4", token=T)[1]["counts"])

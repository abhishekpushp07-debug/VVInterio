"""Cycle 5 (plan phases 10–12): mark only pockets genuinely tested (test_vv_phase5.py, test_vv_phase5_iter9.py, UI iteration 9)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

T = login("owner@vvinterio.test")
EV = "Cycle 5 test 2026-12-12 — test_vv_phase5.py + test_vv_phase5_iter9.py + UI iteration 9"
VERIFIED = [f"V10.{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)]
VERIFIED += [f"V11.{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 10, 14, 18, 22, 23, 25)]
VERIFIED += [f"V12.{n:02d}" for n in (1, 2, 3, 4, 6, 7, 11, 13, 14, 22, 25)]
ACTIVE = {"V10.11": "Move-in month captured; urgency not yet", "V11.09": "TV keeps last screen on network errors and polls every 500 ms; drop/reconnect not formally tested",
          "V11.11": "Light tokens chosen for AA, reduced motion honoured; TV audit not run", "V11.15": "Stage is vector/text; image preloading arrives with InDesign chapter (cycle 6)",
          "V11.16": "Light TV stage sized with vw/vh; tuning on a real TV pending", "V11.17": "Skeletons, toast + undo, soft loaders done; like counter / badge in cycle 6",
          "V12.05": "API stores project / style / area / category tags; UI exposes category + area only", "V12.10": "Featured done; manual ordering not yet"}
BLOCKED = {f"V12.{n}": "Needs the owner's Google OAuth client (GOOGLE_YT_CLIENT_ID / GOOGLE_YT_CLIENT_SECRET); code path built, not testable without it" for n in range(15, 22)}
PDF = {"P15.02": "Members with decision-maker flag — tested", "P15.11": "Flat attached via quick flat entry (Project → Tower → number) — tested",
       "P15.13": "Per-room In scope / Later / Out — tested", "P15.16": "Retained furniture per room — tested",
       "P16.06": "Film thumbnail (poster) shown; youtube-nocookie iframe loads only on click — tested",
       "P16.11": "Show on TV → 6-digit code valid 10 min, single use — tested", "P16.12": "TV token reads an allowlisted state (no budget, phone, brief, notes) — tested",
       "P16.15": "End TV session / End meeting revoke pairing → TV back to pairing — tested",
       "P16.25": "Presentation state is server-side; Start presenting resumes the last chapter — tested"}

done = 0
for pid in VERIFIED:
    done += call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Verified", "note": EV}, T)[0] == 200
for pid, note in ACTIVE.items():
    call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Active", "note": note}, T)
for pid, note in BLOCKED.items():
    call("PATCH", f"/ledger/{pid}?plan=v4", {"status": "Blocked", "note": note, "reason": note}, T)
for pid, note in PDF.items():
    done += call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": f"{EV}: {note}"}, T)[0] == 200
print(done, call("GET", "/ledger", token=T)[1]["counts"], call("GET", "/ledger?plan=v4", token=T)[1]["counts"])

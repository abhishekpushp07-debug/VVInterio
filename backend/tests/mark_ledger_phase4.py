"""One-off: record Phase-4 ledger evidence for pockets actually tested (iteration 5 + test_vv_phase4*.py)."""
from smoke_api import call, login

E = "Phase 4 test 2026-12-12 (testing agent iteration 5, test_vv_phase4.py + test_vv_phase4_extended.py): "
V = {
    "P04.18": "required slot without a default blocks package activation with the slot listed.",
    "P04.20": "package revisions carry applies_to_layout_revs; units on a non-applicable layout revision resolve 'Not applicable' with no new defaults.",
    "P11.01": "Aranya Heights found by name and aliases 'Aranya'/'AH'.", "P11.02": "floors ordered by explicit sequence G, UG, 1…11, Ref, 12…22.",
    "P11.03": "unit number '0502' stored and shown as text.", "P11.04": "Sharma Residence (house) and Northline Advisory (office) have no flat number.",
    "P11.05": "search '502' asks for a tower before showing B-502.", "P11.06": "BHK groups hold several layout keys (4/7/7/7).",
    "P11.07": "uploaded plan creates a new revision showing source and orientation; earlier revisions kept.",
    "P11.08": "Provisional plan banner 'Provisional plan — not measured'.", "P11.09": "unit assignment to a revision; coverage counted per revision.",
    "P11.10": "mirrored unit blocks package use until explicitly verified.", "P11.11": "pins stored as 0–1 fractions; unchanged through zoom 1×→2×→1×.",
    "P11.12": "L05 rev 2 keeps 15 stable room IDs; five bedroom beds resolve independently.", "P11.13": "rename BR03 keeps its ID and original name.",
    "P11.14": "tour reorder leaves pin coordinates unchanged.", "P11.15": "shared wall W01 references LIV and DIN.", "P11.16": "variance recorded on wall W01 with author.",
    "P11.18": "measurement saved as Estimated even when Measured requested; 'Confirm as measured' records who.",
    "P11.19": "project variant created; parent L05 unchanged.", "P11.20": "assign preview shows before/after and affected project choices before confirm.",
    "P11.21": "528 seeded units: 462 mapped + 66 unmapped.", "P11.22": "25 layouts × 3 themes = 75 grid cells.",
    "P11.23": "each grid cell shows rooms-with-views coverage and a direct action.", "P11.25": "project keeps pinned layout revision; mapping change raises a review flag.",
    "P12.01": "theme label renamed while code stays (references intact).", "P12.03": "second package for L05 × Modern refused: 'A package already exists for this layout and theme'.",
    "P12.04": "copy structure to another theme previews, then copies; options not approved for the target are not transferred.",
    "P12.08": "every hotspot has a matching text control.", "P12.09": "Supplied / Optional / Decorative marked; Decorative props not estimated.",
    "P12.11": "slot eligible list only shows designs of the slot's families approved for the theme.", "P12.13": "side tables shown as '1 pair (2 pieces)'.",
    "P12.14": "eligible alternatives exclude width/hand/material misfits.", "P12.15": "FOY 'Accent bench (extra)' deliberately empty, no charge.",
    "P12.16": "width checks in mm (≤ 1,800 mm wardrobe slot).", "P12.17": "left-hand slot excludes right-hand designs.",
    "P12.18": "material constraint excludes unsupported finishes (excluded count shown).", "P12.19": "kitchen run components shown as part of the line, no second line.",
    "P12.20": "eligible alternative count per slot.", "P12.21": "three-theme readiness lists missing work per room.",
    "P12.22": "preview with B-502 shows every room's included default with no clicks (~22 ms).",
    "P12.23": "activated revision immutable (409); Publisher-only activation; new projects pin it.",
    "P12.24": "compare highlights changed defaults.", "P12.25": "project upgrade lists conflicts and applies only after all are confirmed.",
    "P19.01": "out-of-scope room shows no supply.", "P19.02": "retained bed suppresses supply for that slot only.",
    "P19.03": "omission shown as Omitted, distinct from untouched; required kitchen run cannot be omitted.",
    "P19.04": "compatible replacement shown as Replaced.", "P19.05": "untouched slots read 'Included · Modern'.",
    "P19.06": "components name their parent line.", "P19.07": "counts/pairs/sets with visible piece conversion.",
    "P19.20": "change log records before/after, actor and IST time.", "P19.21": "stable line keys (e.g. BR02:bed) on screen and in the frozen digest.",
    "P19.22": "retained list shows owned pieces with new supply 0.", "P19.23": "five beds reconcile: 3 included + 1 replaced + 1 retained.",
    "P19.24": "estimator lines give 4 supplied beds.", "P19.25": "frozen digest returns identical content and sha256 on repeated reads.",
}

if __name__ == "__main__":
    T = login("owner@vvinterio.test")
    for pid, note in V.items():
        s, d = call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": E + note}, T)
        if s != 200:
            print(pid, s, d)
    print(len(V), call("GET", "/ledger", token=T)[1]["counts"])

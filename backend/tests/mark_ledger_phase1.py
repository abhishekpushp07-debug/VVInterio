"""One-off: record Phase-1 ledger evidence for pockets actually tested (iteration_1 + main-agent smoke)."""
from smoke_api import call, login

E = "Phase 1 test 2026-12-12 (testing agent iteration_1 + main-agent smoke): "
VERIFIED = {
    "P01.01": "dry run verifies sha256 09d8ca05…7ab1 and 161,157,297 bytes; one-byte-changed copy refused with 'Source file does not match the manifest' (409).",
    "P01.02": "/api/openapi.json lists every route; sweep of all routes without session returns 401 + correlation reference.",
    "P01.04": "sign-in, library grid, item detail checked at 390/768/1024/1440 — no horizontal scroll, targets ≥44px.",
    "P01.05": "baseline pytest tests/test_vv_phase1.py 19/19 pass; smoke_api.py clean.",
    "P01.08": "fictional 'VV Interio Test Studio' + 8 role accounts seeded; sign-in shows studio name and role.",
    "P01.09": "outbound email/SMS disabled; adding an employee writes only to the in-app Test outbox.",
    "P01.14": "every failure returns {error:{status,code,message,reference}} + X-Correlation-ID; no private fields.",
    "P01.21": "800 pockets seeded from pocket_ledger_800.csv under 32 phases, all Pending at creation.",
    "P02.01": "studio name edited and saved; sidebar header shows the new name after refresh; empty name refused.",
    "P02.07": "employee added with role + branch; list shows both; outbox note states the exact role and branch.",
    "P02.10": "revoking Asha made her live session return 401 on the next library read; re-sign-in refused.",
    "P03.01": "dry run displays source path, byte count and sha256 before any write.",
    "P03.03": "sources parsed as literal data only (JSON build data, json.raw_decode of the ceiling data object, byte offsets for WebP); no page script executed.",
    "P03.06": "core arrays mapped; reconciliation shows source = imported for every family.",
    "P03.07": "8 VV_PHOTO_CATALOGUE collections imported with their source family names.",
    "P03.08": "23 VV_FAMILY_REGISTRY groups mapped; all 46 families reconcile (1,536 items).",
    "P03.09": "original string IDs kept unique per family; beds:01 and beds:REF both present.",
    "P03.10": "raw source JSON and dimension text (planningSize / mattress base) shown on item detail.",
    "P03.11": "3,605 WebP data URIs located at the manifest offsets; fragment hints match build data.",
    "P03.13": "finished views lead as hero; raw views sorted last (beds:01 hero = Isolated finished).",
    "P03.14": "beds joined via vvIsolatedBeds + ASSETS sheets; benches via BENCH_SPEC; beds:01 and benches:vv-bench-01 open with all views.",
    "P03.16": "checklist 14 groups / 50 questions stored with ordered answer options and family links.",
    "P03.20": "legacy labels stored as family aliases; search 'Entry: bench' resolves Benches items.",
    "P03.21": "reconciliation accounts for exactly 1,536 source keys; 0 unresolved itemIndex rows.",
    "P03.22": "import interrupted at item writing (attempt 1) and resumed (attempt 2) from stored images: 0 duplicate images, 1,536 items.",
    "P03.23": "second and third identical imports report 0 new items and 0 new images.",
    "P06.01": "free pack data separates 96 room photos, 42 base-colour maps and 16 models.",
    "P06.04": "reference detail shows PDF page and source landing page; R012 is the ceiling detail 'Curved cove with integrated recessed lights'.",
    "P06.05": "free library re-import created 0 new asset IDs.",
    "P06.06": "room references shown photo-first in a grid.",
    "P06.07": "filter Modern + Sofa sets shows R002–R009 (8 references).",
    "P06.08": "reference dialog shows the full frame with object-contain (no crop).",
    "P06.09": "search 'curved cove' finds R012.",
    "P06.10": "source chip 'PxHere / Wikimedia Commons • CC0' with credit and landing-page link.",
    "P06.14": "every room reference labelled 'Illustrative reference'; R007/R024/R033 also 'Inspiration'.",
    "P08.01": "T001–T042 load under their surface group (T001 White Oak Veneer / Cabinetry).",
    "P08.02": "swatch caption 'Base colour map — match a physical sample before specifying' on every swatch.",
    "P08.06": "16 glTF entries MESH01–MESH16 listed with path, 'File not supplied' and Poly Haven link (registry listing only).",
}
BLOCKED = {
    "P06.02": "Free asset pack zip/manifest.json not supplied; images extracted from the master PDF instead. Missing input: the pack files.",
    "P06.03": "Pack file hashes refer to the unsupplied asset pack files; PDF-extracted images cannot match them. Missing input: the pack files.",
    "P01.03": "Legacy CSV and leaflet export samples were not supplied. Missing input: sample exports from the legacy catalogue.",
}

if __name__ == "__main__":
    T = login("owner@vvinterio.test")
    for pid, note in VERIFIED.items():
        s, d = call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": E + note}, T)
        print(pid, s, d.get("status"))
    for pid, note in BLOCKED.items():
        s, d = call("PATCH", f"/ledger/{pid}", {"status": "Blocked", "note": note}, T)
        print(pid, s, d.get("status"))
    print(call("GET", "/ledger", token=T)[1]["counts"])

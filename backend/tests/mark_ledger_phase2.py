"""One-off: record Phase-2 ledger evidence for pockets actually tested (iterations 2-3 + main-agent smoke)."""
from smoke_api import call, login

E = "Phase 2 test 2026-12-12 (testing agent iterations 2-3, pytest test_vv_phase2_studio.py + test_vv_phase2_iter3_retest.py, main-agent smoke): "
VERIFIED = {
    "P04.01": "Add category while viewing Modern opens with the Modern placement prefilled and editable.",
    "P04.02": "parent select updates the breadcrumb 'Design studio / <parent> / <name>' before saving.",
    "P04.03": "typing 'Sofa' suggests Sofa Slipcovers, Sofa Cushions, Sofas & Sectionals; aliases and stable key saved.",
    "P04.05": "empty category saved as Draft with 0 designs and 'Add first design'; absent from client preview.",
    "P04.06": "one canonical category with Modern + Royal placements (one ID, two placements).",
    "P04.07": "Office-only 'TEST P2 Office Desks' hidden in Modern Home preview, shown in Office preview.",
    "P04.08": "rooms include/exclude per placement; matrix shows Living visible and other rooms hidden.",
    "P04.09": "Royal label renamed to 'Royal writing bureau'; Modern preview label stays 'Desk niche'.",
    "P04.10": "placement matrix 3 themes x 11 rooms with visible / hidden / empty cells.",
    "P04.11": "text, choice list, number (unit/min/max) and switch fields added at runtime; editor form changes immediately.",
    "P04.12": "Width -50 rejected: 'Width must be at least 300 mm'; 5000 rejected: 'Width must be at most 3000 mm'.",
    "P04.13": "'Chaise hand' required only when Shape = Sectional (missing flag appears for Sectional, not Straight); switch On/Off conditions work.",
    "P04.14": "Internal 'Supplier cost' value hidden from Consultant/Publisher/Front desk on item + design APIs, absent from client preview and helper cards.",
    "P04.16": "Fixed supply category hides Replace and API refuses replacement.",
    "P04.21": "drag reorder and keyboard up/down buttons produce the same saved sibling order.",
    "P04.22": "clone creates a Draft branch incl. child categories; copied designs keep their image assets (rights/audience unchanged).",
    "P04.23": "merging a duplicate keeps the old category ID resolvable as an alias (old URL opens the target).",
    "P04.25": "Publish tree creates numbered version; Restore in one action, categories added later become Retired (not deleted).",
    "P05.01": "Add design dialog inside the category shows 'Theme: Modern · Room: Living' and the design stores that context.",
    "P05.02": "Take photo (capture=environment) and Choose files both offered; file selection works independently of the camera input.",
    "P05.03": "untitled design created as Draft; approval refused until a title is added.",
    "P05.04": "600x900 portrait and EXIF orientation-6 JPEG stored upright; shown untrimmed (object-contain/natural) in editor and detail.",
    "P05.05": "Details dialog shows file name, uploader, IST time and SHA-256; original kept in private object storage.",
    "P05.06": "batch tray shows per-file progress bar, cancel and state for each file.",
    "P05.08": "files sharing a design code (FLI-01_*, FLI-02_*) grouped into one design each; counts '4 files / 3 designs'.",
    "P05.09": "failed file retried individually with 'Retry this file'; successful files not re-uploaded.",
    "P05.10": "failed-row CSV report lists file name, error and remedy.",
    "P05.13": "focal point click updates object-position (e.g. 20% 80%) on widescreen and phone crops.",
    "P05.14": "caption and alt text saved per view; library detail hero uses the alt and shows the caption.",
    "P05.15": "replacement kept pending beside the untouched original; original stays in version history.",
    "P05.16": "finish variant 'Oak' added to a design; one card exposes its configurations.",
    "P05.17": "view assigned to Oak; variant chip shows only matching views in editor and client preview.",
    "P05.18": "sample references show 'Sample not verified' until ticked verified.",
    "P05.19": "dimension chip shows 'Approximate' or 'Measured' explicitly; default is Approximate.",
    "P05.20": "Unknown rights + Showroom/Public refused with 'Rights must be confirmed before release'; approval also blocked.",
    "P05.21": "where-used list shows design, view role, variant and approved placements for an image.",
    "P05.22": "Replace uploads a new pending version; previous version remains in history and can be restored.",
    "P05.23": "Versions dialog compares current and replacement side by side.",
    "P05.24": "client screen 16:10, phone 9:16 and PDF 1:1.414 crop previews shown before approval.",
    "P05.25": "approving replacement for Modern only changes the Modern placement (override); Royal keeps the original.",
    "P10.11": "approval refused with 'Add a form description first' until a form is entered (legacy and studio).",
    "P10.12": "design approved for Modern appears in Modern preview only, not Royal; sofas:1 approved independently.",
    "P10.15": "readiness panel lists per-theme reasons; only Publisher/Owner can approve (others 403).",
}

if __name__ == "__main__":
    T = login("owner@vvinterio.test")
    for pid, note in VERIFIED.items():
        s, d = call("PATCH", f"/ledger/{pid}", {"status": "Verified", "note": E + note}, T)
        print(pid, s, d.get("status"))
    print(call("GET", "/ledger", token=T)[1]["counts"])

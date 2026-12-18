# VV1 handoff — Veena Vatika foundation (Phase 1 of plan_present2)

## State (20 Dec 2026)
- Module: Studio → Today → **Veena Vatika** (`/vv`), tower page `/vv/towers/:tid`, Settings → **Focus project** (`/settings/focus-project`, Owner).
- The real Veena Vatika project is **not created** — first visit shows "Create Veena Vatika" (Owner only) → site kind development (`vv1: true, focus: true`) + towers Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48, no flats.
- Focus project: `db.vv1_settings {id: "focus", on}`; missing = ON. ON → Studio home shows the project card first; Present HomePicker lists and preselects it.

## Data (additive; existing hierarchy)
- `sites` (vv1, focus, test_only for "tscheck…" names) · `towers` (vv1, code = NAME upper, name, target, seq) · `floors` via sim1.floor_doc · `units` (vv1, number = code, label TOWER-code, vv_key for case/space-insensitive uniqueness, floor / floor_id or None = "Floor not set", flat_type, batch for paste Undo; remove = soft delete `deleted_at`).
- Walkthroughs: `tours` (vv1, type Walkthrough, health/embed from a live https probe) + `tour_links` (kind tower / project, level general, vv1). Auto walk = `<root>?view=walk&auto=1`, Gallery = `<root>?view=gallery` (tour1.VIEWS).
- Log: `vv1_log` (kind create/add/paste/edit/remove/type/link/rename/focus/undo, by, at; paste has unit_ids + undo_until 30 days).
- "In use" = any unit_id in projects (family), present_sessions, quotations, deals, sel_shares, fav_shares, share_links, measurements, plan_files.

## API (`backend/vv1.py`, prefix /api/vv)
GET `` · POST `/projects` · GET/PATCH `/projects/{sid}` · PATCH `/towers/{tid}` · GET `/towers/{tid}` · POST `/towers/{tid}/flats` · POST `/towers/{tid}/paste/preview` · POST `/towers/{tid}/paste` · PATCH/DELETE `/flats/{fid}` · POST `/towers/{tid}/flat-type` · PUT `/towers/{tid}/walkthrough` · PUT `/projects/{sid}/walkthrough` · GET `/projects/{sid}/changes` · POST `/changes/{cid}/undo` · GET/PUT `/focus`.
Over target → 409 `over_target` with "<Tower> already has N of N — add anyway?" (or "would have"), resend with `confirm_over`.

## Tests
- `e1_tests/test_tscheck_vv1.py` 11 passed (own tscheck project, cleaned up; asserts the real project count is unchanged).
- Tester iteration_93: all flows pass except "Add anyway" UI refresh → fixed (flats.jsx settled flag) and re-verified by screenshot.
- Guard: `scripts/vv1_guard.py` → `guard_diff_before_after_tests.json` unchanged (VV1 + MBR6/VIBE suites). The later SIM1/CUS1/P4/TOUR1 regression run left its own tscheck fixtures and TOUR1 bumps the Atelier open counter (pre-existing behaviour of those suites).
- UI tests on the live preview: never click "Create Veena Vatika"; use `POST /api/vv/projects {"name":"tscheck …"}` and `/vv?project=<id>`.

## Next (Phase 2 MOD1)
Model flats + spaces on top of these towers (flats store only model_id).

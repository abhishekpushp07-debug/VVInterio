# MOD1 handoff — Model flats + spaces (Phase 2 of plan_present2)

## Structure (NEON-ready, self-contained)
- Backend: `backend/vv1.py` (Phase 1) + `backend/mod1.py` (Phase 2); later phases add their own `backend/<phase>.py` (prefix /api/vv). Frontend: `frontend/src/pages/vv/` only.
- Hooks into existing code (minimal, named): `server.py` (router registration) · `fm1.tours_for_unit` (+ model level, flats without model unchanged) · Phase 1 hooks (nav config, StaffRoutes, Home focus card, HomePicker focus).
- **Adapter / resolver for every later phase:** `mod1.pack(fid)` = GET `/api/vv/flats/{fid}/pack` → walkthrough (with `open` in the default mode), gallery, plans 2d/3d, spaces — each with `source` flat | model | tower | project.

## Data
- `models` {id, site_id, tower_id, ref_unit_id, name, flat_type, spaces[{id,name,order,size_l,size_w,unit ft|m}], walkthrough{url,ok,message,default_mode,tour_id}, gallery_url, plan2d/plan3d{name,ext,path (Object Storage original),asset_id (thumbnails),content_type,size}, status draft|confirmed, archived, deleted_at, test_only}.
- `units.model_id` only (apply never copies files/items — proved by test). Model walkthrough = tours + tour_links kind "model"; a flat's own walkthrough = tour_links kind "flat"; own gallery = `units.vv_gallery_url`.
- `vv1_log` kinds model / apply (prev map for Undo 30 days). `vv1.used()` now treats a model's reference flat and flats on a model as in use (Remove + paste Undo keep them).

## Checklist (pluggable)
`mod1.CHECKS` rows {key, missing, required, ok(model)} — Phase 2: spaces (required for Confirm), walkthrough, gallery, 2D, 3D. Phase 3/4 append pattern / product minimums.

## Tests / evidence
- `e1_tests/test_tscheck_mod1.py` 8 passed + VV1 11 (tscheck project, removed after). Apply 144 flats < 3 s; pack < 0.3 s; 0 new docs in assets / plan_files / tours / tour_links / spec_items / films on apply.
- Tester iteration_94 (1 HIGH: paste Undo removed model flats → fixed) + iteration_95 retest 6/6.
- Guard `scripts/vv1_guard.py mod1_before → mod1_after` unchanged (VV1 + MOD1 suites).
- Note: `archive_residue.py` archives tscheck sites at the end of a pytest session — a UI test project must be un-archived (or re-created) before UI testing.

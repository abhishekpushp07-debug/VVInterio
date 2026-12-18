# PAT1 handoff — Patterns per space (Phase 3 of plan_present2)

## Structure
- Backend `backend/pat1.py` (prefix /api/vv), frontend `src/pages/vv/patterns.jsx` (cards, sheet, upload) + `patternRows.jsx` (model rows, shared section).
- Plugs into MOD1 only via `mod1.CHECK_HOOKS` (min 3 per space → Confirm gate / "Needs attention · …" on confirmed models) and `mod1.PACK_HOOKS` (patterns inside `spaces.list[i].patterns` of `GET /api/vv/flats/{id}/pack`, hidden ones left out, `default` marks the In walkthrough one). Undo via `vv1.undo` kind `patterns` → `pat1.undo_items`.

## Data — `vv_items` (Phase 4 adds kind "product" to the same collection)
{id, kind "pattern", site_id, tower_id, owner_kind model|tower|project, owner_id, space_id (model) / space_key (lower name, for shared), asset_id (media.make_asset: original + thumbnails in Object Storage), file, title, notes, order, hidden_units[], archived_at, deleted_at, replaced_from}.
- Default mark per model space: `models.pattern_defaults.{space_id}`; none → first in order is flagged `first` ("First pattern").
- A space shows own items then tower then project shared ones, capped at 10.
- Refusals: HEIC/HEIF (ext or ftyp header) → "Save it as JPG"; unreadable → "Not a picture"; past 10 → "<Space> already has 10 patterns".

## Tests / evidence
- `e1_tests/test_tscheck_pat1.py` 6 passed; 10 × ~3 MB JPG upload < 20 s (API); pack with 8 spaces × 10 patterns < 0.3 s.
- Tester iteration_96: 26/27 — undo toast wording fixed; shared cards on a model page are read-only except In walkthrough + flat chips; labels/arrows fixed for touch; tower Recent changes refresh after shared upload; Needs attention gets a warning icon.
- Guard `pat1_before → pat1_after` unchanged (now also covers spec_items + assets).
- UI tester projects: name them "uitest …" (test-only, never swept by archive_residue); archive_residue also skips VV sites made in the last hour.

## Open (optional)
- A shared upload is not warned when a matching model space is already full (only the first 10 show on that model).

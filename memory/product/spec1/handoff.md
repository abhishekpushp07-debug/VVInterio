# SPEC1 handoff

Builder notes for P23 (see plan_master.md). Read requirement.md and journeys.md first.

## Design
- Backend `backend/spec1.py`, router `/api/spec`. Collection `spec_items`; pictures are `assets` docs made by `media.make_asset("spec1", …)` (Object Storage, thumb/card/large webp), served by `/api/media/{asset_id}/{variant}`.
- Item: `id` (sp-…), `place_kind` project|tower|flat, `place_id`, `site_id`, `tower_id`, `asset_id`, `sha256`, `category_id`, `room_id` (CAT1 tag ids — labels are always read live), `level` any|minimal|modern|luxe, `caption`, `private` (default False), `hidden_flats` [unit ids], `archived_at`.
- Hides live on the item (`hidden_flats`), never on `units` — so `units.sim_hidden` and the SIM1 media hides are untouched.
- Inheritance: flat items + its tower's + its project's (meetings.KINDS: flat 0 < tower 2 < project 3). Same photo (sha256) placed twice shows once, most specific wins. Beautiful personal homes (site `personal-homes`) take only their own items; project/tower uploads there are refused.
- HEIC: only if `pillow_heif` is importable (it is not installed) — otherwise refused with a plain message. No new packages.
- Rights: write Owner/Designer; read also Consultant/Front desk; signed-out 401.

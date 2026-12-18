# SUPA2 handoff (P40)
- Backend `backend/supa2.py` (prefix /api/storage/supabase/trial): GET "" state · POST /start /stop /keep{on} · GET /files (?landed_on=&type=) · GET /files.csv · POST /check · POST /drop-site/{site_id} (test-only sites).
- Switch: `supa1.switches()["new_uploads"]` = trial running or kept_on (computed on every upload, so the end time switches back without a timer). Manual switch API stays but is off and unused by the UI.
- Folders: keys `preview/…` (request host ends with EXPERIENCE_PREVIEW_HOST_SUFFIX), `live/…` (any other host), `local/…` (localhost); tests `tscheck/local/…`.
- Reads of Supabase files use `/object/authenticated/…`; integrity checks add a cache-buster (Supabase's CDN can serve an overwritten object for ~60 s).
- Real preview trial: started 18 Dec 2026 17:33:48 UTC (23:03 IST), ends 25 Dec 2026 17:33:48 UTC (23:03 IST).
- Fixture: `cd /app/backend && python e1_tests/uitest_supa2_fixture.py` (uploads via the preview URL: 6 patterns incl. 5×5 MB timing, 1 product, 1 plan → 33 rows) / `--drop` (only its own Supabase files + records).

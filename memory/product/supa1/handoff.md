# SUPA1 handoff (P39)
- U1 done: `backend/supa1.py`, routes `/api/storage/supabase/health` (GET) and `/verify` (POST), Owner only. Reads SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY from env by name; key never returned or logged.
- Bucket `vv-assets` created (private, no bucket-level limit so the plan limit applies).
- Plan per-file limit measured: 52,428,800 bytes (50 MB) — Supabase refuses a bucket limit above the plan's. Only Marine-1080p.mp4 (83,956,951 B) exceeds it → stays on Emergent (never split / re-encoded).
- Tests: `e1_tests/test_tscheck_supa1.py` (real bucket, tiny tscheck/ object deleted immediately; only tscheck/ may ever be deleted).
- Owner decision (18 Dec): NEW project pjmqdgsylfsnjfrmohhc (us-east-1); no migration now. Switches in `supa1_state{id:"switches"}` both OFF: `new_uploads` (VV uploads + SYNC1 imports → Supabase, Emergent copy kept, any failure → Emergent), `mirror` (POST /mirror/{collection} returns 409 while off). Toggle new uploads in Studio → Asset sync → storage panel, or PUT /api/storage/supabase/switches.
- Adapter: `supa1.put_bytes/put_file/read`; `sb://vv-assets/<key>` paths are read by `storage.get_object` (every existing reader works). Per-file records in `store_files` (store, bucket, path, bytes, sha256, project_ref, emergent_path, reason).
- Media routes are unchanged (stream from the sha256 disk cache; Range/ETag/MIME as before). Signed URLs are only used by the health round trip for now.
- Moving project (e.g. Mumbai): change SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY, Check connection (re-measures the limit per project), then Mirror; records of the old project read from their Emergent copy.
- Tests: requests from 127.0.0.1 with `X-VV-Test: tscheck` (added by backend/conftest.py) write under tscheck/; conftest sweeps tscheck/ objects + records at the end.

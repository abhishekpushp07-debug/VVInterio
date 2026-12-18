# SUPA1 handoff (P39)
- U1 done: `backend/supa1.py`, routes `/api/storage/supabase/health` (GET) and `/verify` (POST), Owner only. Reads SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY from env by name; key never returned or logged.
- Bucket `vv-assets` created (private, no bucket-level limit so the plan limit applies).
- Plan per-file limit measured: 52,428,800 bytes (50 MB) — Supabase refuses a bucket limit above the plan's. Only Marine-1080p.mp4 (83,956,951 B) exceeds it → stays on Emergent (never split / re-encoded).
- Tests: `e1_tests/test_tscheck_supa1.py` (real bucket, tiny tscheck/ object deleted immediately; only tscheck/ may ever be deleted).

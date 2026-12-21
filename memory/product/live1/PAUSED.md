# LIVE1 paused (21 Dec, for VB2 by Owner priority)

Done (backend, tested: e1_tests/test_tscheck_live1.py, 7 passed):
- P0: jobs_pause deleted. LIB1 worker is live-only (idle in preview by design). Trash archiving restarted (scripts/trash_tidy.py now honours the disk guard + jobs_pause). HJ2 collect NOT restarted: its run finished at its deadline (21 Dec 00:30), hj switch OFF, ₹662.65 of ₹849 stop. It needs a new run decision.
- P1: /api/live1/missing (report, de-duplicated, server read check), list, count, mark gone (media_missing).
- P3: /api/live1/reupload/{asset} (same id + source_key, new rev paths, variants regenerated, inventory path follows, media cache dropped) + undo (live1_reuploads).
- P5: /api/live1/setup (+ looked, dismiss; build version = source hash or APP_BUILD).
- P7/P9: lib1_import.py staged job (download → read → copy → crops → boards → woa), lock, ≤1 s progress, stage rollback + Ref, resume, undo job, restart resume (server startup). Endpoints /api/lib1/live/bundle/import-job, …/resume, undo-job/{batch}.
- Snapshot P1: memory/product/live1/snap_p1.json (scripts/live1_audit.py; --diff at P11).
- Fixture: e1_tests/uitest_live1_fixture.py (live1-missing-1/2, live1-inv-missing, live1-heart-1, 600 inventory rows, fixture_bundle.json).

To do on resume: P2 SafeImg staff variant + report call; P4 Studio Missing pictures page + home banner; P6 Live setup page + auto-show; P8 progress UI on LibraryImport (switch the apply to the job); P10 layouts/roles; P11 diff, shots, tester_facts.
Finding: some real-path pat1 assets (e.g. f5e96f0e…) 502 — their Supabase objects are gone (pre-existing); LIVE1's Missing pictures list will surface them.

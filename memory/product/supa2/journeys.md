# SUPA2 journeys (all earlier journeys stay valid)

- JRN-1387 · steps: Owner opens Studio → Asset sync → Storage, taps "Start 7-day trial" · expected: panel shows "Trial on · ends <date IST> · 7 days left"; switch shows ON.
- JRN-1388 · steps: with Supabase unreachable (test), Owner taps "Start 7-day trial" · expected: "Supabase not reachable — trial not started"; switch stays OFF.
- JRN-1389 · steps: during trial, upload a pattern image, a product image, a model plan · expected: each appears at original quality; 3 rows in "Where files landed" with landed on "Supabase", correct type/project, size, time IST, "Backup ✓".
- JRN-1390 · steps: during trial, upload while Supabase write fails (test) · expected: upload still succeeds; row shows "Emergent fallback" with the reason; Studio warning shows.
- JRN-1391 · steps: during trial, add a file over 50 MB via sync import (test) · expected: row "Emergent – over 50 MB"; file plays.
- JRN-1392 · steps: read totals; filter by "Supabase" then by type "Pattern" · expected: totals match row counts; filtered list shows only matching rows and count.
- JRN-1393 · steps: tap "Check trial files" · expected: "<n>/<n> OK"; a deliberately damaged test copy shows its name, and that file is still shown from backup with "Served from backup".
- JRN-1394 · steps: tap "Download CSV" · expected: CSV has one line per row with all columns.
- JRN-1395 · steps: trial end time passes (test clock) · expected: new uploads land on Emergent; panel shows "Trial ended" with "Keep Supabase on" / "Keep off"; earlier Supabase files still display.
- JRN-1396 · steps: Owner taps "Stop trial now" · expected: next upload lands on Emergent; switch OFF.
- JRN-1397 · steps: Consultant / signed-out open trial routes · expected: 403 / 401; Consultant never sees the panel.
- JRN-1398 · steps: check stored paths · expected: preview files under `preview/` in vv-assets; no existing asset copied; Mirror still OFF (409); Marine still 61 files from Emergent.
- JRN-1399 · steps: drop the PAT1/PROD1 fixtures · expected: only their Supabase files and records are deleted; other trial rows remain.
- JRN-1400 · steps: search responses, page bundle and logs for the service-role key · expected: 0 hits.
- JRN-1401 · steps: open panel at 390 px · expected: no clipped text, no sideways scroll.
- JRN-1402 · steps: after verification · expected: real preview trial running, ends 7 days from start.

# REL1 journeys (all earlier journeys stay valid)

- JRN-1496 · steps: open each Present chapter and each InDesign/Inspiration sub-tab on a fixture VV flat at 1024 px, 5 times · expected: p75 first meaningful paint ≤ 1.0 s each; TV mirror ≤ 2 s.
- JRN-1497 · steps: open a 60-card grid and the large viewer · expected: grid uses thumb/card variants with lazy loading, ≤ 2.5 MB for the first screen; viewer shows the original, never upscaled.
- JRN-1498 · steps: seed the 528-flat load fixture (Aqua 48, Marine 144, Olive 144, Pearl 72, Aries 72, Orion 48; 6 models) · expected: pack/inspo/hub/copy-preview p75 ≤ 800 ms; Present chapters within budget; Coverage loads.
- JRN-1499 · steps: run the lightness audit · expected: 0 duplicated stored files; flats hold references only.
- JRN-1500 · steps: run the privacy audit over Present, TV, share, book, PDF and public APIs on fixtures · expected: 0 prices, 0 cross-family items, 0 flat codes on TV/share, 0 secrets.
- JRN-1501 · steps: run the role audit · expected: every write route refuses roles outside its list (401/403), with a table of routes × roles.
- JRN-1502 · steps: compare the AI ledger before and after the full backend suite · expected: 0 new paid calls.
- JRN-1503 · steps: check labels on Copy preview, Coverage, Used in · expected: "1 flat" / "n flats" correct everywhere.
- JRN-1504 · steps: from Welcome, reach every chapter and sub-tab; use Back from Options/viewer/sheets · expected: ≤ 2 taps each; Back returns to the same spot.
- JRN-1505 · steps: view empty states in Pattern, Specific, Inspirational, hub, Coverage, Copy history · expected: one calm style, one short line, no technical words.
- JRN-1506 · steps: read rel1/production_pack.md · expected: lists the new modules, any one-time data changes, settings OFF in production (Experience, Supabase trial, Mirror, paid AI), Veena Vatika not yet created, rollback note.
- JRN-1507 · steps: read rel1/signoff.md · expected: 15–25 tick items covering Welcome → Summary, Veena Vatika studio, Copy, Asset sync, TV, phone width.
- JRN-1508 · steps: run the deployment health check · expected: result reported; nothing deployed.
- JRN-1509 · steps: run the full backend suite · expected: green, or each failure listed as pre-existing with a reason.
- JRN-1510 · steps: before/after REL1, compare real families' selections/versions/shares and the Supabase trial · expected: unchanged.

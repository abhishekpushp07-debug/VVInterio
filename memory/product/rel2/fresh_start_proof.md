# Fresh start (FRESH1) — throwaway-database proof, 20 Dec 2026

Run on a separate Mongo (127.0.0.1:27019, db `fresh_proof`), a full copy of preview. The preview and real databases were never touched. Script: `backend/e1_tests/fresh1_proof.py` (it refuses to run on anything else).
On the copy, the `uitest VVC1` society was renamed "Veena Vatika" (test_only false) so it could stand in for the real project.

| Check | Result |
|---|---|
| Consultant: GET preview / POST run | 403 / 403 |
| Wrong phrase / ticking the locked VV society | 400 / 400 |
| Preview | groups customers 9,963 · meetings 7,106 · books 207 · money 508 · demo 14 (ticked) · staff 281 (not ticked); 58 of 60 societies ticked; Veena Vatika (221 flats) and Beautiful personal homes (built-in) locked as Kept |
| Run (defaults) | 21,790 records saved to the restore point (object storage), then removed: phase done, 21,790 / 21,790 |
| After wipe | families, meetings, hearts, books, quotes, leads, TV links all 0; Veena Vatika still 221 flats; 2 Owner accounts kept; society lists show only Veena Vatika + Beautiful personal homes |
| Design library | 43 society shells kept as hidden library holders (kind library, archived) because flat types / designs / specs / pattern items live under them; library counts identical before vs after (layouts, layout_revs, packages, package_revs, fit cards/layouts/kits, looks, boards, room styles, pictures, eng0 pictures, items, vv_items, hj_items, guides, tours, films, stored files, assets, specs, plans, PDF jobs, themes, tags, categories) |
| InDesign for a VV flat | same before and after: type "1 BHK · S02" with 72 designs; 50 InDesign types to choose from (labels still show their society, e.g. "2 BHK Type A · Green Meadows"); 3,599 designs across all types |
| VV meeting on a fresh customer after the wipe | add customer with a VV flat → present → designs 24, inspiration 282, vibe 35, colours 27, WoA 41 aisles, Jewels 14 → ♥ 200 → draft book 200 + draft PDF 200 (application/pdf) → end 200 → 1 meeting logged; identical to the same flow before the wipe |
| Restart (every seed/importer step, with VV_SEED_TEST_ACCOUNTS=1) | no demo society, flat, family or test account came back (counts identical); marker present |
| Restore | done; every collection restored (e.g. families 1,503, leads 1,242, meetings 1,275+) with 0 conflicts |
| Compare | all 427,836 pre-wipe documents present and byte-identical (BSON hash), except 1 `counters` doc (the family number moved on when the post-wipe customer was added); records created after the wipe were kept (1 family, 1 meeting, 1 heart, 1 undo, 1 audit row); marker cleared |

Family-scoped plan uploads (`plan_files` scope family, 74) are customer data and go with Customers; their stored files stay.

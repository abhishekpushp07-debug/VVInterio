# LIB1 — seed facts for the independent tester (preview, 2026-12-20)

Paid switch `lib1` is OFF. No test may make a paid call. Do not deploy and do not touch /app/mobile.

## Logins
- Owner: owner@vvinterio.test (Meera Kapoor). Password = SEED_STAFF_PASSWORD in backend/.env (see /app/memory/test_credentials.md).
- Designer: designer@vvinterio.test (Kavya Iyer), same password.

## Board facts
- Board with its own crops: **MB-444**, with 20 crop sources. Also MB-518 (18) and MB-344 (16).
- Flagged board: **MB-062**, flag "item list doesn't match picture". It gets no crops and its items stay a Need a look.
- One crop with several source boards (pHash/CLIP collapse keeps one file with all its boards):
  - Inventory id `32374416dd5cff42bec657688227aad0c5e1953b15a5c25ab6e7310975250af3`, "Quartz worktop", category countertop.
  - Stored asset `2af505c7-d0f7-5295-8356-1b0702c95dd6`.
  - Source boards: MIN-13, MIN-09, MB-079 (db.lib1_crops2.sources).

## Hidden rows (never on customer surfaces or in aisles)
- off_topic: `c643079d9bc4eeca232a76ef293733352100d26a41bef516d36166607029097a`, an architecture/corridor photo.
- technical: `6eda8bc1c65cce7ab9c7f6f46c11f0fbe5729077f9167abf96cdfe19e686aef8`, "Perimeter Cubby Base" (CAD/detail sheet).
- Test data: 63 rows titled TEST_ / TEST_UI have kind `test` and are in no aisle.

## Counts
- Coverage line (GET /api/lib1/coverage): **20,538 images · 17,667 filed · 2,871 need a look**.
- Taxonomy: 54 categories (GET /api/lib1/taxonomy). New this pocket: Swings & jhoolas (Living, Balcony, Foyer). Ottoman is relabelled Stools & poufs.
- Taxonomy aisles: 47 (GET /api/lib1/aisles). Board crops in aisles: 808. low_res crops (short side under 200 px) are never aisle cards.
- The 48 existing WoA aisles (items family_name) are unchanged.

## Studio image-library searches that return crops
- GET /api/lib1/search?q=jhoola → "Carved swing (jhoola)", source Board crop v2.
- GET /api/lib1/search?category=Coffee%20table&q=slate → 6 results, all Board crop v2 (Slate-top / Slate coffee table).
- Search hides collapsed duplicates (dup_of) and gate-rejected crops.

## UI fixture
- `python e1_tests/uitest_audit1_fixture.py` now makes its own exact-ID older-shape family "uitest Veena Vatika audit older family". It is registered in test_registry with tag `audit1-older`, and its Present URL is in the output under `older.present`.
- The seeded Anita Kapoor family (c2e14e50a00b) is no longer handed out. Leave it untouched.
- TEST WRITE GUARD: local (127.0.0.1) non-GET requests may only change families / selections / versions / meetings listed in test_registry. Anything else gets a 409.

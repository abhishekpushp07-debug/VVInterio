# LIB1 — seed facts for the independent tester (preview, 2026-12-20)

Paid switch `lib1` is OFF. No test may make a paid call. Do not deploy and do not touch /app/mobile.

## Logins
- Owner: owner@vvinterio.test (Meera Kapoor). Password = SEED_STAFF_PASSWORD in backend/.env (see /app/memory/test_credentials.md).
- Designer: designer@vvinterio.test (Kavya Iyer), same password.

## Board facts
- Unflagged board with board-crop thumbnails on listed items: **MB-444**. Its poster picture is flagged, but its vibe-board picture is not, so the board-level `flag` is null. 4 listed items show thumb.how = "board crop" (thumb.key crop:…), and `pictures` lists both pictures.
- Board with seen_products: **MB-518**. 15 seen products (dining tables, chairs, pendants). It is flagged because ALL its pictures are flagged (it has only the poster), so no listed-item crops. Each has key, title, category, rooms, thumb (low_res allowed) and confidence.
- Flagged board: **MB-062**. Both its pictures are flagged, so GET /api/lib1/boards/MB-062/items → `flag: "item list doesn't match picture"`. Its items get no crops; its 7 seen_products are still listed.
- One crop with several source boards (pHash/CLIP collapse keeps one file with all its boards):
  - Inventory id `32374416dd5cff42bec657688227aad0c5e1953b15a5c25ab6e7310975250af3`, "Quartz worktop", category countertop.
  - Stored asset `2af505c7-d0f7-5295-8356-1b0702c95dd6`.
  - Source boards: MIN-13, MIN-09, MB-079 (db.lib1_crops2.sources).

## Hidden rows (never on customer surfaces or in aisles)
- off_topic: `c643079d9bc4eeca232a76ef293733352100d26a41bef516d36166607029097a`, an architecture/corridor photo.
- technical: `6eda8bc1c65cce7ab9c7f6f46c11f0fbe5729077f9167abf96cdfe19e686aef8`, "Perimeter Cubby Base" (CAD/detail sheet). The other "Perimeter Cubby Base" row, lib:774cf… (source Board, on 30 boards), is a product render of the cubby bed base, not the drawing (CLIP 0.35 to it). It is a STAFF decision: Bed, rooms Master bedroom / Bedroom / Kids room, audited in lib1_audit as "CTO on Owner authority" (it outranks the AI's Storage).
- Hidden kinds are propagated to near-duplicates (pHash ≤8 or CLIP ≥0.95; same title + same source only when the picture also looks alike): 35 more rows hidden (meta.method "hidden like …"). Report: lib1/hide_propagation.json.
- Test data: 63 rows titled TEST_ / TEST_UI have kind `test` and are in no aisle.

## Counts
- Coverage line (GET /api/lib1/coverage): **20,775 images · 18,460 filed · 2,315 need a look** (iteration 141). It moves as live pictures arrive; at 23:2x it was 20,816 · 18,460 · 2,356.
- Taxonomy: 54 categories (GET /api/lib1/taxonomy). New this pocket: Swings & jhoolas (Living, Balcony, Foyer). Ottoman is relabelled Stools & poufs.
- Taxonomy aisles: 47 (GET /api/lib1/aisles). Board crops in aisles: 808. low_res crops (short side under 200 px) are never aisle cards.
- The 48 existing WoA aisles (items family_name) are unchanged.

## Studio image-library searches that return crops
- GET /api/lib1/search?q=jhoola → "Carved swing (jhoola)", source Board crop v2, method **rule** (an automatic free re-file into Swings & jhoolas).
- GET /api/lib1/search?category=Coffee%20table&q=slate → 6 results, all Board crop v2 (Slate-top / Slate coffee table).
- Search hides collapsed duplicates (dup_of) and gate-rejected crops.

## UI fixture
- `python e1_tests/uitest_audit1_fixture.py` now makes its own exact-ID older-shape family "uitest Veena Vatika audit older family". It is registered in test_registry with tag `audit1-older`, and its Present URL is in the output under `older.present`.
- The seeded Anita Kapoor family (c2e14e50a00b) is no longer handed out. Leave it untouched.
- TEST WRITE GUARD: local (127.0.0.1) non-GET requests may only change families / selections / versions / meetings listed in test_registry. Anything else gets a 409.

## LIB1-W: LIB1 in the one World of Aesthetics (/woa/menu, /woa/items, /woa/items/{key}, and the meeting WoA tab)
- Meeting to open WoA: family **ce72df703e85** ("uitest audit family"), session **00e833171af2**. Older-shape family **470ed08153df**, session **b3c7cdd5bdc3**. The fixture is idempotent: `python e1_tests/uitest_audit1_fixture.py` reuses them (lib1/uitest_audit1_fixture.json); `--reset` recreates them. Open /present/00e833171af2 → Inspiration → tab "World of Aesthetics" (data-testid p3-tab-woa). Staff WoA: /woa.
- One crop key: **crop:0172856d0968f6eec304311c2f42d0658d182c93ea6816d7e60b5130080ccb74** ("Coffee table", From the Cinnamon Oak vibe, board MB-198, aisle coffee). In the meeting its card key is item:crop:….
- New aisle key: **lib1:lights** (Lights, 210 cards: pendant, chandelier, table/floor lamp, sconce, ceiling light). Others: lib1:rug, lib1:mirror, lib1:wall_art, lib1:planters, lib1:curtains, lib1:vases, … (22 new, each with ≥6 cards).
- Existing aisle with crops: **coffee** (Coffee Tables). Its 26 old members come first, in their old order, then the LIB1 members (meeting group c:coffee table).
- 1,717 LIB1 WoA cards (808 board crops). 19 existing aisles gained members; none lost any (before: woa_members_before.json / woa_menu_before.json).
- Owner switch: GET/PUT /api/woa/lib1-switch {on}. Default ON. OFF gives exactly the old menu and aisles. In the Studio it is the "Board products & library" toggle on the WoA bar (data-testid woa-lib1-switch). Rebuild (free): POST /api/woa/lib1-rebuild.
- public_safe: library cards when their own picture is Public with rights; crops only when every source board picture is (8 cards today).
- Tests: e1_tests/test_tscheck_lib1w.py (6) — old members a subset and first, hidden kinds never, heart crop + Undo (guest and meeting), switch OFF identical, warm ≤800 ms.

## Precedence and diff reports
- Order: staff > AI > rule (automatic free decisions) > CLIP > metadata. refresh_tags applies it, and a further refresh changes 0 rows.
- Every bulk pass (pass 1, refresh_tags, fix2, hide-propagate, CLIP recheck, restore) saves a before/after report (id → kind, category, method) in lib1/diffs/. Each report counts changed rows with an AI or staff decision.
- Read-only check: 266 rows have an AI decision. 263 follow the AI, 3 have a staff decision on top, 0 break precedence.

## LIB1-LIVE (built; idle in preview)
- GET /api/lib1/live/status shows the switch (OFF in preview), this month's spend of ₹200 (warning ₹160) and the queue. POST /api/lib1/live/ingest runs free metadata and queues new items. POST /api/lib1/live/read-now/{id} is the Owner's Read now. GET /api/lib1/live/queue lists what waits.
- Bundle: POST /api/lib1/live/bundle/export, then /bundle/import {bundle, dry_run: true} first, then dry_run false (returns a batch), and /bundle/undo/{batch}.
- Studio → Image library shows a "Live reader" line (data-testid lib1-live-line) and Read now buttons. Studio → AI has a lib1_live row with a ₹200 cap.
- Tests: e1_tests/test_tscheck_lib1live.py. It covers cap, queue-not-drop, switch, Read now, the bundle round trip (throwaway DBs vvtest_lib1live_a/b, dropped after), production boot without torch, and the refusal in test requests.

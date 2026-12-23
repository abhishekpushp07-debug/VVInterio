# LIVE3 · tester facts (23 Dec)

## Walkthrough (F-95)
- `present2/Welcome.jsx` has a new `WalkBar`: a slim bar (h-14) above the walkthrough. The VV logo is at the left (`<bar>-logo`) with the project · tower name beside it (`<bar>-name`, one line, truncates with "…"). The Full screen button sits at the bar's right.
- The walkthrough iframe sits below the bar (`WALK_BELOW_BAR`), so nothing of ours lies on the walkthrough. The top-right `p2-welcome-logo` is removed.
- Bars: Welcome uses `p2-welcome-names`, Your home uses `p2-home-names` and TV uses `tv-p2-names`.
- Proof: session 6082519799f4 (uitest FIX1 · Olive, the real Olive site), Welcome, at 390/768/1024/1280/1920 and in full screen.
  - Logo∩name = 0 and our elements∩iframe = 0 px².
  - The full-screen button over the iframe = 0, top-right logo count = 0 and page overflow = 0.
  - The walkthrough's own 2D mini-plan is fully visible (screenshot).
  - The session chapter was restored to indesign afterwards.

## Home Jewels (F-96)
- Rows:
  - Each category is one horizontal row (`jewels-aisle-<key>`, first 12 cards) with "Show all (N)" (`jewels-showall-<key>`).
  - Show all opens the grid (`jewels-grid`, data-count = N) with the breadcrumb "Home Jewels › <Category>" (`jewels-crumbs`) and ‹ Back. The hero is hidden in Show all.
  - Browser Back and ‹ Back return to the rows at the same scroll position (7234 → 7234 at 1280).
- Category chips: `jewels-cat-<key>` and `jewels-cat-all`. A chip shows that category as one row with Show all. The old Grid toggle (an unbounded list) is gone. Changing room resets the chip and Show all.
- Order (hj3 `best_first`): Pinterest-reviewed and any non-free source (Owner uploads) come before Unsplash/Pixabay/Wikimedia, then score, then newest. Rows with 0 jewels are not sent.
- Speed: rows no longer pre-load the large image for every card, so they use small images.
  - The first 9 row images rendered in 1.1 s, including page load (1280).
  - Cards in view showed 0 blank and 0 stretched.
- TV (read-only):
  - It shows the first 2 rows (up to 9 cards each) with "Show all (N)", the aisle in focus as one row, and the tablet's Show all as a grid of 12 with "Home Jewels › <Category> N".
  - Focus keys are jewel_aisle and jewel_all. At 1920: 0 broken, 0 overflow.
- Unchanged: hearts, ⓘ, the room filter, the Show Pinterest jewels switch and the full-screen viewer.
- Fixture: session 5de46e07c8b8 (tscheck Meas family). Whole home = 845 jewels (832 published + uitest).

## Proof
- `e1_tests/test_tscheck_live3.py` (3 tests, 0 AI) plus hj3, meas1_tv, pre1, p5_tv_fixes, rel2_health and rel3_meeting_media: 24 passed.
- Jewel and heart snapshot (`live3/snap_before.json` → `snap_after.json`, `scripts/live3_snap.py`): 845 jewels and 386 hearts, with 0 changed, 0 gone and 0 new.

## Expo (/app/mobile, not touched): what the phone app would need
- The present walkthrough screen: the same top bar (logo + name, ellipsis) above the WebView, with no top-right logo.
- Home Jewels: horizontal FlatList rows per category, a "Show all (N)" grid screen with breadcrumb and Back that keeps the scroll offset, category chips, and the best-first order. The order already comes from /api/hj3/{sid}/store.

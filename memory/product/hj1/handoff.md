# HJ1 handoff — paused 19 Dec 2026, 17:00 UTC (safe point)

**State:** no HJ job running; AI switch `hj` OFF; last run (#21) stopped cleanly between Unsplash windows. All code committed.

## Counts
- Ready **465** · held 11 (retired "Key holders & hooks") · rejected 42,627 · approved 0 (Owner has not reviewed yet).
- Sources of ready: Pixabay 249 · Unsplash 203 · Wikimedia 13 · Openverse 0.
- Ready per category (Must ≥ 20, target 25, keep ≤ 30):
  vases 30 · diyas 30 · planters 30 · trays 30 · bookends 30 · baskets 30 · lamps 29 · wall shelves 29 · wall art 25 · boxes 25 · sconces 24 · clocks 24 · mirrors 23 · frames 20 · **rugs 18 · wall hangings 17 · jhoomar 16 · pendant 13 · wall plates 13 · brass urli 9**.
- Gap to Must: 35 more in total (≥ 500) — rugs 2, wall hangings 3, jhoomar 4, pendant 7, wall plates 7, brass urli 11.
- Duplicate pairs (pHash ≤ 6) 0 · missing licence/credit 0 · disallowed source 0.

## Spend
- AI ₹544.59 of ₹1,000 shared cap (12,129 checks, Gemini 2.5 Flash). Working stop ₹700 (root decision) → ₹155 left for HJ1, ₹300 kept for HJ2.
- Unsplash-first mode costs ≈ ₹0.3 per ready picture; Pixabay is exhausted at this bar (≈ ₹4 per ready), Wikimedia Commons (Quality images) ≈ 0 yield, capped at 15 AI checks per category per run.

## Quality
- Strict bar (owner: "perfect"): beauty ≥ 8, fit ≥ 7, whole item visible, no dark / macro / mockup / people / text / commercial / outdoor / deity.
- Contact sheet `/app/memory/product/hj1/contact_sheet.png` (50 random ready, seed 11): ~6–8 of 50 marginal — fruit in a basket or tray (7, 30, 49), Fabergé eggs under boxes (24), a double-height hall chandelier (21), a cluttered desk lamp (27). Next step should add a "food is the subject" flag / words (fruit, apple, orange, breakfast, cake) and re-check.

## Supply notes
- Unsplash demo key = 50 calls an hour (resets on the hour) → ~20–25 ready an hour for the short categories. Short categories get Unsplash first.
- Openverse: app "VV Interio Home Jewels" registered, but stays anonymous (10 searches a day) until the verification email is clicked; registration used owner@vvinterio.test (not a real inbox). Credentials not stored.
- Pexels: owner skipped the key; hj1 adds Pexels automatically if `PEXELS_API_KEY` ever appears.

## Resume exactly
1. `cd /app/backend && nohup python scripts/hj1_run.py --no-bulk > /tmp/hj1_run.log 2>&1 &` (turns `hj` ON, re-checks nothing new, continues Unsplash per category from `hj_categories.us_n`, stops at ₹700 or when every category is ≥ 25; turns `hj` OFF at the end or on SIGTERM).
2. Watch: `python scripts/hj1_check.py` (counts, dupes, legal). When ≥ 500 and every category ≥ 20: `python scripts/hj1_check.py --sheet /app/memory/product/hj1/contact_sheet.png --seed N` and review it.
3. Then E2E: Studio → Home Jewels (Owner approve; Designer hold/reject; others 403; bulk + Undo).

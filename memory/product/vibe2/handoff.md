# VIBE2 handoff — fill the Home vibe photo gap

Read first: requirement.md, journeys.md, ../vibe1/handoff.md. Guard snapshot before VIBE2: `scripts/vibe1_guard.py snap v2_before`.

## V2.1 gap targets (19 Dec) — done
- `python scripts/vibe2_targets.py` (read-only dry compose) → `vibe2/targets.json` + `targets.csv`.
- Target = (level, room, palette family, material family). Palette family = light/dark + the strongest accent colour of the board palette (Lab buckets); material family = the board's first material family in a fixed priority (marble, brass, velvet, fluted, lacquer, walnut, teak, oak, …).
- Score: +1 per board that needs exactly one more room, +0.5 per board needing two; only boards whose own source room passed. Luxe (royal) ranked first, then score.
- 297 boards not composable at start: royal 80 need 3 · 13 need 2 · 17 need 1; modern 52 · 19 · 36; minimal 20 · 18 · 42 (the rest have no usable source room). 104 targets.
- Top Luxe targets: Kids room / Kitchen in light-with-plum, light-with-green and light-with-brown marble boards (5–6.5 each). Top overall: minimal Kids room light-sage (19), minimal Dining / Kitchen light-sage (13 each), modern Kids room dark-sage (10).
- Biggest (level, room) totals: minimal Kids 50.5 · modern Kids 45 · minimal Dining 37.5 · minimal Kitchen 37 · modern Dining 33.5 · royal Kids 22.5 · royal Kitchen 21.5.

## V2.2 free harvest (19 Dec) — done
- `scripts/vibe2_free.py`: plan (55 queries from the top 40 targets) → harvest via pictures_job (Pixabay, Openverse, Wikimedia; pre_approval off; same gates) in the curation venv, niced background → `pick` (VIBE1 pre-filter + dry compose: only candidates a gap board would use) → `sheets` (full-width on-poster crop, 1224×688) → `decide`.
- Harvest: 495 provider calls over the 55 queries (Openverse mostly HTTP errors; Pixabay mostly already in the library or text/people) → 160 new Candidates (batch vibe2_free; pictures_job gates: not-a-room 110, text 77, people 67, licence 29 removed first).
- VIBE1 pre-filter (gate_pic: dated 69, detail shot 27, people 14, unsure room 9, odd 9, …) → 15 passed; dry compose → only 5 would be used by a gap board.
- Eye review at the full-width on-poster crop (1224×688): 1 approved (842e30264ecd modern open kitchen-dining, Wikimedia), 4 rejected (dated lodge living; RISK game-box text ×2 on a museum house; faces in photo frames).
- Compose change (additive): approved vibe boards are frozen (`vibe1_compose.frozen_approved`, used by the worker): they keep their pictures and count first toward usage caps; only a review rejection recomposes one. The 43 VIBE1 boards are untouched (43/43 same render).
- Recompose: +7 Modern boards (MB-048, 051, 068, 070, 074, 358, 361); round 14 reviewed their 2 unreviewed pictures (both ok). Now 50 approved (Minimal 17 · Modern 32 · Luxe 1), 373 Needs more rooms; 7 new posters rendered (spot check in V2.5).
- Free sources cannot fill Luxe Kids/Kitchen/Dining: none of the Luxe targets got a usable free picture. `targets_now.json` re-ranked: top 10 are all Luxe (Kids ×3, Kitchen ×3, Dining ×3, Living).

## V2.3 AI POC
- `vibe2_ai.py`: switch `vibe2` (default OFF; the batch turns it ON and back OFF in `finally`), ledger kind `vibe2_image`, own cap ₹1,500 (refuse + switch OFF if the next call would pass it), refuses under tests even with VV_ALLOW_PAID_TESTS (VV_TESTS set by the root conftest; session fails if vibe2_image rows grow). Same model as MBR5 (gemini-3.1-flash-image-preview), ₹6.16/image estimate.
- `scripts/vibe2_ai_gen.py poc` → 10 images, one per top target, prompted from the target's board that needs only that room (palette, materials, level); credit "AI-made for VV Interio", tags AI-made, style = that board's own style so the composer can use it.
- POC run (19 Dec): 10 images, 10 calls, ₹61.60 (vibe2_image); `vibe2` back OFF after the batch; mbr3/4/5 OFF; MBR spend still ₹1,983.52 (1810 MBR-era ledger rows + 10 vibe2 rows).
- Review at the full-width on-poster crop: **9/10 pass** (gate ≥ 6). Rejected: a2/MB-058 Kids room (green velvet double bed read as an adult bedroom). Samples: `vibe2/poc/` (Kids room, Kitchen, Dining, Living).
- Effect after recompose: the 9 pictures are used 103 times; Luxe went 1 → 22 approved vibe boards (21 of them use POC pictures). Vibe review rounds 15–19 covered the 17 other unreviewed pictures those boards pulled in (4 approved, 13 rejected: faces/figures/deity 6, text/logos/watermark 3, showroom 2, CGI white void 1, dated 1, wrong room 1 — some overlap). 21 new posters rendered.
- Now: 71 approved (Minimal 17 · Modern 32 · Luxe 22), 0 waiting, 352 Needs more rooms. Vibe tests 19/19 (VIBE1 no-spend test now counts non-vibe2 rows). Guard v2_before → v2_poc: room boards, poster renders, designs, choices, selection PDFs unchanged.
- STOPPED for root's go on V2.4 (AI batches to the ₹1,500 cap; stop if running pass rate < 50% after 40). Spot check of the 28 new posters is part of V2.5.

## V2.4 AI batches (root GO 19 Dec, with rules)
- Variety cap (root): an AI-made photo (VIBE2 or MBR) appears on ≤ 6 vibe boards and leads a row on ≤ 3 (`vibe1_compose.AI_CAP / AI_LEAD_CAP`, `caps()`); `frozen_approved` unfreezes any approved board that would push an AI photo over the cap. Rebalance: 12 POC-era Luxe boards recomposed (MB-065, 099, 100, 105, 107, 110, 366, 367, 387, 388, 393, 394; none of the 43 VIBE1 boards) → Luxe 22 → 10 before batch 1.
- Targets: ranked by boards unlocked with Luxe ×2; big targets get up to 3 photos, each prompted from a different board of that target (its own palette, materials, palette family + hero material, "do not default to ivory, gold and navy"); 4 rotating camera views; Kids room prompt = child's scale, study desk, toys, refined (plus a rotating kid feature from batch 2 on, after batch 1 put a teepee in most kids rooms).
- Free repositories: the V2.2 harvest already covered the top-40 targets (incl. all Luxe); none yielded usable Luxe/Kids pictures, so batches go straight to AI.
- Batch 1: 24 images, ₹147.84 → 22/24 pass (rejects: abstract art reading as two faces in profile; a kids room that read as an adult bedroom). Running AI pass rate 31/34. Vibe rounds 21–22: 15 pulled-in library pictures → 4 approved, 11 rejected (deity ×3, face painting, CGI ×2, close-up/top-down ×2, warped, dated ×2). Spot check of VB-MB-107 at full resolution: carved figure statuette on a bedroom console (f50c1cf4a331) → rejected, recomposed.
- After batch 1: 84 approved (Minimal 36 · Modern 33 · Luxe 15), 339 Needs more rooms; VIBE2 spend ₹209.44.

# VIBE2 handoff — fill the Home vibe photo gap

Read first: requirement.md, journeys.md, ../vibe1/handoff.md. Guard snapshot before VIBE2: `scripts/vibe1_guard.py snap v2_before`.

## V2.1 gap targets (19 Dec) — done
- `python scripts/vibe2_targets.py` (read-only dry compose) → `vibe2/targets.json` + `targets.csv`.
- Target = (level, room, palette family, material family). Palette family = light/dark + the strongest accent colour of the board palette (Lab buckets); material family = the board's first material family in a fixed priority (marble, brass, velvet, fluted, lacquer, walnut, teak, oak, …).
- Score: +1 per board that needs exactly one more room, +0.5 per board needing two; only boards whose own source room passed. Luxe (royal) ranked first, then score.
- 297 boards not composable at start: royal 80 need 3 · 13 need 2 · 17 need 1; modern 52 · 19 · 36; minimal 20 · 18 · 42 (the rest have no usable source room). 104 targets.
- Top Luxe targets: Kids room / Kitchen in light-with-plum, light-with-green and light-with-brown marble boards (5–6.5 each). Top overall: minimal Kids room light-sage (19), minimal Dining / Kitchen light-sage (13 each), modern Kids room dark-sage (10).
- Biggest (level, room) totals: minimal Kids 50.5 · modern Kids 45 · minimal Dining 37.5 · minimal Kitchen 37 · modern Dining 33.5 · royal Kids 22.5 · royal Kitchen 21.5.

## V2.2 free harvest — in progress
- `scripts/vibe2_free.py`: plan (55 queries from the top 40 targets) → harvest via pictures_job (Pixabay, Openverse, Wikimedia; pre_approval off; same gates) in the curation venv, niced background → `pick` (VIBE1 pre-filter + dry compose: only candidates a gap board would use) → `sheets` (full-width on-poster crop, 1224×688) → `decide`.

# VIBE1 handoff — Home vibe boards (P28)

Status: VB1 builder-done (dry run reported to root). VB2–VB4 open.

## Model (REQ-1330..1338)
- One vibe board per approved Board library board (`boards` collection=Board library, mb23_status=approved, not hidden): 423 today. Id `VB-<code>` in `db.vibe_boards`.
- Carried exactly from the board: name (title), subtitle, level, palette (mb23_palette), mood_words, story, materials, material_kit (first 6).
- Source room (hero_room; "Living room" → Living) = up to 2 of the board's own credited pictures (mb23_credits + poster_pool) that pass the picture gate and are tagged that room.
- Other rooms in order Living, Master bedroom, Kids room, Kitchen, Dining, Study, Pooja, Balcony; 1–2 pictures each from approved or pre-approved (the pool's "shown" set), credited pictures whose `style` is one of the board's own pictures' styles, ranked by share-weighted ΔE to the board palette (+ usage penalty).
- Each picture once per board (id + pHash ≤ 6); a photo is used on ≤ 20 vibe boards and leads a row on ≤ 8.
- < 4 rooms (or the source room has no usable own picture) → `needs_more_rooms` with the missing core rooms named; never published.
- Picture gate: shown + credited + file + ≥ 900×600 + people ≤ .02 / clip ≤ .15 + text ≤ .05 + odd ≤ .3 + dated ≤ .4 + not_room ≤ .3 + room_conf ≥ .6 + no commercial/people/deity words.

## Run
- `nice -n 10 python vibe1_worker.py compose` (keeps reviews when the picture set is unchanged) · `nice -n 10 python vibe1_worker.py render [N]` (Object Storage asset, measured edge/title/sharp gates; resumable).
- Dry run: `nice -n 10 python scripts/vibe1_dryrun.py MB-206 …` → `vibe1/dryrun.json` + `vibe1/renders/`.
- Guard: `python scripts/vibe1_guard.py snap NAME` / `diff A B` (boards, poster renders, designs, families' choices, frozen selection PDF hashes, ledger calls / mbr spend).

## VB1 dry run (18 Dec)
- 423 boards → 415 would compose, 8 Needs more rooms (their own pictures carry no style tag, so no same-style pictures exist): missing Living 8, Master bedroom 8, Kitchen 8, Dining 8, Kids room 4.
- Rooms per composed board: 4:127 · 5:136 · 6:95 · 7:51 · 8:6. 782 distinct pictures used.
- Planned gates over all 415: 0 edge / title-fit failures. Guard before → after: 0 changed; ledger 1810 / ₹1,983.52.
- First eye look (MB-206): structure right; flaws the VB2 review must catch: a tatami living room on a warm-oak board, a CG white-void bedroom, a dining photo under Kitchen (room tag wrong).

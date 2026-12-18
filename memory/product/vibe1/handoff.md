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

## VB1b — composer tightened (root review of MB-058, 18 Dec)
- Level must match: royal/luxe boards take royal/luxe pictures, minimal → minimal, modern → modern; untagged level only with a strong style match (styles p ≥ .5).
- Style coherence (no AI): material families from the board's materials/furniture/lighting/decor/feature wall vs the picture's detected materials + caption + tags (marble, brass, velvet, fluted, lacquer, mirror/crystal, oak, teak, walnut, linen/bouclé, jute/wool, rattan/cane, leather, stone, concrete, terrazzo, tiles, plaster, glass, wallpaper/silk, terracotta, metal); +2 when the picture was made for this very style. Minimum 1 per picture; a room that cannot meet it is dropped.
- Palette: two-way ΔE (picture → board and every board colour → picture), cap 0.15, so a white room no longer passes a cinnamon board on its cream alone.
- Excluded from non-source rooms: CGI / white void / cut-outs (near-white colourless share ≥ .42, or 3d/render/isolated/cut-out words), detail shots, room_conf < .7, captions naming another room (dining photo tagged kitchen), regional looks (tatami, Moroccan, farmhouse…) unless the board names them.
- Result: 131 would compose (minimal 58 · modern 54 · royal 19), 292 Needs more rooms (missing Kids room 282 · Dining 234 · Kitchen 226 · Master bedroom 147 · Living 144). Rooms per board 4:83 · 5:40 · 6:8. 356 pictures, max 19 uses. Guard 0 changed; ledger 1810 / ₹1,983.52.
- Renders: MB-206 (now Needs more rooms, Balcony only), MB-058 (Needs more rooms: Living, Master bedroom, Dining), MB-004, MB-033 (random minimal), MB-059 (random premium).

## VB2 — review by eye (resumable)
- Tool `backend/scripts/vibe1_review.py`: `next` (round of 60 pictures, picked to complete boards first, sheets of 4 tiles at the exact on-board size 692×461 in /tmp/vb2/), `decide R '{"i": "reason"}'`, `settle` (recompose with rejects, approve boards whose every picture passed), `export` (needs_more_rooms.csv + summary).
- Records: `vibe_picture_reviews` (decision, reason, round), `vibe_rejects` ("*" = never picked again anywhere), `vibe_rounds`.
- Round 1 (18 Dec): 60 pictures → 29 approved, 31 rejected (faces/figure art 4, dated/ordinary 13, CGI 5, hotel/showroom/office 4, readable text 2, clutter/crop/pet 3). After recompose: 1 board approved (VB-MB-099), 112 composed waiting for review, 310 Needs more rooms.
- Content gap export: `vibe1/needs_more_rooms.csv` (310 boards, 1114 missing room rows, with eligible pictures now) and `needs_more_rooms_summary.json` (by level · room; Kids room is the biggest gap at every level).
- Next: round 2+ (`python scripts/vibe1_review.py next`) — ~290 pictures still unreviewed on composed boards.

## VB3 / VB4 (18 Dec)
- API `backend/vibe1.py`: `/api/vibe/boards` (approved + rendered only; facets; note under 12), `/boards/{id}` (credits), `/best?style_id=`, `/best-all`, `/by-board/{code}`, `/codes`, `/boards/{id}/move` + `/moves/{mid}/undo` (Owner/Designer; approved only; undo refuses if moved again since), `/boards/{id}/report` (staff) + `/reports` (Owner), `/pack` + `/pack/import` (Owner, add-only, validated: VB- id, approved, render, rows).
- TV: Present focus `vibe` → TV state `vibe {title, asset_id}` (beats a stale photo viewer); Stage shows the image only.
- UI `frontend/src/pages/vibe1/HomeVibe.jsx`: VibeSection, VibeViewer (portal, full screen; keys captured; fixed close on tablets), VibeBest, SeeWholeHome. Used in Studio /indesign, Present Designs (mode "Home vibe", design aside, Compare), insp1 BoardViewer, Board library cards.
- Level names: minimal / modern / royal shown as Minimal / Modern / Luxe everywhere (poster eyebrow "HOME VIBE · LUXE" from the re-render).
- WoA (World of Aesthetics) has no room-board cards (its cards are product/photo items), so "See the whole home" lives on the room boards in Present Inspiration, the Studio gallery and the Board library.
- Known: colour family facet uses insp1.board_family (accent-driven): Ivory Neo-classical reads "Blues & teals" because its accent is ink navy.

## Root decisions (18 Dec, after VB4)
- CGI rule for remaining rounds (round 1 not re-opened): polished photo-real renders are acceptable; reject white-void, plastic/game-like renders, warped geometry and cut-outs.
- WoA boards: World of Aesthetics → Inspiration boards (/boards, INSP1) and Present → Inspiration → WoA → Boards tab (insp2/WoaInMeeting.jsx line 42) both use insp1 BoardGallery → BoardViewer, which carries "See the whole home". Verified on /boards: MB-099 shows it and opens the vibe viewer; Escape closes only the vibe viewer; MB-206 shows none. Product/photo cards untouched.

- Round 2 (18 Dec, CGI rule: photo-real renders OK): 60 pictures → 26 approved, 34 rejected. After settle: 6 approved boards, 88 composed waiting, 329 Needs more rooms.
- Round 3 (18 Dec): 60 pictures → 34 approved, 26 rejected. After settle: 13 approved boards, 65 composed waiting, 345 Needs more rooms. Stopped here (session budget); resume with `next` (round 4).

## Session status (18 Dec, end of round 3) — RESUME HERE
- Reviewed 180 pictures in total over rounds 1–3: 89 approved, 91 rejected. By kind: dated/ordinary/bare/dim 25 · clutter/pets 15 · awkward crop/close-up/warped 15 · faces/figures 11 · CGI (white-void/plastic/game-like) 10 · readable text/signage 8 · hotel/showroom/office 6 · off-look 1.
- Boards: 13 approved (Luxe 8, Minimal 5, Modern 0), 65 composed waiting for review, 345 Needs more rooms.
- Content-gap export regenerated: needs_more_rooms.csv (345 boards, 1248 missing-room rows) + summary (Kids room ~110 per level is the biggest gap).
- Worker fix: render no longer writes a stale status. It only sets gate_failed, and only when the board's sig is unchanged. (Before, a render started before a settle wrote back old statuses once; settle re-run fixed it.)
- Renders saved: renders/VB-MB-033-minimal-approved.jpg, VB-MB-059-luxe-approved.jpg, VB-MB-107-luxe-approved.jpg (no Modern board approved yet).
- Not done yet: rounds 4+ (~110 unreviewed pictures on the 65 waiting boards, more as boards recompose), then the full-resolution poster spot check of approved boards (≤2 flawed per 60).
- Guard before → now: 0 changed; ledger 1810 / ₹1,983.52. Vibe tests 14/14. tscheck archived (incl. d4830d34e868, 4fc5cb1ce60a, 8fc9f6973a9c).
- Round 4 (18 Dec): 60 pictures → 24 approved, 36 rejected. After settle: 22 approved boards, 54 composed waiting, 347 Needs more rooms.
- Round 5 (18 Dec): 60 pictures → 26 approved, 34 rejected. After settle: 38 approved boards, 36 composed waiting, 349 Needs more rooms.

## Session status (18 Dec, end of round 5) — RESUME HERE
- 300 pictures reviewed over rounds 1–5: 139 approved, 161 rejected. Rejects by kind: dated/ordinary/bare/dim 41 · awkward crop/close-up/odd angle 30 · clutter/pets 29 · faces/figures/people 23 · CGI (white-void/plastic/game-like) 18 · readable text/logos 10 · hotel/showroom/office 9 · off-look 1.
- Boards: 38 approved (Minimal 18 · Modern 11 · Luxe 9), all rendered. 36 composed waiting, 349 Needs more rooms.
- Still to do: round 6 (64 unreviewed pictures on the 36 waiting boards; more may appear after recompose), then the full-resolution poster spot check of approved boards (≤ 2 flawed per 60).
- Content-gap export regenerated: needs_more_rooms.csv (349 boards, 1278 rows) + summary.
- Renders: renders/VB-MB-033-minimal-approved.jpg (Neutral Minimalism), VB-MB-053-modern-approved.jpg (Sage & Stone), VB-MB-107-luxe-approved.jpg (Champagne Luxe).
- Guard before → now: 0 changed; ledger 1810 / ₹1,983.52. Vibe tests 14/14. /api/health and /api/openapi.json return 200. tscheck archived (incl. d4830d34e868, 4fc5cb1ce60a, 8fc9f6973a9c).
- Round 6 (18 Dec): 60 pictures → 27 approved, 33 rejected. After settle: 57 approved boards, 16 composed waiting, 350 Needs more rooms.
- Round 7 (18 Dec): 19 pictures → 5 approved, 14 rejected. After settle: 68 approved boards, 4 composed waiting, 351 Needs more rooms.
- Round 8 (18 Dec): 4 pictures → 1 approved, 3 rejected. After settle: 71 approved boards, 0 composed waiting, 352 Needs more rooms. Round 9 had no pictures left: every composed board is reviewed.
- Rounds 9–10 (18 Dec, after the Balcony rule): 3 pictures → 2 approved, 1 rejected. Balcony rule (root, from VB-MB-107): a Balcony row must be an apartment balcony or terrace; villa pool decks, resort gardens and house exteriors are rejected. Rejected 18a4c5b86935 (villa infinity pool: MB-107, 392, 393, 394) and fd708420ce63 (house lawn patio: MB-009, MB-085); composer now skips pool/villa/resort/lawn/yard/exterior captions for Balcony rows. After settle: 67 approved (Minimal 24 · Modern 37 · Luxe 6), 0 waiting, 356 Needs more rooms. Tool: scripts/vibe1_spot.py (auto · heads · feet · pages · rows · reject).
- Spot check pass 1 (18 Dec, 60 of 67 posters, full resolution): title bands of all 14 distinct titles fit; 14 credit footers read; automated checks clean on all 67 (render, gates, room tags, credits, dHash near-duplicates ≤ 10). Every distinct full-width single row (69, the 16:9 framing the 3:2 review tiles never showed) viewed at poster size: 16 flawed pictures (figure/face art 7, readable text/logos 4, crop cuts the room 2, close-up 1, clutter 1, dated 1) on 49 of the 60 posters → over the limit. All 16 rejected, recomposed. Review tool now shows each picture at the largest box and framing it gets on a waiting poster (full-width rows one per sheet). Rounds 11–12: 5 pictures → 2 approved, 3 rejected. After settle: 45 approved, 0 waiting, 378 Needs more rooms.
- Rounds 11–13 + spot-check passes 2–3 and a whole-poster check (18 Dec): pass 2 viewed 36 new full-width pictures (heroes 1224×816, singles 1224×688): 3 flawed (face line-art ×2, Gucci/Wilson logos) on 14 of 45 posters → rejected. Pass 3: 1 flawed (figure statuette) → rejected. Whole posters at full resolution (1400×800 crops) VB-MB-061, -003, -138: 1 flawed picture (MB-061 ordinary kitchenette, not Luxe) → rejected. Credit footers of all 43 posters read: a Chinese photographer name (灵豪-叶, MB-038, MB-374) rendered as empty boxes → renderer now falls back to WenQuanYi for non-Latin characters; both re-rendered.

## Session status (18 Dec, VB2 complete) — RESUME HERE
- VB2 is done: every composed board is reviewed (`next` returns 0 pictures).
- Boards: 43 approved, all rendered, gates pass (Minimal 17 · Modern 25 · Luxe 1), 0 waiting, 380 Needs more rooms.
- Spot check (all 43 posters, under 60): automated checks on every poster (render, gates, room tag vs label, credits, dHash near-duplicates ≤ 10) clean. By eye at full resolution: title bands of every distinct title (14), credit footers of all 43, every full-width picture (single rows and source heroes) cut from the posters, all Balcony rows, and 3 whole posters (one per level). 2-up tiles (602×401 on the poster) were reviewed at 692×461 in the rounds. Found and fixed: 21 flawed pictures + 1 credit glyph bug. Known flaws left: 0.
- This session: 113 pictures decided, 35 approved, 78 rejected: awkward crop/close-up/angle 21 · faces/figures incl. artwork 16 · dated/ordinary/bare/dim 16 · clutter 9 · readable text/logos 8 · CGI 4 · Balcony rule 2 · office/café 1 · wrong room 1.
- Review tool change: `next` now shows each picture at the largest box and framing it gets on a waiting poster (full-width rows one per sheet), because the 692 px tiles hid small faces and logos.
- Observation for root (not changed; it is the source board's own content): the Materials swatch strip carries the room board's `material_kit` exactly, and on several boards the swatches don't match the material names (e.g. MB-003 Scandinavian shows weathered dark planks and peeling plaster; MB-061 shows brick and rough siding).
- Exports: needs_more_rooms.csv (380 boards, 1399 missing-room rows) + summary. Kids room is the biggest gap at every level (Modern 129 · Luxe 120 · Minimal 118), then Dining and Kitchen.
- Renders: renders/VB-MB-003-minimal-final.jpg (Scandinavian, 6 rooms), VB-MB-138-modern-final.jpg (Warm Walnut Modern, 5), VB-MB-061-luxe-final.jpg (Luxury New Deco, 4: the only approved Luxe).
- Guard s6_before → s6_after: 0 changed; ledger 1810 / ₹1,983.52. Vibe tests 16/16. /api/health and /api/openapi.json return 200. tscheck archived (--all); families d4830d34e868, 4fc5cb1ce60a, 8fc9f6973a9c are gone.

## VB5 (18 Dec) — swatch tiles hidden on Home vibe posters; swatch report
- Renderer: the Materials block on Home vibe posters now shows the material names only (no `material_kit` swatch tiles). Room boards and their posters are untouched; vibe boards still store `material_kit`.
- All 43 approved posters re-rendered through the niced worker: 43/43 gates pass (edge, title fit, sharp, room tag, no repeat). Eye check of the Materials/palette/story/credits area on VB-MB-061, -003, -138: names line, palette, mood words, story and credits sit cleanly with no gap. renders/*-final.jpg refreshed.
- Report only: `scripts/vibe1_swatch_report.py` → `swatch_mismatch.csv` (423 approved room boards; columns: verdict, swatches, matching, rough_under_names, names, textures, why). Heuristic: Poly Haven texture family vs the families the names call for; rough textures (brick, stone-rubble or peeling plaster, weathered/raw/grey/dark planks, decking, facade tiles) count against any board whose names don't ask for a rustic look. Result: 299 mismatch · 124 partial · 0 full match (Luxe 124/124 mismatch; 38 of the 43 approved vibe boards' sources are mismatch, 5 partial).
- Guard vb5_before → vb5_after: 0 changed; ledger 1810 / ₹1,983.52. Vibe tests 16/16. /api/health + /api/openapi.json 200. tscheck archived.

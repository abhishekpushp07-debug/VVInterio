# ID3 — Picture-first InDesign experience (+ ID2 picture-quality uplift)

Version: id3
Plan: `/app/memory/product/plan_pictures.md` (ID3.01–ID3.25). Builds on ID1, MB1, ID2 (72 Live designs). Zero paid AI.

## Step 0 — picture-quality uplift (CTO review of id2_contact_luxe.jpg)
Findings: many Luxe pictures are dated (cherry-wood kitchens, ornate US-traditional bedrooms), the same kitchen / bedroom repeats across many designs, and designs look alike.
- REQ-689 [always] The system shall use a picture as hero for one design only and in at most 2 designs in total.
- REQ-690 [always] The system shall score "contemporary apartment" vs "dated / traditional-ornate / house-exterior-view" with the local models and exclude dated pictures unless the design brief asks for heritage.
- REQ-691 [always] The system shall prefer, in order: VV uploads → VV-owned editorial images → Unsplash (hotlinked, highest quality) → Pixabay / Openverse, and source more Unsplash pictures for weak designs within its rate limit.
- REQ-692 [always] The system shall make each design visibly distinct: no two designs of a level may share more than 1 picture.

## Picture-first experience
- REQ-693 [always] The system shall show InDesign (staff, Present, public flat page) as big picture cards with the number badge ("Minimal · 06"), hero picture and a swipeable room strip; text limited to name + one line.
- REQ-694 [always] The system shall show level tabs with counts, visual filter chips (colour, material, mood) and a room-first browse ("all Minimal living rooms").
- REQ-695 [always] The system shall show only the family's flat rooms with their sizes when a family is open.
- REQ-696 [always] The system shall open a full-screen design viewer with rooms as chapters (shared viewer), Heart / Maybe / No per design and per picture.
- REQ-697 [always] The system shall compare 2–4 designs room by room in pictures.
- REQ-698 [always] The system shall mirror the current design picture on the paired TV, cinematic, without private data.
- REQ-699 [always] The system shall rebuild look films from the design's real pictures (stored copies only; Unsplash shown live, never baked into MP4s).
- REQ-700 [always] The system shall give public design pages `/designs/<level>-<nn>` with Public-eligible pictures and "Get this look" actions; staff matrix shows picture thumbnails, room covers use the design picture (product grid secondary).
- REQ-701 [always] The system shall load pictures progressively (blur-up) and record views / hearts per design and picture; empty states read "Pictures coming", never raw text blocks.

## Quality
```
Q-448  Tag: Picture.Dated     Scale: dated / repeated pictures in a 72-design contact-sheet review   Meter: builder visual review   Must: ≤5%   Plan: ≤2%
Q-449  Tag: Ease.Choose       Scale: taps from InDesign chapter to "Minimal 06 chosen"   Meter: e2e   Must: ≤4   Plan: ≤3
Q-450  Tag: Speed.Gallery     Scale: s to first 12 cards   Meter: 5 runs   Must: ≤1.5   Plan: ≤0.8
Q-451  Tag: Cost.AI           Scale: paid AI calls   Meter: log   Must: 0   Plan: 0
```

## Journeys
- JRN-459 · Present → InDesign (Green Meadows C-1102 family) · big numbered picture cards; swipe rooms; only the flat's rooms with sizes.
- JRN-460 · tap a card · full-screen design viewer, rooms as chapters; Heart a picture; Love the design.
- JRN-461 · compare Minimal 06, 07, 12 · side by side room by room.
- JRN-462 · choose Minimal 06 · ≤4 taps; selection shows "Minimal 06"; Customise and PDF still work; frozen PDFs identical.
- JRN-463 · paired TV · shows the current picture large; no private data.
- JRN-464 · public flat page and /designs/minimal-06 · picture galleries, Public-eligible only, Get this look.
- JRN-465 · staff matrix · picture thumbnails, not product grids.
- JRN-466 · contact sheets after uplift · ≤5% dated/repeated; no hero shared; ≤1 shared picture between designs of a level.

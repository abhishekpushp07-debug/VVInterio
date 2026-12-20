# SEL1 — One room plan: hearted products win, vibe fills the rest (Phase 26)

Phase version: phase-26 (sel1). Plan: plan_vibe.md → 26.

**Evidence: Owner on production, 20 Dec.**
- "In the summary section, our picks are not being shown. Rather, for the vibe board which we selected, the assets of the vibe board are only being shown."
- "If we chose a particular sofa from our asset and hearted it, then the sofa which was shown in the vibe has to be replaced (because there will be only one sofa). That is not happening, and the same goes for the summary section."
- "Assets of the vibe are to be used only for the products which we did not heart… you must show a list of it… you want to unselect any product from the vibe board, then unselect it."
- "The book should be created with the products which were hearted… the products which were not swapped should be automatically in the book if we did not unselect it… and the 2D plan or the 3D plan."
- "I am not able to confirm in the Heart section to create a book."

**Code facts** (explore, 20 Dec): hearts are single `card1_selections` rows. A board, design or vibe row never expands into its products, and there is no replace-by-category between a vibe's products and hearted products. Older families' Summary (p7 Review) shows the look's room items from `projects.sels`, the design products. `pre5` confirm is VV-only.

## Goal
For every room of every family there is ONE plan, the same everywhere: Heart, Summary, TV, book, PDF and Confirm. It shows the room's vibe (look/colours), its pattern, and exactly one product per category, unless the category allows several. A product the family hearted always wins over the vibe's product of the same category. The vibe's remaining products fill the other categories; they are listed, and each can be unticked. The book is built from this plan and includes the 2D and 3D plans. Confirm works and creates the book for every family.

## Decisions (CTO)
- **Room plan engine (`roomplan.py`, read-only resolver)**: given a session/family + unit, it returns per room:
  - `vibe`: the room's look heart (board / vibe / palette / gallery_vibe / design). The latest hearted wins; Whole home applies to every room without its own.
  - `pattern`: chosen, else Default.
  - `products[category]`: a list of one, or several where `allow_several`. Each entry has `source` ∈ {`hearted`, `swapped`, `vibe`, `default`}, `title`, `asset_id`, `item_ref` and `unticked`.
- **Category order per category:**
  1. hearted products (CARD1 `product`/specific/WoA/pool item hearts with a category) for that room;
  2. older-family Items & swaps choices (`projects.sels` swaps/extras/off), read only and never written;
  3. the vibe's own products for that room, from the vibe's style → look room items (`style_columns` / `selection.indesign`), for boards via `board.style`, palettes and gallery vibes via the room's design style if any;
  4. VV pack defaults.
  An `off` in Items & swaps, or a vibe product unticked in Heart, removes it, and the next source does NOT fill it in. The category then shows "Not included".
- **Category matching:** a shared normaliser maps catalogue slot/category names, VV category names and WoA aisle names to one key (synonym list incl. sofa/sofas & sectionals, bed/beds, wardrobe/full-wall wardrobes, TV unit/TV consoles & media walls, dining table, chairs, rugs, curtains, lights…). Unknown names keep their own key. This reuses the INSP5 synonym list.
- **Untick:** a vibe product row has a tick (default ticked). Unticking stores a CARD1 row kind `vibe_skip` (room + category key + item_ref) with Undo. Ticking back removes it. No older data is rewritten.
- **Heart hub:** each room shows "Your vibe" (the board image + name), "Pattern", and then "Products". Each product row is labelled "You chose ♥", "Your swap", "From your vibe" (with tick) or "Suggested". A hearted product shows "Replaces <vibe item>" for 10 s after hearting. Counts and "to choose" come from the plan.
- **Summary (VV and older):**
  - "Your choices" per room comes from the plan, with the same labels and no prices.
  - Older families' p7 Review/Summary lists the plan's products. Old Remarks stay until Phase 28 redesigns them.
- **Book / PDF (`book2`):**
  - Room pages come from the plan: vibe, pattern, products with their pictures.
  - "From your vibe" items are included unless unticked; "Not included" items are left out.
  - Your home pages add the 2D plan pages (all pages of the plan PDF, up to 4) and the 3D plan: the `*_360_Plan.pdf` pages if imported, else the stored GLB poster image. The 3D viewer saves a poster PNG the first time staff open it (model-viewer `toBlob`), and it is stored via the adapter.
  - Older families get the same rich book from the plan when they confirm. Their existing BookChapter stays as is.
- **Confirm for every family:**
  - The Heart and Summary Confirm uses the pre5 pipeline (immutable version, stored PDF, sha256, share latest).
  - It is extended to older families: unit = their flat; rooms = layout rooms.
  - The missing-items check uses the plan ("<n> to choose"; Confirm anyway).
  - Confirm takes the user to the Summary showing the new version.
  - GAL2 Ref-code errors apply.
- **TV:** mirrors the Heart plan (room, product rows).
- **Kept:**
  - earlier confirmed versions/PDFs are byte-identical (they are frozen);
  - older families' sels are never written;
  - CARD1 rules for the hearts themselves are unchanged (one pattern per room, one product per category unless "Allow several", Undo).
- **Isolation:** the plan reads only the family's own rows.
- **No prices** anywhere.
- **Fixture:** uitest SEL1:
  - a VV flat with a board for the Living room whose style has sofa/coffee table/rug items, a hearted sofa from Specific, and one vibe item unticked;
  - an older family with a look, one swap, one off, and a hearted product of a category the look also has.

## Functional requirements
- REQ-2355 [always] The system shall compute one room plan per room, and Heart, Summary, TV, book, PDF and Confirm shall all use it.
- REQ-2356 [always] A hearted product shall take its category's place in the room plan.
- REQ-2357 [always] A vibe product shall fill its category only when no hearted product or Items & swaps choice covers it.
- REQ-2358 [always] Defaults shall fill a category only when no hearted product, swap or vibe product covers it.
- REQ-2359 [always] A category allowing several shall keep every hearted product and add vibe products only when none is hearted.
- REQ-2360 [event] When a vibe product is unticked, the system shall leave it out of the plan and show "Not included" for that category, with Undo.
- REQ-2361 [always] Each product row shall be labelled "You chose ♥", "Your swap", "From your vibe" or "Suggested".
- REQ-2362 [event] When a product is hearted for a room whose vibe has that category, Heart shall show "Replaces <vibe item>" for 10 seconds.
- REQ-2363 [always] Categories shall match across catalogue, VV and WoA names through one synonym normaliser.
- REQ-2364 [always] Summary "Your choices" shall list the room plan per room for every family.
- REQ-2365 [always] The book's room pages shall show the room plan's vibe, pattern and products with pictures.
- REQ-2366 [always] The book's Your home pages shall include up to 4 pages of the 2D plan.
- REQ-2367 [always] The book's Your home pages shall include the 3D plan pages, or the GLB poster image.
- REQ-2368 [event] When staff first open the 3D viewer, the system shall store a poster image of the 3D plan.
- REQ-2369 [event] When staff press Confirm in Heart or Summary for any family, the system shall create an immutable version with a stored PDF.
- REQ-2370 [event] When Confirm succeeds, the system shall open the Summary showing the new version.
- REQ-2371 [unwanted] If items are missing at Confirm, then the system shall ask "Confirm anyway?" listing them.
- REQ-2372 [always] Older families' `projects.sels` shall never be written by the room plan.
- REQ-2373 [always] Earlier confirmed versions and their PDFs shall stay byte-identical.
- REQ-2374 [always] Heart, Summary, book and TV shall show no prices.
- REQ-2375 [event] When the tablet scrolls the Heart plan, the paired TV shall mirror the room within 2 s.

## Quality
Q-1985 Tag: Plan.Agree  Scale: differences between Heart, Summary, book JSON and Confirm snapshot for the same room plan  Meter: API diff, 2 fixtures  Must: 0  Plan: 0
Q-1986 Tag: Plan.Win  Scale: rooms where a vibe product shows alongside a hearted product of the same single-choice category  Meter: API, fixtures + 3 production-like families  Must: 0  Plan: 0
Q-1987 Tag: Plan.Book  Scale: hearted / ticked vibe products missing from the PDF; missing 2D/3D plan pages where they exist  Meter: PDF text + image check  Must: 0  Plan: 0
Q-1988 Tag: Plan.Confirm  Scale: Confirm failures for VV + older fixtures (no injected faults)  Meter: API + UI  Must: 0  Plan: 0
Q-1989 Tag: Plan.Speed  Scale: ms to compute the plan for an 8-room flat with 40 hearts (warm)  Meter: timing, 3 runs  Must: ≤ 400  Plan: ≤ 150
Q-1990 Tag: Plan.Kept  Scale: byte diffs in earlier versions / frozen PDFs; writes to sels  Meter: SHA + DB diff  Must: 0  Plan: 0

# LIB1 — Every image tagged and filed: one product taxonomy, board crops, no image wasted (Phase 27)

Phase version: phase-27 (lib1). Plan: plan_vibe.md → 27.

**Owner, 20 Dec:** "solve it. None of our images should go to waste; all should have proper tags and product category." This answers the SEL1 finding that only 14 of 3,142 vibe-board items (0.4%) matched a library picture. The reasons:
- 1,790 board items have no matching category in the library (lights 683, rugs, art…);
- short board names vs long library titles.

Builds on:
- the INSP5/SEL1 synonym normaliser;
- the WoA library and aisles;
- the Inspiration picture pool (`pictures`, POOL1), posters and boards (`boards`, item lists);
- the catalogue items, Home Jewels (approved), and PDF-extracted products;
- the FIX1 collage splitter (`pdf2` segmentation);
- `pictures_clip.py` (open_clip, not in requirements);
- the HJ2 free colour palette (k-means);
- the storage adapter.

## Goal
Every image we own gets a kind, a normalised product category (where it shows a product), room(s), style, colour palette and tags:
- catalogue, WoA, Inspiration pool, posters, boards, Home Jewels and PDF products;
- later, meeting uploads (DRM1).

Each board's product list shows a small picture for every item. It comes from a matching library product where one exists precisely, else a thumbnail view of that product's area on the board. The board picture itself is never changed. Every library aisle (including Lights, Rugs, Art, Mirrors, Decor, Plants, Curtains) is full and searchable, and nothing we have is left unfiled.
- **Board item picture order (agreed with VB1, 21 Dec; root, DRM1 milestone b):** staff override → the board's own crop → precise library title match → `ai_lookalike` (a verified library look-alike, VB1) → CLIP text→image → named tile. A whole board picture never stands in for a product.

## Decisions (CTO)
- **One product taxonomy (`taxonomy.py`).** Normalised categories with synonyms and room fit, extending the SEL1 normaliser.
  - Furniture: Sofa, Lounge chair, Coffee table, Side table, TV unit, Dining table, Dining chair, Bed, Bedside table, Wardrobe, Dresser, Study table, Bookshelf, Storage, Bar unit, Puja unit, Shoe rack, Bench, Ottoman.
  - Lighting: Pendant, Chandelier/Jhoomar, Floor lamp, Table lamp, Wall sconce, Ceiling light.
  - Soft goods: Rug, Curtains, Cushions, Bedding, Throws.
  - Decor: Wall art, Mirror, Vases & urli, Wall plates, Baskets, Planters & plants, Clocks, Sculptures, Candles, Frames, Wall hangings.
  - Surfaces: Wallpaper, Paint, Panelling, Flooring, Tiles, False ceiling.
  - Kitchen & bath: Kitchen cabinets, Countertop, Vanity, Bath fittings.
  - Other.
  - WoA aisles, Home Jewels categories and VV categories all map onto it. Nothing existing is renamed in the database; the mapping is a read layer plus stored tags.
- **Image inventory (`lib1_inventory`).** One row per stored image across all libraries, with: source, id, sha256, kind (`product` / `room_scene` / `board` / `swatch` / `plan` / `other`), category, rooms, style, palette, material, tags, confidence, and method (`metadata` / `clip` / `ai` / `staff`). Duplicates by sha256 share one row. Studio shows coverage: "N images · M filed · K need a look".
- **Free first, in this order:**
  1. **Existing metadata:** titles, captions, file names, aisle/category, HJ2 tags and board item lists, through the taxonomy.
  2. **The free colour palette** for every image (k-means, as HJ2).
  3. **A local CLIP zero-shot pass**, offline in preview only:
     - open_clip ViT-B/32 on CPU, run as a one-time background job, with torch and open_clip installed in the preview pod only, never in requirements.txt or production;
     - it classifies kind, category, room and style against the taxonomy labels;
     - it accepts ≥ 0.6 when it agrees with the metadata, or ≥ 0.75 on its own;
     - the results are stored in the DB, and production reads only stored tags.
     If the pod can't run it within memory (8 GB), fall back to step 4 for the remainder.
  4. **Paid vision** (updated 20 Dec, Owner approved): the leftovers came first (266 images, ₹7.00). Then a full AI pass over every real library photo and every vibe board (product list, category, room fit, crop box), with a **hard cap of ₹1,000 in total, including the vibe boards**, separate from the Home Jewels budget. Gemini Flash class via the Universal Key, under the switch `lib1`, which is on only for the run. A 100-photo + 20-board pilot sheet is reviewed by the orchestrator before the full run. Warning at ₹800. The run is resumable and stops cleanly if the balance runs out. Never in tests.
  Anything still < 0.6 goes to Studio "Need a look", with one-tap category chips and bulk actions.
- **Board crops (no image wasted).** Owner, 20 Dec, two messages:
  - "the board stays exactly as it is";
  - "read all the vibe boards, including the new additions in the sub-tabs, so the products can be categorised well… once the vibe board products are read and sorted into tags and category properly, put them into World of Aesthetics too, by category".
  So:
  - The board picture itself is never cut, altered or replaced (same file, same sha). EVERY board is read: the curated InDesign mood boards, the 41 Inspirational Boards, posters/boards added later, and any board added in future (re-run on add).
  - The FIX1 collage splitter finds product boxes (≥ 160 px, tight). CLIP assigns each box to one of the board's item names (Hungarian, ≥ 0.25 margin), and the item list gives name + category.
  - Each accepted box is stored once as its own product image through the adapter (sha256) and FILED INTO WORLD OF AESTHETICS: in its taxonomy category aisle, with title = board item name, tags (style, palette, material, room), credit = the board's credit, and a link "From the <board> vibe".
  - The same image is the thumbnail next to that item in the board's product list.
  - Unassigned boxes are filed by their CLIP category if ≥ 0.75; otherwise they go to "Need a look".
- **World of Aesthetics made powerful:** every WoA product without a category or tags (pool pictures, catalogue items, PDF products, crops) is read and given a taxonomy category, room(s), style, palette, material and tags (free first, then the Owner-approved paid pass, capped at ₹1,000). The aisles are rebuilt from the taxonomy, deduplicated and quality-ranked, so WoA becomes the single, complete product library.
- **Hide every "sketch":** the FIT1 "To-scale sketch" cards (`components/fit.jsx`, `sketchUrl`) never appear on any family-facing surface: Present, TV, Inspiration, WoA, Heart, Summary, book, share, or the phone app web views. An option with no real picture is left out. Studio may still show sketches to staff, labelled "Staff only". Interpreted from the Owner's "ye sketch wala sab hide kr do" (hide all this sketch stuff).
- **Vibe item picture order** (SEL1/VB1):
  1. a per-board staff override;
  2. the board's own crop for that item (it is that exact product);
  3. a precise title match: all meaningful words with the same head noun within the same taxonomy category, or fuzzy ≥ 0.75 with the same head noun (SEL1, 50/50 precision);
  4. a CLIP text→image best match within the same category, accepted at ≥ 0.3;
  5. the neutral name tile.
  The sample precision of 50 must be ≥ 45 correct.
- **WoA aisles:** every taxonomy category with ≥ 6 filed product images gets an aisle (Lights, Rugs, Art, Mirrors…), in a room-friendly order. Filed library products, pool product pictures and board crops are shown ranked by quality (sharpness/size) and deduplicated by sha256 and pHash ≤ 6. Nothing is deleted; low-quality images (< 160 px, blurry) are filed but hidden from aisles.
- **Search:** Studio library search by category, room, style, colour, material and tags across all sources. It is also used by the SEL1 "Pick a picture" and DRM1.
- **Kept:**
  - existing aisles, hearts, selections, books and versions are unchanged (hearts reference item ids, which don't change);
  - aisle membership only grows;
  - INSP5 sizes and speed stay;
  - no prices.
- **Fresh start:** the inventory and the cached thumbnails are company library, so they are kept.
- **Tests:** tiny local images; CLIP and AI are stubbed in tests; no outside calls.

## Functional requirements
- REQ-2423 [always] The system shall map every WoA aisle, Home Jewels category, VV category and board item category onto one product taxonomy.
- REQ-2424 [always] The taxonomy shall include lighting, soft goods, decor, surfaces, and kitchen & bath categories.
- REQ-2425 [always] The system shall keep one inventory row per stored image, with kind, category, rooms, style, palette, tags, confidence and method.
- REQ-2426 [always] Every image shall get a colour palette without AI.
- REQ-2427 [event] When the CLIP job runs in preview, the system shall store kind, category, room and style for each image with confidence.
- REQ-2428 [optional] Where the `lib1` switch is on and the Owner starts it, the system shall classify library photos and vibe boards with paid vision up to ₹1,000 in total.
- REQ-2429 [unwanted] If cumulative `lib1` spend reaches ₹1,000, then the system shall stop AI calls and turn `lib1` off.
- REQ-2430 [always] Images still below 0.6 confidence shall appear in Studio "Need a look" with one-tap category chips.
- REQ-2431 [event] When any board is processed (existing or newly added), the system shall find product boxes on its picture and assign each box to one of the board's item names, without changing the board picture.
- REQ-2432 [always] Each accepted board box shall be stored once and filed in World of Aesthetics in its category aisle, with title, tags, credit and a link to its board.
- REQ-2433 [always] A vibe board item's picture shall come from the staff override, then its board crop, then a precise title match, then a CLIP match, else a name tile.
- REQ-2433a [always] Family-facing surfaces shall never show "To-scale sketch" cards.
- REQ-2434 [always] Every taxonomy category with at least 6 filed product images shall have a World of Aesthetics aisle.
- REQ-2435 [always] Images under 160 px or blurry shall be filed but hidden from aisles.
- REQ-2436 [always] Studio shall offer library search by category, room, style, colour, material and tags across all sources.
- REQ-2437 [always] Studio shall show "N images · M filed · K need a look".
- REQ-2438 [always] Existing hearts, selections, books and versions shall be unchanged.
- REQ-2439 [always] torch and open_clip shall never be added to requirements.txt or run in production.
- REQ-2440 [always] Tests shall never call CLIP models, AI or outside sources.

## Quality
Q-2004 Tag: Lib.Filed  Scale: % of inventory images with kind + category (products) at confidence ≥ 0.6 after the free passes  Meter: inventory report  Must: ≥ 85  Plan: ≥ 95
Q-2005 Tag: Lib.Correct  Scale: % correct category in a random 100 filed images (seed 1)  Meter: CTO contact-sheet review  Must: ≥ 90  Plan: ≥ 95
Q-2006 Tag: Lib.Board  Scale: % of vibe-board items (3,142) with a picture  Meter: match script  Must: ≥ 70  Plan: ≥ 90 (estimate)
Q-2007 Tag: Lib.BoardPrec  Scale: correct picture in a random 50 vibe-item matches  Meter: side-by-side sheet  Must: ≥ 45/50  Plan: ≥ 48/50
Q-2008 Tag: Lib.Spend  Scale: ₹ paid vision  Meter: ledger  Must: ≤ 1,000  Plan: ≤ 700
Q-2009 Tag: Lib.Kept  Scale: changed hearts/selections/versions; aisle items lost  Meter: before/after snapshot  Must: 0  Plan: 0
Q-2010 Tag: Lib.Speed  Scale: ms WoA open with the new aisles (warm)  Meter: browser timing  Must: ≤ 1500  Plan: ≤ 800


## Live reader (Owner approved 20 Dec)
- On live b2bpe.com, every new board or image staff add gets free metadata at once, then paid AI with the same validation and free gates, under the Owner switch `lib1_live` (ON by default after deploy, can be paused).
- Hard cap of **₹200 per calendar month (IST)**, with a warning at ₹160. Items past the cap are queued for next month or for a manual "Read now", never dropped. Separate from the preview ₹1,000 LIB1 cap and the Home Jewels budget. Never in tests.
- Preview results move to live by SHA-256/pHash (REL3 bundle), so boards that exist on both are not read twice.

## LIB1-LIVE — the live reader (Owner-approved; BUILT 2026-12-20: lib1_live.py + lib1_bundle.py, idle in preview, switch default ON only on live)
- Trigger: when staff add a new board (poster render / Home vibe board) or a new library image on live, the free metadata pass runs at once
  (taxonomy from name/aisle, size, palette, SHA-256 + pHash). Then the item joins lib1_live_queue.
- Transfer first: before any paid read, look the SHA-256 / pHash up in the REL3 bundle of preview LIB1 results (tags, category, board products,
  crop boxes). A hit copies the result to live, with no paid call.
- Paid AI (hj1.MODEL / gemini-2.5-flash) reads queue items automatically under the Owner switch `lib1_live`: ON by default once deployed
  (default ON only when HOME_ENV is live), Owner-pausable. It uses the same validation code as preview: taxonomy fix-up, unknown category → Need a look,
  material-word rule, AI-vs-old-aisle disagreement with conf < 0.8 → Need a look, staff corrections win.
- Budget: hard stop at ₹200 per calendar month (IST), warning to the Owner at ₹160. It is separate from the preview ₹1,000 LIB1 cap and the Home Jewels budget.
  At the cap, remaining items stay queued for next month or a manual "Read now" (Owner). They are never dropped.
- Spend shows in Studio → AI (feature row "LIB1 live") and in Studio → Image library ("This month ₹x of ₹200 · n queued").
- Never in tests: the conftest paid gate plus TEST context → 0 paid calls. The queue worker refuses to run in TEST.
- Board crops on live are streamed: read the board in memory, crop, write WebP ≤1200 px straight to Supabase (STO3 adapter), no local folders.
- Gates on live (CLIP is not in production):
  | Gate | Needs CLIP? | Live substitute |
  | size / shape (short side ≥160 px, aspect ≤3:1, area) | no | same |
  | colour word vs crop palette | no | same (PIL quantize) |
  | material word vs library look-alike's own name/tag | no | same |
  | board-list sanity (<30% of listed items found → Need a look) | no | same |
  | rooms from the taxonomy room-fit table + the board's room | no | same |
  | crop category verify (zero-shot) | YES | AI-only: a second, cheap verify call on the crop image ("is this a {category}? yes/no + conf"), ≈ ₹0.01/crop, inside the ₹200 cap |
  | material-word check on the crop ("a {material} {category}" vs "{category}") | YES | folded into the same verify call ("is it {material}?") |
  | metadata-vs-CLIP disagreement cross-check | YES | AI-only: the AI-vs-old-aisle rule (conf < 0.8 → Need a look) replaces it |
- Disk: after LIB1 finishes in preview, the CLIP curation venv (/root/vv-curation-venv, ~1.3 GB) can be removed. Not removed yet.

# INSPIRATION PROGRAMME — Specific · Inspirational · World of Aesthetics (Owner, 18 Dec 2026)

## Owner's words (verbatim, key lines)
- "Inspiration section is also there na in presentation module just after indesign. Inspiration section should have 3 tabs 1. Specific 2. Inspirational 3. World of aesthetics"
- "Specific will cater to category wise uploaded pics or if pdf then processes (bed, wardrobe, false ceiling etc basically the category i make). I might upload pic or pdf to tower then it should show in all flats of that tower with an option remove a particular or multiple flats. I can upload them to flats also or directly to project also."
- "Any asset which is not in specific should be part of Inspirational in inspiration section so that our data never goes to waste."
- "For the particular homes which are without project and without anything, basically, copying a dataset should be pretty easy from one flat to another or one project to another."
- Earlier, the same day: Home vibe boards for EVERY board, inside InDesign. "Move to…" on every card. Inspiration must open directly inside the presentation.

## What the Owner means (root's reading, CTO)
1. **Specific is "made for this home".** It holds pictures the Owner deliberately placed for a project, tower or flat. Examples: work VV did in that tower, designs for that flat type, a vendor's wardrobe catalogue chosen for that society. Each is filed under the Owner's own categories (Bed, Wardrobe, False ceiling…) and rooms.
2. **Placement is inherited, like films and walkthroughs today.**
   - An upload to a project reaches every tower and flat in it. An upload to a tower reaches every flat in the tower. A flat can hold its own uploads too.
   - The Owner can hide any item from one flat or from many flats at once, and restore it later.
   - The most specific placement wins, and an item never shows twice.
3. **PDF catalogues become pictures.** The app pulls out the pictures inside the PDF, plus whole-page images. The Owner then picks which ones to keep and files each under a category and room.
4. **Inspirational means nothing is wasted.** Every approved VV asset that is not in this flat's Specific appears in Inspirational, sorted by category and room, with the family's own rooms first. That includes room boards, vibe boards, library photos, approved asset cards, fit pictures, other places' Specific uploads, and items hidden from this flat.
5. **World of Aesthetics** stays the world catalogue it is today.
6. **Copying is easy.** Flat → flat or flats (in any society, including Beautiful personal homes), tower → tower, project → project, and independent home ↔ any flat. Each copy can include rooms and sizes, Specific uploads, films, walkthroughs, plans and hides. Copies share the files (by reference), never duplicating them, and can be undone.

## Ground rules for every phase
- **Additive only.** Existing chapters, contracts, the mobile app, meetings, Families and money stay unchanged unless a phase says otherwise.
- **Hierarchy and storage.** Placement uses the existing hierarchy rules (flat > flat type > tower > project; dedupe per level). Files go to Emergent Object Storage, never base64 in Mongo.
- **No prices, no paid AI.** No prices anywhere in Inspiration. PDF processing uses pymupdf, which is already installed.
- **Quality and safety.**
  - Every pocket gets its own commit, a register row and tests. Each phase ends with an independent e2e.
  - Test data uses tscheck- and is archived afterwards.
  - Production deploys happen only when the Owner chooses.

## Phases (pockets are written in each phase's requirement.md at kickoff; no padding)
| # | Phase | What it delivers | Pockets (planned) |
|---|---|---|---|
| 1 | **CAT1 Categories** | Owner-managed category list (Bed, Wardrobe, False ceiling, TV unit, Kitchen, Study, Pooja, Dining, Sofa, Crockery, Shoe rack, Dresser, Lighting, Wall panel, Flooring, Curtains, Decor…), each with rooms. Add, rename, reorder, merge, archive, with safe re-tagging. Used by uploads, Move to…, filters and the mobile app. | ~12 |
| 2 | **SPEC1 Specific uploads** | Uploader on Project, Tower and Flat pages for many photos at once. Each photo gets category, room, optional level and caption, and is stored in Object Storage. Inheritance down the hierarchy, precedence and dedupe, a "Shown in N flats" panel, per-flat and multi-flat hide with restore, edit, archive. | ~18 |
| 3 | **PDF1 Catalogue PDFs** | PDF upload → background job (progress bar) → embedded pictures extracted plus page images. Tiny images, logos and duplicates are filtered out. A review screen with select-all and a crop tool; category and room are set in bulk. Original PDF kept, page-to-picture traceability. | ~16 |
| 4 | **INSP2 Inspiration chapter in Present** | New chapter right after Designs: Welcome · Your home · Designs · **Inspiration** · Colours · Choose items · Summary. Three tabs: Specific, Inspirational, World of Aesthetics. Category and room chips, a full-screen viewer, hearts into Summary and the Selection PDF, TV mirror without staff controls, phone grid. | ~16 |
| 5 | **POOL1 Inspirational pool** | Unified, deduped pool of every approved asset not in this flat's Specific. Ranked with the family's rooms and style first, filtered by category, room, style and level. Each card shows "From: Board / Library / Other project…". A private-to-this-place flag keeps a client's own photos out of other flats. Owner "Unused assets" report. | ~15 |
| 6 | **VIBE1 Home vibe boards** | One whole-home vibe board for every approved board (spec in vibe1/), inside InDesign → Home vibe and on each design. "See the whole home" on every room board. Automatic gates, review rounds of 60 at full resolution. | ~16 |
| 7 | **COPY1 Copy a dataset** | Copy flat → flats (any society, multi-select), tower → tower, project → project, home ↔ flat. A preview shows what will be copied (rooms and sizes, Specific items, films, walkthroughs, plans, hides), with tick-boxes for each part. Copies share files by reference. Conflicts are handled. Undo within 24 h. Copy log. | ~18 |
| 8 | **HOME1 Independent homes made easy** | New home from "Copy from…" (any flat, flat plan or home, searchable). Quick room set. Specific items can be carried over. Homes can be grouped by area or family for reuse. Edit-in-place after copying. | ~12 |
| 9 | **MOVE2 Tidy-up tools** | Move to… and Report on Specific and pool cards. Move an item up or down the hierarchy (tower → flat and so on). Bulk select for move, hide, restore and re-categorise. "Where is this used" on every asset. Owner tidy dashboard (wrong-room reports, unused, duplicates). | ~14 |
| 10 | **APP2 Mobile + release** | Staff app: the Inspiration chapter with its 3 tabs, plus a site camera upload straight to a tower or flat with category and room. Then the production pack (seed categories, add-only), performance (thumbnails, lazy load), a full regression and a deploy-readiness check. | ~15 |

About 152 real pockets in total. More are added if a phase finds real work; nothing is invented to reach a number.

## Order and dependencies
- **Order:** CAT1 → SPEC1 → PDF1 → INSP2 → POOL1 → VIBE1 → COPY1 → HOME1 → MOVE2 → APP2.
- **Why this order:** INSP2 needs CAT1 and SPEC1. POOL1 needs INSP2's tab. VIBE1 feeds both InDesign and POOL1. COPY1 and HOME1 reuse SPEC1's links.
- **Before CAT1:** the current P20 MBR5 content fix finishes and passes root's full-resolution check.

## Owner's answers (18 Dec, plan approved)
- Categories: "I should be able to add edit and delete categories. Also most of them are tags which you would have used for each picture to sort." So categories ARE the picture tags. CAT1 manages one shared list used by every picture, upload, filter and Move to….
- Inspiration chapter: "In detail and with proper picture."
- Summary: "Summary is a beautiful book named as - Your beautiful home as imagined". This adds phase BOOK1 after POOL1: the Summary chapter and its PDF become a page-by-page book.
- Private-to-this-place switch: "Build the switch but keep it off" (default OFF everywhere).
- Mood boards: "not just colours but a detailed pictures and everything".
- "What I have explained is just 10% of it… imagine it, and make it perfect, like 10x."

Revised order: CAT1 → SPEC1 → PDF1 → INSP2 → POOL1 → **BOOK1** → VIBE1 → COPY1 → HOME1 → MOVE2 → APP2 (11 phases).

| 6b | **BOOK1 "Your beautiful home as imagined"** | The Summary chapter becomes a book: a cover with the family name and flat, then a page for each room. Each room page shows its chosen design pictures, hearted inspiration (Specific and Inspirational), mood and vibe board, colours and materials. Closing page and signatures. Page-turn on screen and on TV. The matching PDF book (A4 landscape, Hindi and English titles) replaces the plain Summary PDF; old frozen PDFs are untouched. No prices. | ~16 |

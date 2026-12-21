# DRM1 — "Upload your dream": every upload becomes company library + the family's choice (Phase 30, 25 pockets)

Phase version: phase-30 (drm1). Plan: plan_vibe.md → 30. This supersedes the "Upload your dream" part of note1/requirement.md: NOTE1 keeps only Notes + Remarks.

**Owner, 20 Dec:**
- "At last page just above confirm add a tab named Upload your dream where the presenter can add images with tags in caption or a PDF with caption from their computer… the user might upload a picture which the customer gives them or from somewhere."
- Then: "1. If a PDF is uploaded, use the same PDF reader you built here too, reading the PDF with AI as an option. 2. Any asset uploaded belongs to our company, so it should all go into World of Aesthetics, into the proper product category of the proper room. If a vibe is uploaded, it goes into vibes. 3. In the book, the images extracted from the PDF go into the right product category of the space. Basically, beautiful, aesthetic and powerful. Completely get it."

Builds on: PDF2/FIX1 PDF reader (`pdf2.py`, `pdf2_text.py`, `pdf2_ai.py`, the review page with boxes, free OCR, "Improve with AI" estimate → confirm, $0.50/PDF cap, `pdf2` switch), the WoA library + INSP5 aisles and synonym normaliser, the IND2/VB1 Vibe Board library (`boards`), the SEL1 room plan, BOOK2/SEL1 book, the storage adapter, the GAL2 Ref errors.

## Goal
Right above Confirm, staff can drop in anything the customer brings: product pictures, vibe or mood pictures, or PDFs. Each one becomes company library content in the right place: WoA → room → product category, the Vibe Board library, or products extracted by the PDF reader. For this family it immediately counts as their choice for that room and category, in Heart, Summary, the TV and the book. It must feel beautiful and effortless, and be reliable.

## Decisions (CTO)
- **Where:** an "Upload your dream" panel directly above the Confirm button in Heart and in the Summary (one component). Drag-drop or "Choose files"; several at once; progress per file.
- **Three kinds, chosen per file with one tap** (smart default in brackets):
  - **Product picture** (default for images). Staff pick Room (this flat's rooms or Whole home) and Category. The category chips are that room's categories from the room plan, plus "Other…" for the full normalised list. The preselection is a free keyword guess from the file name and caption through the INSP5/SEL1 synonym normaliser ("sofa", "bed", "wardrobe"…).
  - **Vibe / mood picture.** Staff pick Room (or Whole home) and an optional Style chip (Pattern/looks styles). With a style, the vibe's products come from that style's look, as with SEL1 boards. Without one, the vibe brings no products.
  - **PDF** (default for .pdf). Caption required. It runs automatically through the existing PDF reader (free: text, OCR, collage split, captions, codes, sizes, material, category, confidence) in the existing background worker.
- **Every upload has:** a caption (required, ≤ 120 chars), tags (chips: free text plus suggestions), room, and kind (+ category / style). Files are stored once by sha256 through the adapter; no Base64. Pictures can be jpg, png, webp or heic (converted to jpg), ≤ 15 MB. PDFs ≤ 25 MB. At most 40 uploads per family + unit.
- **PDF flow:**
  - After the free read, a compact review sheet opens inside the meeting (reusing the pdf2 review components): page thumbnails with detected product boxes, each product with a title, category and room. The room defaults to the upload's room; the category comes from the reader, mapped through the normaliser.
  - Staff can fix a category or room, untick a product, or adjust a box (pdf2 drag + Undo).
  - **"Read with AI"** is an optional button showing the estimate and the $0.50 cap, behind the `pdf2` switch (existing pipeline: Flash, then Opus for confidence below 60%). It is never automatic, and tests never call it.
  - "Add N products" saves them. Low-confidence items carry "Needs review" (pdf2).
- **Company library (belongs to the company):**
  - Product pictures and PDF-extracted products become WoA library items with room + normalised category (aisle), source "Meeting upload", the family/unit they came from, caption and tags. Vibe pictures become Vibe Board library boards (style, room, tags).
  - Library visibility (Owner, 20 Dec: "photos will be of homes, not of people… send them straight into products in World of Aesthetics in the right category"): every new item is published STRAIGHT AWAY in its aisle for all families. There is no approval step.
  - Studio → World of Aesthetics → "From meetings" (and Vibe Board → "From meetings") lists them so Owner/Designer can re-categorise, move room, retitle or hide, each with Undo.
  - Library items keep their link to the original upload. Removing an upload from the family (Undo) never deletes a published library item.
- **This family's choice (SEL1 room plan):**
  - Product uploads count for this family immediately, in that room's category, with source label "Your upload". They beat the vibe's product, like a hearted product: one per category unless "Allow several". An upload and a hearted product in the same single-choice category → the newer wins, with a "Replaces …" hint and Undo.
  - Vibe uploads become the room's vibe (latest wins, as SEL1).
  - PDF-extracted products count as "Your upload" in their room/category.
- **Book / PDF:**
  - Room pages list uploaded products in their category with picture, title and caption.
  - Uploaded vibes appear as the room's vibe image.
  - Each PDF also gets a "From your PDF" note listing which products were taken from it (caption + page numbers).
  - Raw PDF pages are not reprinted. Only the extracted product images go in, in the right categories, which is the Owner's point 3.
  - No prices. Earlier versions are never changed.
- **Viewer and TV:** the shared viewer shows uploads with caption and tags. PDFs open in the in-app PDF viewer (never a new tab). The TV mirrors an opened upload or a PDF page.
- **Errors:** "Couldn't upload <name> — try again. Ref <code>"; too large → "<name> is too large"; the 41st upload → "Up to 40 dream uploads per home — remove one to add more"; a PDF the reader can't read → "Couldn't read this PDF — add products by hand" (the file is kept).
- **Roles:** meeting staff (Front desk, Consultant, Designer, Sales Manager, Owner) upload and assign. Estimator is view-only. Publishing to the library is Owner/Designer only.
- **Fresh start:** uploads and their family links belong to group (a). Library items that are already published belong to the company and are kept.
- **Tests:** tiny local files; pdf2 free path only; AI blocked by the test gate.


## Alignment with LIB1 / VB1 / NOTE1 (CTO, 21 Dec — overrides older wording above where they differ)
- **Categories:** use the LIB1 taxonomy (54 categories, `GET /api/lib1/taxonomy`) and its room-fit table. The chips are the room's fitting categories plus "Other…". Preselection is free: `taxonomy.of()` on the file name and caption.
- **Staff choice wins:** the category and room staff pick are stored as a **staff** decision in `lib1_inventory` (precedence staff > AI > rule > CLIP > metadata). On live, LIB1-LIVE may read the picture within its ₹200/month cap to add tags and palette only. It never changes a staff category.
- **WoA:** product uploads and saved PDF products are inventory rows with source "Meeting upload" (family/unit link, caption, tags), filed through `woa_lib1.upsert()` into their category aisle at once. If the category has no aisle yet (<6 cards), the item is shown in Studio → Image library ("waiting for 6") and still counts for the family.
- **Vibe Board:** vibe uploads are VB1 library boards with source "Meeting upload". They appear in a Vibe Board row "From our meetings" (newest first) and in Vibe search. A vibe upload with a style fills the room's empty categories from that style's look (as specified). Seen products read from it never auto-fill (VB1 rule).
- **Room plan:** uploads enter the SEL1/VB1 planner as "Your upload" with planner stamp vb1. Families without a VB1 stamp are otherwise read with the legacy rules; only the room that received the upload changes.
- **Book:** uploads appear on the SEL1/VB1 room pages next to the NOTE1 notes blocks. Amounts in captions print as "(amount discussed)" (NOTE1 rule).
- **PDF on live:** the free reader runs in the separate worker with the free-memory guard. If OCR is skipped for memory, the review sheet still opens with what the text layer gave and says "Some pages couldn't be read — add products by hand".
- **Errors:** every failure shows a Ref, including envelope-less proxy errors. The client makes a Ref and logs it.
- **Journey IDs:** JRN-1777 to JRN-1790 (no clash with NOTE1 1764–1770 or LIB1 1792–1807).

## The 25 pockets
0. Client-side Ref for envelope-less errors (NOTE1 tester note), shared helper.
1. Audit + snapshot: pdf2 pipeline entry points, WoA/woa_lib1 upsert, VB1 sources, planner hooks; hearts/selections/versions/board SHAs.
2. `drm1_uploads` model + API (create via storage adapter, sha dedupe, limits 15/25 MB, 40 per home, heic→jpg), OpenAPI.
3. Upload panel above Confirm in Heart + Summary (one component); drag-drop, multi-file, per-file progress.
4. Per-file kind chip (Product / Vibe / PDF) with smart defaults; caption (required, ≤120), tag chips.
5. Room + category chips from the room-fit table; free preselection from file name + caption.
6. Save product upload → staff-decision inventory row + woa_lib1.upsert (aisle at once; "waiting for 6" rule).
7. Product upload → planner "Your upload", replaces the vibe product; newer-wins with a heart; "Replaces …" + Undo.
8. Vibe upload → VB1 board (source Meeting upload) + room vibe; style look fill; "From our meetings" row.
9. PDF upload → existing free reader in the worker; status chip; memory-guard message.
10. In-meeting review sheet (reuse pdf2 components): thumbnails, boxes, title/category/room, untick, box adjust + Undo.
11. "Read with AI" button (estimate, $0.50 cap, pdf2 switch, never automatic).
12. "Add N products" → inventory + WoA + planner, "Needs review" for low confidence.
13. Remove upload + Undo (10 s); published library items never deleted.
14. Studio → Image library / WoA "From meetings" and Vibe Board "From meetings": re-categorise, move room, retitle, hide, with Undo; Owner/Designer only.
15. Live visibility to other families ≤10 s (cache invalidation).
16. Viewer: uploads in the shared viewer with caption + tags; PDFs in the in-app PDF viewer (no new tab).
17. TV mirror of an opened upload / PDF page ≤2 s; no prices.
18. Book: uploaded products on room pages by category with picture, title, caption; uploaded vibe as the room vibe image.
19. Book: "From your PDF" note (caption + pages); no raw PDF pages; amounts masked.
20. Errors: too large, caption missing, 41st upload, unreadable PDF, storage fault, all with Ref.
21. Roles (Estimator view-only; publish-edit Owner/Designer); Fresh start group (a) for uploads, library items kept.
22. Speed: 5 MB jpg to room plan ≤6 s (plan ≤3); FIX1 complex PDF to review ≤3 min.
23. Layouts 1280 / 1024 / 390 + TV; Q-2003 screenshots.
24. Tests (fixture with tiny local files, AI gated, 0 calls) + snapshot diff.
25. Independent E2E (CTO-run tester).

## Functional requirements
- REQ-2398 [always] An "Upload your dream" panel shall appear directly above Confirm in Heart and in Summary.
- REQ-2399 [event] When files are dropped or chosen, the system shall upload each with its own progress.
- REQ-2400 [always] Each picture upload shall be marked as "Product picture" or "Vibe / mood picture".
- REQ-2401 [always] Each upload shall require a caption and accept tags and a room.
- REQ-2402 [always] A product picture shall require a category, preselected from its file name and caption.
- REQ-2403 [event] When a PDF is uploaded, the system shall read it with the existing free PDF reader in the background.
- REQ-2404 [event] When the free read finishes, the system shall show a review sheet of detected products with room and category.
- REQ-2405 [optional] Where the `pdf2` switch is on, the review sheet shall offer "Read with AI" with its estimate and cap.
- REQ-2406 [event] When staff press "Add N products", the system shall save the ticked products in their rooms and categories.
- REQ-2407 [always] Every product upload and saved PDF product shall become a World of Aesthetics item in its room and category.
- REQ-2408 [always] Every vibe upload shall become a Vibe Board library item.
- REQ-2409 [always] New library items from uploads shall be visible to all families at once in their aisle or the Vibe Board.
- REQ-2410 [event] When the Owner or a Designer re-categorises, moves or hides an item in Studio "From meetings", the system shall apply it with Undo.
- REQ-2411 [always] A product upload shall count as this family's choice in its room's category, labelled "Your upload".
- REQ-2412 [always] A vibe upload shall become this room's vibe.
- REQ-2413 [always] The book shall show uploaded and PDF-extracted products in their room's category, with picture, title and caption.
- REQ-2414 [unwanted] If a file is too large, then the system shall refuse it with "<name> is too large".
- REQ-2415 [unwanted] If a home already has 40 uploads, then the system shall show "Up to 40 dream uploads per home — remove one to add more".
- REQ-2416 [unwanted] If the reader can't read a PDF, then the system shall show "Couldn't read this PDF — add products by hand" and keep the file.
- REQ-2417 [event] When an upload is removed, the system shall show an Undo toast for 10 seconds.
- REQ-2418 [always] Removing an upload shall never delete a published library item.
- REQ-2419 [always] Uploads shall be stored through the storage adapter, never as Base64 in the database.
- REQ-2420 [event] When an upload is opened, the paired TV shall show it within 2 s.
- REQ-2421 [always] Uploads, review sheets, library items, book and TV shall show no prices.
- REQ-2422 [always] Earlier confirmed versions shall never change.

## Quality
Q-1997 Tag: Drm.Speed  Scale: s from dropping a 5 MB jpg to it showing in the room plan (preview)  Meter: timing, 3 runs  Must: ≤ 6  Plan: ≤ 3
Q-1998 Tag: Drm.Pdf  Scale: min from uploading the 8-page complex FIX1 PDF (the real fixture) to the review sheet (free path)  Meter: timing  Must: ≤ 3  Plan: ≤ 1.5
Q-1999 Tag: Drm.Place  Scale: % of fixture product uploads + PDF products landing in the right room + category without a staff fix  Meter: fixture answer key  Must: ≥ 80  Plan: ≥ 90 (estimate)
Q-2000 Tag: Drm.Live  Scale: s from saving an upload to it showing in another family's WoA aisle  Meter: API timing  Must: ≤ 10  Plan: ≤ 3
Q-2001 Tag: Drm.Taps  Scale: taps from dropping a picture to it saved in the right room/category (preselection correct)  Meter: browser script  Must: ≤ 4  Plan: 2
Q-2002 Tag: Drm.AI  Scale: AI calls without the staff pressing "Read with AI" and confirming  Meter: ledger + gate  Must: 0  Plan: 0
Q-2003 Tag: Drm.Look  Scale: clipped/stretched/broken items in panel, review sheet, book at 1280/1024/390/TV  Meter: screenshots  Must: 0  Plan: 0

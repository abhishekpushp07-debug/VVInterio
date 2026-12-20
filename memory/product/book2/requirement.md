# BOOK2 — Summary + book for every family, any time (Phase 20)

Phase version: phase-20 (book2). Plan: /app/memory/product/plan_perfect.md → 20. Evidence: audit1 F16 (VV has no book or PDF before Confirm). The Owner asked to "restore the comprehensive book/PDF". Builds on BOOK1 (`book1.py`, `book1_pdf.py` reportlab, `pages/book1/BookChapter.jsx`, `BookReader`), PRE5 (`pre5.vv_book`, `sel_pages`, confirm/versions/share), HRT1 (`hrt1.py` heart data), IND2 hearts, GAL1 photos + 2D plan pages. Product rules: overview.md.

## Goal
Any family, any time, can see a beautiful price-free book of their home and choices: a page preview on the tablet/TV and a PDF. Before Confirm it is a **Draft** (watermarked, never shared, never stored). Confirm freezes it as a version, as today. The VV book is as rich as the older families' book: cover, your home and plan, InDesign choices, each room's selections, Inspiration, closing.

## Decisions (CTO)
- **VV Summary** shows a "Your choices" overview by room (from the HRT1 heart data: looks, pattern, products by category, Inspiration picks) and two buttons: "Preview book" (staff + family, opens the page reader) and "Download draft PDF" (staff).
- **VV book content** (`pre5.vv_book` extended; `book1.build` is not reused for VV):
  1. Cover with the Hindi title, family name and a cover photo: the first imported gallery photo, otherwise the first hearted look, otherwise the existing plain cover.
  2. Your home: flat code, tower, floor, the spaces with their sizes, and the 2D plan's first page as an image when one exists.
  3. InDesign: the hearted designs, boards, vibes and palettes, grouped by room and Whole home.
  4. One section per room: look, pattern, products by category, plus "Still to choose" notes.
  5. Inspiration: hearted pictures, posters and WoA items by room.
  6. Home Jewels: hidden until Phase 22.
  7. Closing.
- **Book options** (staff sheet, for every family; per family+unit; defaults = everything on):
  - Chapters on/off: Your home · InDesign · Rooms · Inspiration · Closing. The cover is always on.
  - Cover photo choice among the gallery photos, renders and hearted looks.
  - Order stays fixed (simple and safe).
  - Older families see the same toggles for their existing page kinds. With the defaults, their book stays byte-for-byte the same as today.
- **Draft:**
  - Every page of a draft (screen and PDF) has a light diagonal "Draft" mark and the eyebrow "Draft · <date>".
  - A draft is built on request, never stored, never in `pre5_versions`, never audited as a version and never served by share links or the TV share poll.
- **Confirm (VV)** keeps the PRE5 pipeline exactly (409 on missing items unless "Confirm anyway", immutable version, stored PDF, SHA-256). New versions use the richer content. Earlier stored versions and PDFs are never rebuilt or changed.
- **Older families** keep BookChapter and their review/frozen selection PDFs unchanged. They also get "Book options" and "Download PDF" as today; no draft mark (their book is already live, not versioned) (interpreted).
- **Rendering:** reportlab via `book1_pdf.render`; the draft mark is drawn only when `book["draft"]` is set, so non-draft output stays byte-identical (`test_frozen_pdf_still_identical` must pass). Images use the `large` variant, never upscaled thumbs. A threadpool build with a spinner on the button. Target ≤ 20 s for a 40-heart, 8-room VV flat.
- **Page quality:** no blank pages, no overflowing text (long names wrap or ellipsize), images `contain` inside frames and never stretched, ≤ 6 items per selections page with "(continued)" (as today).
- **TV:** when the tablet opens the page reader, the TV shows the same page (index mirrored ≤ 2 s). A draft shows its mark on the TV too.
- **Phone:** "Download draft PDF" / "Download book" uses the system share sheet (`navigator.share` with a file) where supported, otherwise a normal download.
- **No prices** anywhere in Summary, books, PDFs or the TV. The `sel_pages` key whitelist is kept and `details` text is checked for ₹ / price words.
- **Isolation:** a family's book contains only its own hearts and unit.
- **Carry-over (test code):** fix `test_tscheck_pre5_older_baseline` so it uses its own fixture family instead of the deleted 7211078ba654.

## Functional requirements
- REQ-2207 [always] The VV Summary shall show the family's choices by room before any Confirm.
- REQ-2208 [event] When "Preview book" is tapped, the system shall open the page reader with the current book.
- REQ-2209 [event] When staff tap "Download draft PDF", the system shall download a PDF of the current book.
- REQ-2210 [unwanted] If building the book fails, then the system shall show "Couldn't build the book — try again" and keep the Summary usable.
- REQ-2211 [state] While a family has no confirmed version, every book page shall carry a "Draft" mark.
- REQ-2212 [always] Draft pages shall show the eyebrow "Draft · <date>".
- REQ-2213 [always] A draft shall never be stored as a version.
- REQ-2214 [always] Share links shall never serve a draft.
- REQ-2215 [always] The VV book shall have a cover with the Hindi title, family name and cover photo.
- REQ-2216 [always] The VV book shall have a Your home section with flat code, tower, floor, spaces with sizes and the 2D plan image when one exists.
- REQ-2217 [always] The VV book shall have an InDesign section with hearted designs, boards, vibes and palettes by room.
- REQ-2218 [always] The VV book shall have one section per room with its look, pattern and products by category.
- REQ-2219 [always] Each room section shall list "Still to choose" items.
- REQ-2220 [always] The VV book shall have an Inspiration section with hearted pictures, posters and WoA items by room.
- REQ-2221 [always] The book shall end with the closing page.
- REQ-2222 [event] When staff switch a chapter off in "Book options", the system shall leave that chapter out of the preview and PDF.
- REQ-2223 [event] When staff pick a cover photo in "Book options", the system shall use it on the cover.
- REQ-2224 [always] With default options, older families' book pages and PDF shall be identical to before.
- REQ-2225 [event] When staff confirm a VV flat, the system shall create an immutable version with the richer book and stored PDF.
- REQ-2226 [unwanted] If items are missing at Confirm, then the system shall ask "Confirm anyway?" as before.
- REQ-2227 [always] Earlier confirmed versions and their PDFs shall never change.
- REQ-2228 [event] When the tablet turns a book page, the paired TV shall show the same page within 2 s.
- REQ-2229 [optional] Where the device supports file sharing, downloading the PDF on a phone shall open the system share sheet.
- REQ-2230 [always] Summary, book pages, PDFs and the TV shall show no prices.
- REQ-2231 [always] A family's book shall contain only that family's own hearts and unit.
- REQ-2232 [always] Book images shall never be stretched.
- REQ-2233 [always] Book text shall never overflow its page.

## Quality
Q-1946 Tag: Book.Speed  Scale: s to build the draft PDF for a 40-heart, 8-room VV flat (warm)  Meter: timing, 3 runs  Must: ≤ 30  Plan: ≤ 20
Q-1947 Tag: Book.Preview  Scale: s from "Preview book" tap to the first page painted  Meter: browser timing, 3 runs  Must: ≤ 4  Plan: ≤ 2
Q-1948 Tag: Book.Complete  Scale: hearted items missing from the book (vs HRT1 heart data)  Meter: API diff on the HRT1-style fixture  Must: 0  Plan: 0
Q-1949 Tag: Book.Kept  Scale: byte differences in older families' default book PDFs, frozen selection PDFs and earlier VV version PDFs  Meter: SHA-256 before/after  Must: 0  Plan: 0
Q-1950 Tag: Book.Leak  Scale: draft pages reachable via share links / version list / storage  Meter: API probe  Must: 0  Plan: 0
Q-1951 Tag: Book.Look  Scale: blank pages, stretched or blurry images, overflowing text in the PDF  Meter: page-by-page render to PNG + review, 2 fixtures  Must: 0  Plan: 0
Q-1952 Tag: Book.Price  Scale: ₹ symbols or price words in Summary, preview, PDF text, TV  Meter: text extraction + DOM grep  Must: 0  Plan: 0

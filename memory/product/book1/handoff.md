# BOOK1 handoff — "Your beautiful home as imagined" (P27)

Status: BK1.1–BK1.10 builder-done. Root iteration_70 FAILED (hearts crash, share fallback) → fixed BK1.7–BK1.10; tester iteration_91 100% (then its 2 minor findings fixed); 35/35 tests. BK1.11–BK1.12 done (iteration_71/72 notes). Awaiting root independent retest.

## What exists
- `backend/book1.py` — `GET /api/book/families/{fid}` (pages) and `/pdf` (A4 landscape). Front roles (Owner/Designer/Consultant/Front desk) read; signed-out 401.
- `backend/book1_pdf.py` — reportlab renderer: FreeSerif (Latin + Devanagari) titles, DejaVu Sans body, paper #F7F3EC, pictures from the asset's original variant, cropped to fill.
- `backend/share.py` — `GET /api/public/share/{token}/book`; share media accepts `variant=large` for book assets only.
- `backend/families.py` tv_chapter — Summary + `focus.book_page` → TV gets `book` (that page) with its images allow-listed.
- Frontend `pages/book1/` (BookPage, BookReader, BookChapter); Present Summary uses BookChapter; Stage renders `s.book`; SharePage shows the book first.

## Decisions
- Room picture = the chosen design's own room scene (indesign_styles.rooms) → else first chosen item picture. Cover = chosen design hero.
- Closing page shows only studio phone/address from Settings (cus2); nothing invented.
- No prices: tests sweep JSON, PDF text, TV and share for ₹/price/GST/MRP/rate/amount/lakh.
- Frozen Selection PDFs are stored bytes — test proves identical sha after a book is made.

## Human checks
- Q-1440: every page of the 17-page test book viewed at full size (150 dpi). Library originals are 750–1400 px, so the large room picture prints at ~120–200 dpi: sharp on screen and fine at A4, below 300 dpi offset quality. Better originals = better print.
- Hearts book (11 real-picture hearts, family 166a0fc77485, archived) eye-checked page by page at 150 dpi, incl. Inspirations you loved and a board-only Balcony.

## Renders for the Owner
- `book1/renders/01-cover.png`, `03-master-bedroom.png`, `13-balcony-next.png` (no hearts)
- `book1/renders/06-living-with-hearts.png`, `16-inspirations-you-loved.png`, `13-balcony-loved-board.png` (family with hearts)

## Hearts rules
- Source: selection.insp_hearts (key kind:id) + pic_reactions love. Room: Specific → its CAT1 room; pool picture → pool row room; poster → board room (code or render_id); else room name.
- A spread shows 4 hearts (5 when the room has no design picture); extras and roomless hearts go to Inspirations you loved (9 + 'and N more').
- Archived Specific pictures leave the book. Share/TV reuse a book cached 20 s (share 120 s).

## Tester fixture (BK1.11)
- `cd backend/e1_tests && python book1_fixture.py` → family, unit, share token. Current: family `0092ff339db0`, share `33o8SUnnshdqt9LrZF7tRHhov13nE29G` (survives pytest runs since BK1.12; archived only by scripts/archive_tscheck.py).
- Has: 2 Living pool hearts, 1 roomless pool heart (→ Inspirations you loved), live Specific sp-275c3e22c993 (Living), archived hearted Specific sp-ac8bfa576a57 (absent), WoA board MB-206 on Balcony (no design → "You loved Cinnamon Oak").
- "Your book is taking a moment": no server test hook (not allowed in production). Check it client-side by blocking `/api/public/share/{token}/book` (Playwright `page.route(... fulfill(status=500))` or DevTools request blocking); Try again then loads the book.
- Room page fields: `hearts` = the family's hearts (each has `kind`); `pieces` = the chosen design's own pieces (no `kind`); the spread shows hearts first, then pieces.

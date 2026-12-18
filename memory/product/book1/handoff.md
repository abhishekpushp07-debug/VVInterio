# BOOK1 handoff — "Your beautiful home as imagined" (P27)

Status: built, BK1.1–BK1.6 builder-done; tester iteration_90: backend 11/12 → fixed → 19/19, frontend 100%. Awaiting root independent retest.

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
- Hearts page with real hearts was not eye-checked (test family had none); layout is a 3-column grid.

## Renders for the Owner
- `book1/renders/01-cover.png`, `03-master-bedroom.png`, `13-balcony-next.png`

# BOOK2 journeys (earlier journeys stay valid unless listed in superseded)

superseded: PRE5 journeys asserting that the VV Summary says "Your selections will appear here after confirmation" with no book before Confirm.

- JRN-1658 · steps: VV flat with hearts and no confirmed version → Summary · expected: "Your choices" by room; "Preview book" and (staff) "Download draft PDF" buttons.
- JRN-1659 · steps: tap Preview book · expected: page reader opens ≤ 2 s; pages in order cover, Your home, InDesign, rooms, Inspiration, closing; every page shows the "Draft" mark and the eyebrow "Draft · <date>".
- JRN-1660 · steps: Download draft PDF · expected: a PDF in ≤ 20 s; each page has the Draft mark; the cover has the Hindi title, family name and the first gallery photo; Your home has the flat code, tower, floor, spaces with sizes and the 2D plan image.
- JRN-1661 · steps: compare the PDF with Heart · expected: every hearted design, board, vibe, palette, pattern, product, picture, poster and WoA item appears in the right room section; "Still to choose" lists the missing ones.
- JRN-1662 · steps: Book options → turn Inspiration off, choose another cover photo → Preview · expected: no Inspiration section; the new cover photo; turning it back on restores it.
- JRN-1663 · steps: after building a draft, open the share link, the versions list and the stored files · expected: share shows the pending page (or the latest confirmed version), never the draft; no new version; no new stored PDF.
- JRN-1664 · steps: staff Confirm (with all items chosen; then a copy with missing items) · expected: a new immutable version with the richer book and stored PDF, no Draft mark; missing items ask "Confirm anyway?" as before.
- JRN-1665 · steps: check earlier confirmed versions (e.g. HRT1 VV A v1, Kapoor v1) after Confirm · expected: their PDFs' SHA-256 unchanged.
- JRN-1666 · steps: older family book with default options, before vs after this phase; frozen selection PDFs · expected: byte-identical; `test_frozen_pdf_still_identical` passes.
- JRN-1667 · steps: older family → Book options → turn a chapter off → Download PDF · expected: that chapter is left out; turning it back on restores the identical PDF.
- JRN-1668 · steps: make the book build fail (backend error) · expected: "Couldn't build the book — try again"; Summary still works.
- JRN-1669 · steps: with a TV paired, open Preview book and turn 3 pages · expected: TV shows the same page within 2 s, with the Draft mark.
- JRN-1670 · steps: on a 390 px phone, tap Download draft PDF · expected: the system share sheet with the PDF (where supported), otherwise a download.
- JRN-1671 · steps: extract text from the draft and confirmed PDFs; grep Summary, preview and TV · expected: no ₹ or price words.
- JRN-1672 · steps: render every PDF page to an image (VV with 8 rooms and long names; older family) · expected: no blank pages, no stretched or blurry images, no text running off the page.
- JRN-1673 · steps: two families on the same model build drafts · expected: each book has only its own hearts.
- JRN-1674 · steps: run `test_tscheck_pre5_older_baseline` · expected: passes against its own fixture family.

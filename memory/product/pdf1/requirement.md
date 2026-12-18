# PDF1 — Catalogue PDFs become Specific pictures

Version: pdf1 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on SPEC1 (Specific pictures panel, inheritance, hides) and CAT1 (live categories). PDF work uses pymupdf (fitz), which is already in requirements.txt.

## Owner's words
"Specific will cater to category wise uploaded pics or if pdf then processes (bed, wardrobe, false ceiling etc…)"

## Decisions (root, as CTO)
- **Upload:** the same Specific pictures panel (Project, Tower, Flat, Home) accepts PDFs of up to 200 MB and 300 pages.
- **Background job:** each PDF runs as a job with a progress bar ("Page 37 of 120"). Staff can leave the page while it runs.
- **What a page gives:** every page yields its embedded pictures at their original quality, plus a page image rendered at 150 dpi.
- **Filters before review:** images smaller than 300 px on the short side, and near-duplicates found by perceptual hash, are filtered out. Logos and repeated headers are dropped too: any image repeated on more than 30% of pages counts as one. Everything filtered stays viewable under a "Filtered out (n)" view, so nothing is lost.
- **Review screen:** a grid of candidates grouped by page, with select-all per page and overall. Includes a simple crop tool, a bulk category, room and level picker, then "Add N pictures".
- **Placement:** added pictures become normal Specific items on the place the PDF was uploaded to. They follow every SPEC1 rule (inheritance, hide, edit, archive, private flag OFF).
- **Traceability:** each picture keeps its PDF name and page number ("From Hettich catalogue p. 12"). The original PDF is kept in object storage and can be downloaded by staff.
- **Unpicked candidates:** they stay in the PDF's review set for 30 days, so the Owner can come back and add more. (interpreted: POOL1 decides later whether these feed Inspirational)
- **Problem PDFs:** password-protected and broken PDFs are refused with a plain reason.

## Functional requirements
- REQ-1380 [event] When the Owner uploads a PDF to a Specific panel, the system shall store the original and start a processing job, showing progress by page.
- REQ-1381 [always] The system shall extract each page's embedded pictures at original quality and a 150 dpi page image.
- REQ-1382 [always] The system shall filter out pictures under 300 px on the short side, near-duplicates and repeated logos/headers, keeping them in "Filtered out (n)".
- REQ-1383 [event] When processing ends, the system shall show the review grid grouped by page, with select-all per page and overall.
- REQ-1384 [event] When the Owner crops a candidate, the system shall save the crop as the picture while keeping the uncropped original.
- REQ-1385 [event] When the Owner picks category, room and level and taps "Add N pictures", the system shall create N Specific items on the PDF's place.
- REQ-1386 [always] The system shall label each added picture with its PDF name and page number.
- REQ-1387 [unwanted] If a PDF is encrypted, broken, over 200 MB or over 300 pages, then the system shall refuse it with a plain reason.
- REQ-1388 [state] While a job is running, the system shall let staff leave the page and resume the review later from "PDFs on this place".
- REQ-1389 [always] The system shall keep unpicked candidates in the review set for 30 days.
- REQ-1390 [always] The system shall let staff download the original PDF.
- REQ-1391 [unwanted] If a Consultant, Front desk user or signed-out user calls the PDF upload or review APIs, then the system shall refuse with 403 (signed-out 401).
- REQ-1392 [always] The system shall make no paid AI call and add no new packages.

## Quality
```
Q-1380 Tag: Processing.Speed
       Scale: seconds to process a 40-page catalogue PDF (~30 MB) on preview
       Meter: timed job, 3 trials
       Must: 120
       Plan: 45 (estimate)
Q-1381 Tag: Extraction.Quality
       Scale: % of real product photos in a sample catalogue that appear as candidates (not filtered)
       Meter: by eye on a 40-page sample
       Must: 90
       Plan: 98
Q-1382 Tag: Noise
       Scale: logos / headers / tiny icons shown as candidates per 40 pages
       Meter: by eye
       Must: 10
       Plan: 2
Q-1383 Tag: Backend.Health
       Scale: API p95 latency increase while a 300-page job runs
       Meter: timed health calls during job
       Must: 500 ms
       Plan: 100 ms
```
A real vendor catalogue for the human check is Owner-provided. Builder tests use a generated tscheck PDF.

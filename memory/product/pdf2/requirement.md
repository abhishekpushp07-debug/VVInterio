# PDF2 — Catalogues into products and patterns (our processor + AI button)

Version: pdf2 (20 Dec 2026). Phase 5 of [../plan_present2.md](../plan_present2.md). Builds on PDF1 (`backend/pdf1.py`, `pdf1_worker.py`, `pdf1_filters.py`, `components/pdf1`: upload ≤200 MB/≤300 pages, background extraction, filters, crop, add as Specific) and PROD1/PAT1 (`vv_items` products/patterns, `vv_categories`; iteration_97 passed 8/8).

## Goal
The Owner drops a big vendor catalogue PDF onto a model space or product category and quickly turns its pictures into named, measured products (or patterns) — our own processor first, and an optional low-cost AI pass only when asked.

## Owner's words
- "A lot many times I will be providing PDF … a 100-page PDF with 200 images … do you have a plan?" (18 Dec)
- "Pdf processing is real tough so add AI button (opus 5.5 from emergent) over there to process it properly and in inexpensive way. Using index or look or words. Maximum .5 dollar per pdf. But only when clicked use AI; firstly your processor will try to process." (20 Dec)

## Decisions (root, as CTO)
- Reuse PDF1's worker, storage, filters and crop. New: the PDF can be dropped on a model **space** (target = patterns) or a **product category** (target = products), or on a space with "Sort into categories" (target = the space's categories).
- Our processor (free) per image: page number, nearby page words, headings, and any index/contents page ("Sofas … 12–18") → suggested category, product name, and size if written (e.g. "W 2100 × D 900 × H 850", "210×90 cm"). Repeated logos/headers, tiny and near-duplicate images are filtered (PDF1 rules) and duplicates of existing products are skipped.
- Review screen: pages grouped, image-only cards with suggestion chips; select all / range / by suggested category; bulk set space + category; crop; edit name/size; "Add N as products" (or patterns). Each added item keeps "PDF name · page".
- **Improve with AI** button per PDF review: Claude Opus 5.5 via the Emergent LLM key; text-first (index pages + page words + captions); small page thumbnails (≤ 512 px) only for pages with no usable text. Shows an estimate before running ("About $0.18"); hard cap **$0.50 per PDF** (stops when the next call would pass it, keeps partial results); ledger kind `pdf_ai` with per-PDF totals; never automatic; never from tests (conftest gate); Owner and Designer only. AI suggestions are shown as chips the staff accepts; nothing is added without "Add". (interpreted)
- Limits kept from PDF1 (≤200 MB, ≤300 pages, password/damaged refusals). Several PDFs can be queued.
- No prices are read into products even if the catalogue shows them.

## Functional requirements
- REQ-1750 [event] When an Owner or Designer drops a PDF on a model space, product category, or space with "Sort into categories", the system shall queue it for background extraction and show page progress.
- REQ-1751 [always] For each kept image the system shall suggest a category, a name and a size from the page words and index pages when present.
- REQ-1752 [always] The review shall group images by page with image-only cards, suggestion chips, select all / range / by suggestion, bulk space + category, crop and name/size edit.
- REQ-1753 [event] When staff tap "Add N as products" (or patterns), the system shall add them once to the chosen space/category with "PDF name · page", skipping duplicates and respecting the 100-product and 10-pattern limits with the PROD1/PAT1 messages.
- REQ-1754 [event] When staff tap "Improve with AI", the system shall show a cost estimate and run only after "Run" is tapped.
- REQ-1755 [unwanted] If the next AI call would take a PDF past $0.50, then the system shall stop, keep the suggestions so far, and say "Stopped at $0.50 for this PDF".
- REQ-1756 [always] AI runs shall be logged per PDF (calls, dollars), never start on their own, and never run from tests.
- REQ-1757 [always] The system shall never store prices from a catalogue.
- REQ-1758 [state] While the user is Consultant or Front desk, PDF upload, review and AI shall be unavailable (view-only results).
- REQ-1759 [always] Existing PDF1 Specific-picture flows and data shall keep working unchanged.

## Quality
```
Q-1750 Tag: Review.Speed
       Scale: minutes for staff to review and add 200 images from a 100-page catalogue
       Meter: tester timing with a generated 100-page test PDF
       Must: 20
       Plan: 10 (estimate)
Q-1751 Tag: Suggest.Accuracy
       Scale: % of images whose suggested category is right on a text-rich test catalogue (free processor)
       Meter: tester count on 50 images
       Must: 60
       Plan: 80 (estimate)
Q-1752 Tag: AI.Cost
       Scale: $ per PDF for Improve with AI
       Meter: pdf_ai ledger
       Must: ≤ 0.50
       Plan: ≤ 0.20
```

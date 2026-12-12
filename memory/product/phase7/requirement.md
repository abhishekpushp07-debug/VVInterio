# Cycle 7 — Plan phases 16–18: Mood boards & colour per room · Product price bands & AI price analysis · Review, remarks & Selection PDF

Version: cycle-7
Overall product: `/app/memory/product/overview.md` ("The family visit flow", Selection PDF). Pockets: `/app/memory/product/master_plan_v4.md` phases 16, 17, 18 (V16.xx–V18.xx). Design: `/app/memory/product/design_system.md` (light only; Lucid · Pearl · Droplet). Builds on cycles 1–6; every earlier journey keeps passing.

## Goal
After choosing an InDesign look and customising it, the family picks mood boards — one for the whole flat or different ones per room — with a remark (mood words) per room. The system then prices the effective selection: style base price per slot, minus replaced style items, plus chosen World of Aesthetics items and extras, retained = 0, deferred rooms excluded, as a total **range, GST exclusive**. Claude Sonnet 5.5 (Emergent LLM key) places products in price bands and writes a short narrative of cost drivers — but **the engine, never the AI, computes every number**. Finally the Review chapter shows everything with a 5–7-line remarks box, and "Confirm" freezes a beautiful A4 Selection PDF (v1, v2…).

## Functional requirements

### Mood boards & colour per room (plan phase 16)
- REQ-420 [event] When the Mood boards chapter opens, the system shall show the 60-board gallery with filters for category and the 6 colour collections.
- REQ-421 [event] When a board is opened, the system shall show its 5 colour roles with colour name and hex, material direction, swatches, products in these tones and rooms that suit it.
- REQ-422 [always] The system shall preselect the chosen style's anchor board for every in-scope room.
- REQ-423 [event] When "Use for whole flat" is tapped, the system shall assign that board to every in-scope room.
- REQ-424 [event] When a board is assigned to one room, the system shall mark that room "Custom" and keep the others "Inherited".
- REQ-425 [event] When a remark is typed for a room's board, the system shall save it as that room's mood words.
- REQ-426 [event] When 2 or 3 boards are ticked for compare, the system shall show them side by side.
- REQ-427 [unwanted] If a 4th board is ticked, then the system shall show "Compare up to 3 boards".
- REQ-428 [always] The system shall show a summary listing each room with its board and "Inherited" or "Custom".
- REQ-429 [event] When "Request samples" is tapped on a swatch, the system shall add it to the family's sample request list.
- REQ-430 [always] The system shall keep per-room board history with actor and IST time.
- REQ-431 [event] When "Undo" is tapped after an assignment, the system shall restore the previous board for that room.
- REQ-432 [event] When the board is shown on the tablet, the system shall show the same board on the paired TV without remarks.
- REQ-433 [event] When "See products" is tapped on a board, the system shall open Customise filtered to that board's tones.
- REQ-434 [always] The system shall let a Designer add a new board, approve a board per category and hide a board.
- REQ-435 [unwanted] If a board is hidden, then the system shall keep it on selections that already use it and remove it from the gallery.
- REQ-436 [event] When a board is chosen, the system shall add a timeline entry "Mood board <name> → <room>".

### Price bands & AI price analysis (plan phase 17)
- REQ-437 [always] The system shall hold, in the rate book, price bands (low–high, paise) per catalogue family × level Minimal / Modern / Luxe.
- REQ-438 [event] When a product has no band, the system shall ask Claude Sonnet 5.5 to place it in a band and store the band, confidence and reason.
- REQ-439 [always] The system shall reuse a product's stored band without a new AI call.
- REQ-440 [unwanted] If AI confidence is below 0.6, then the system shall add the product to an Estimator review queue.
- REQ-441 [event] When an Estimator overrides a band, the system shall lock it against future AI changes.
- REQ-442 [event] When an Estimator starts "Classify catalogue", the system shall classify unbanded products in the background and show progress.
- REQ-443 [always] The system shall price each slot as band × quantity × size factor from the room dimensions.
- REQ-444 [always] The system shall price a swapped slot as the style item's price removed and the chosen item's price added.
- REQ-445 [always] The system shall add extras at their band price.
- REQ-446 [always] The system shall price retained items at 0.
- REQ-447 [always] The system shall exclude deferred rooms from totals.
- REQ-448 [always] The system shall show the total as a low–high range in rupees labelled "GST extra".
- REQ-449 [always] The system shall show change versus the base style, per-room subtotals and per-category subtotals.
- REQ-450 [event] When the analysis is generated, the system shall ask Claude Sonnet 5.5 for a narrative of cost drivers and savings ideas from the engine's numbers only.
- REQ-451 [unwanted] If the narrative mentions an item or amount not in the engine output, then the system shall discard it and show the engine-only summary.
- REQ-452 [unwanted] If the AI call fails or times out (20 s), then the system shall show the engine-only summary "Detailed explanation unavailable — numbers are final".
- REQ-453 [always] The system shall pin the rate-book version used on the analysis.
- REQ-454 [always] The system shall never send supplier cost or internal fields to the AI or show them to the family.
- REQ-455 [always] The system shall give Estimator and Owner a full breakdown view with bands, confidence and source.
- REQ-456 [always] The system shall log every AI call and every override with actor and IST time.

### Review, remarks & Selection PDF (plan phase 18)
- REQ-457 [event] When the Review chapter opens, the system shall show flat details, chosen InDesign style with pictures, favourites by room and category, mood boards per room with remarks, remarks box and price analysis.
- REQ-458 [always] The system shall provide a remarks box of 5–7 lines accepting Hindi and English.
- REQ-459 [unwanted] If remarks exceed 7 lines, then the system shall show "Keep remarks to 7 lines".
- REQ-460 [event] When "Confirm selection" is tapped, the system shall freeze Selection v1 with a reference like "SEL-2026-00012-v1" and set status Confirmed.
- REQ-461 [event] When a confirmed selection is changed and confirmed again, the system shall create v2 with a changes-only appendix.
- REQ-462 [event] When the PDF is generated, the system shall produce an A4 PDF with cover, flat details, style pictures, favourites by category, mood boards with per-room mood words, remarks, price range (GST exclusive), disclaimer, reference + QR and signature area.
- REQ-463 [always] The system shall print empty remarks as ruled lines.
- REQ-464 [always] The system shall render Hindi text correctly in the PDF.
- REQ-465 [always] The system shall return the identical PDF (same hash) on every reopen of a frozen version.
- REQ-466 [always] The system shall exclude internal fields, supplier costs, staff notes and budget band from the PDF.
- REQ-467 [event] When "Share" is tapped, the system shall create an expiring link and a WhatsApp share text in the test outbox.
- REQ-468 [event] When a selection is confirmed, the system shall add a timeline entry and show "Next step: book site measurement".

## Quality requirements
```
Q-374  Tag: Price.Correctness            Scale: rupee difference between engine total and hand calculation on fixture selection
       Meter: backend test, 3 fixtures   Must: 0      Plan: 0
Q-375  Tag: AI.Hallucination             Scale: narratives shown that mention items/amounts not in engine output
       Meter: backend test, 10 runs      Must: 0      Plan: 0
Q-376  Tag: Price.Speed                  Scale: ms to recompute after a swap (engine only)
       Meter: API timing, 10 runs        Must: ≤800   Plan: ≤500
Q-377  Tag: AI.Cost                      Scale: AI calls for an already-banded product
       Meter: AI call log                Must: 0      Plan: 0
Q-378  Tag: PDF.Frozen                   Scale: hash changes on reopen of a frozen version
       Meter: backend, 3 reopens         Must: 0      Plan: 0
Q-379  Tag: PDF.Exposure                 Scale: internal fields / costs / notes / budget in PDF text
       Meter: PDF text scan              Must: 0      Plan: 0
Q-380  Tag: PDF.Look                     Scale: stretched/blurred images, clipped text, broken Hindi glyphs
       Meter: human + rendered page images  Must: 0  Plan: 0
Q-381  Tag: PDF.Speed                    Scale: s to generate PDF
       Meter: API timing, 3 runs         Must: ≤15    Plan: ≤6
Q-382  Tag: TV.Privacy                   Scale: remarks, notes, budget on TV state
       Meter: API check                  Must: 0      Plan: 0
```

# HJ1 — Collect 500 Home Jewels (Phase 13)

Phase version: phase-13 (hj1). Plan + pockets 13.1–13.25: /app/memory/product/plan_homejewels.md. Builds on existing picture importers (pictures_sources.py, pictures_auto.py, pool1.py), the SUPA storage adapter, and board-programme quality rules. Product rules: overview.md (imagery rule: Pinterest/Google inspiration only).

## Goal
A curated library of about 500 beautiful, legally usable home-decor images ("Home Jewels") in about 20 categories that aren't already in Specific or World of Aesthetics. Each image is checked as a whole picture and stored once with its licence and credit, then waits in a Studio review queue for the Owner. Nothing is shown to clients in this phase.

## Decisions (CTO)
- **Sources:** Unsplash, Pixabay, Openverse and Wikimedia Commons (licences allowed for commercial use: Unsplash/Pixabay licence, CC0, PDM, CC-BY with credit). Pinterest and Google are used only to build the search-term bank, with no download.
- **AI:** switch `hj`, cap ₹1,000 shared with HJ2. Target spend in HJ1 is ≤ ₹600. A free pre-filter runs first (size, dedupe, library tags) so AI only checks likely-good images.
- **Quotas:** ≥ 20 approved-ready per category, target 25, total ≥ 500 ready for review.
- **Staging:** items are `hj_items` with status staged / ready / held / rejected / approved. Only the Owner approves. The phase ends with items "ready" plus the Owner's review queue.

## Functional requirements
- REQ-2022 [event] When the Owner opens Studio → Home Jewels → Categories, the system shall list the proposed decor categories, marking any that clash with PROD1 categories or WoA as "Excluded".
- REQ-2023 [always] The system shall import only from Unsplash, Pixabay, Openverse and Wikimedia, with licences that allow commercial use.
- REQ-2024 [always] The system shall store for each image its source, source URL, author, licence and required credit.
- REQ-2025 [always] The system shall store no image from Pinterest or Google.
- REQ-2026 [unwanted] If an image is smaller than 1200 px on the long side, then the system shall reject it with the reason "Too small".
- REQ-2027 [unwanted] If an image matches an existing or staged image by sha256 or pHash, then the system shall reject it with the reason "Duplicate".
- REQ-2028 [event] When an image passes the free filters, the system shall run the AI whole-image check and record pass/fail with reasons.
- REQ-2029 [unwanted] If the image shows people, deities/statues, readable text/logos, watermarks, hotels/showrooms/offices/villas/outdoors, warped CGI or no clear decor item, then the system shall reject it with that reason.
- REQ-2030 [always] The system shall score each passing image for Indian-apartment fit, from 0 to 1.
- REQ-2031 [always] The system shall balance categories so that each has ≥ 20 "ready" items, with a target of 25.
- REQ-2032 [always] The system shall store each ready image once, with thumb, card, large and original variants.
- REQ-2033 [state] While the `hj` switch is OFF, the system shall make no AI call.
- REQ-2034 [unwanted] If HJ spend reaches ₹1,000, then the system shall stop AI calls and turn the switch OFF.
- REQ-2035 [event] When a run finishes, the system shall show a report: candidates, rejected by reason, ready per category, and spend.
- REQ-2036 [event] When the Owner opens the review queue, the system shall show ready items by category, with Approve / Hold / Reject singly or in bulk, and Undo.
- REQ-2037 [always] Only the Owner shall approve; Designers may hold or reject; other roles get 403.
- REQ-2038 [always] Home Jewels shall not appear in Present, TV, share or book in this phase.
- REQ-2039 [always] Tests shall use tiny local images and never call AI or external sources.

## Quality
Q-1893 Tag: HJ.Volume  Scale: items ready for review  Meter: DB count  Must: ≥ 500  Plan: ≥ 550
Q-1894 Tag: HJ.Balance  Scale: min ready items in any category  Meter: report  Must: ≥ 20  Plan: ≥ 25
Q-1895 Tag: HJ.Quality  Scale: share of a random 50 ready items that a human reviewer rejects  Meter: CTO/Owner review of contact sheet  Must: ≤ 10%  Plan: ≤ 3%
Q-1896 Tag: HJ.Legal  Scale: ready items missing licence, credit or source URL  Meter: DB query  Must: 0  Plan: 0
Q-1897 Tag: HJ.Spend  Scale: ₹ spent in HJ1  Meter: ledger  Must: ≤ 1000  Plan: ≤ 600
Q-1898 Tag: HJ.Dupes  Scale: duplicate pairs among ready items (pHash distance ≤ 6)  Meter: script  Must: 0  Plan: 0
Q-1899 Tag: HJ.Look  Scale: ready images that are blurry, dark, cluttered or off-white-balance  Meter: contact-sheet review  Must: ≤ 5%  Plan: ≤ 1%

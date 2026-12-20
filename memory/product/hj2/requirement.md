# HJ2 — Home Jewels library complete: ≥ 500, 7 tags, curation (Phase 21)

Phase version: phase-21 (hj2). Plan: /app/memory/product/plan_perfect.md → 21 and plan_homejewels.md → Phase 14 pockets (7-tag schema). Resumes HJ1 (see hj1/handoff.md and hj1/requirement.md; same `hj_items`, sources, licence rules, `hj` switch, ledger). The Owner said: "500 image cards… understand the picture, add 7 tags… perfect", with a budget of ₹1,000 for AI. Product rules: overview.md.

## Goal
At least 500 beautiful, legally clean Home Jewels, with at least 20 in every category. Each one is understood and labelled with 7 tags and has a title and a one-line description. Each is curated through a Studio review queue, and the approved set is ready for the Phase 22 store. The total AI spend across HJ1 and HJ2 never exceeds ₹1,000.

## Decisions (CTO)
- **Resume collection** using `scripts/hj1_run.py` with the HJ1 bar (beauty ≥ 8, fit ≥ 7, whole item visible, no dark/macro/mockup/people/text/commercial/outdoor/deity).
  - Add a **"food is the subject"** reject: words such as fruit, apple, orange, banana, breakfast, cake, bread, snack, plus an AI flag.
  - Re-check the current 465 ready items against it with the free word filter first; only borderline cases go to AI.
- **Thin categories first:** brass urli, wall plates, pendant, jhoomar, wall hangings and rugs.
  - Unsplash keeps its hourly window.
  - Add Indian terms to the search bank for these categories (e.g. "urli bowl flowers", "decorative wall plates", "brass pendant light", "jhoomar chandelier living room", "macrame wall hanging", "dhurrie rug").
  - Wikimedia Quality images stays capped.
  - Openverse runs anonymous within its limits.
  - Pexels is added only if `PEXELS_API_KEY` exists; never ask for it.
- **Targets:**
  - Must: ≥ 500 ready and ≥ 20 per category.
  - Plan: ≥ 25 per category and ≥ 520 total.
  - Every category is kept at ≤ 30 (best by score).
- **Budget:**
  - Hard cap ₹1,000 total for HJ1 + HJ2 (₹544.59 already spent).
  - Collection stops at ₹850 cumulative, which keeps ≥ ₹100 for tagging (estimate ₹25–60).
  - The `hj` switch turns ON only during a run and OFF at its end, on a stop or on an error.
  - Tests never call AI.
  - If the money runs out before ≥ 20 in a category, stop, report the gap honestly and keep going with free sources only.
- **7 tags per item:** category · room(s) (mapped to MOD1 space names) · style (mapped to Pattern styles) · material · colour palette · placement (ceiling / wall / table / floor / entry) · size (small / medium / statement).
  - Controlled vocabularies only.
  - Colour palette is extracted for free from the pixels (k-means, 3–5 swatches + names), not by AI.
  - The other 6 come from one cheap vision call per item (Gemini Flash class via the Universal Key, small image), with a confidence per tag. Category is checked against the HJ category.
  - Each item also gets a title (≤ 6 words) and a one-line description (≤ 18 words), with no prices or brands.
- **Low confidence** (< 0.6 on any tag) goes to a "Check tags" queue.
- **Studio → Home Jewels:**
  - review queue by category with Approve / Hold / Reject, singly or in bulk, with Undo;
  - a tag editor, singly or in bulk;
  - filters and facets by tag;
  - coverage table room × category and a gap report;
  - near-duplicate review (pHash ≤ 10);
  - "similar items" (tags + colour);
  - an audit log and CSV export (Owner);
  - credit display (author + licence) on every item.
- **Approval (delegated):** the Owner gave the CTO full authority overnight. Items that pass the strict bar and the CTO contact-sheet review are approved with the actor "CTO (on Owner's behalf)". Studio shows a banner "Approved by CTO on your behalf — review any time", and the Owner can un-approve singly or in bulk, with Undo. Only Owner-level accounts approve. Designers hold, reject and edit tags. Other roles get 403.
- **Contact-sheet review:**
  - Before approval, render 3 random sheets of 50 ready items (seeds 1, 2, 3) and review them.
  - Anything marginal (food, clutter, dark, mockup, odd crop) is rejected with a reason.
  - Target ≤ 3% marginal after the fixes.
- **Not in Present** this phase (Phase 22 shows it). Nothing in TV, share or book.
- **Production note:** the library lives in the preview database. The production pack gets a one-time, reversible export/import bundle (items + stored files by sha256 + credits), which the Owner runs after publishing. Never run it automatically.

## Functional requirements
- REQ-2234 [always] The library shall hold at least 500 ready-or-approved Home Jewels.
- REQ-2235 [always] Every category shall hold at least 20 ready-or-approved items.
- REQ-2236 [unwanted] If an image's main subject is food, then the system shall reject it with the reason "Food is the subject".
- REQ-2237 [always] Every approved item shall carry the 7 tags category, room, style, material, colour palette, placement and size.
- REQ-2238 [always] Every tag value shall come from its controlled vocabulary.
- REQ-2239 [always] The colour palette shall be extracted from the image pixels without AI.
- REQ-2240 [always] Every approved item shall have a title of at most 6 words and a description of at most 18 words, with no prices.
- REQ-2241 [unwanted] If any tag's confidence is below 0.6, then the system shall place the item in the "Check tags" queue.
- REQ-2242 [event] When Owner or Designer edits tags singly or in bulk, the system shall save them with an audit entry and Undo.
- REQ-2243 [event] When the Owner approves, holds or rejects items singly or in bulk, the system shall apply it with Undo.
- REQ-2244 [unwanted] If a role other than Owner tries to approve, then the system shall refuse with 403.
- REQ-2245 [unwanted] If a role other than Owner or Designer tries to edit, hold or reject, then the system shall refuse with 403.
- REQ-2246 [always] Items approved by the CTO shall show the actor "CTO (on Owner's behalf)".
- REQ-2247 [always] Studio shall show the banner "Approved by CTO on your behalf — review any time" while such items exist.
- REQ-2248 [always] Studio shall show coverage by room × category with a gap report.
- REQ-2249 [always] Studio shall list near-duplicate pairs (pHash ≤ 10) for review.
- REQ-2250 [event] When an item is opened in Studio, the system shall show up to 8 similar items by tags and colour.
- REQ-2251 [event] When the Owner taps "Export CSV", the system shall download every item with its tags, licence and credit.
- REQ-2252 [always] Every item shall show its author and licence credit in Studio.
- REQ-2253 [state] While no HJ run is active, the `hj` switch shall be OFF.
- REQ-2254 [unwanted] If cumulative HJ spend reaches ₹1,000, then the system shall stop AI calls and turn `hj` OFF.
- REQ-2255 [event] When a run finishes, the system shall report candidates, rejections by reason, ready per category, tags done and spend.
- REQ-2256 [always] Home Jewels shall not appear in Present, TV, share or book in this phase.
- REQ-2257 [always] Tests shall use tiny local images and never call AI or external sources.

## Quality
Q-1953 Tag: HJ.Volume  Scale: approved items  Meter: DB count  Must: ≥ 500  Plan: ≥ 520
Q-1954 Tag: HJ.Balance  Scale: min approved per category  Meter: report  Must: ≥ 20  Plan: ≥ 25
Q-1955 Tag: HJ.Quality  Scale: % marginal on 3 random contact sheets of 50 approved  Meter: CTO review  Must: ≤ 6%  Plan: ≤ 3%
Q-1956 Tag: HJ.Tags  Scale: % of a random 50 approved items with a wrong tag (any of 7)  Meter: CTO review  Must: ≤ 10%  Plan: ≤ 4%
Q-1957 Tag: HJ.Spend  Scale: ₹ cumulative HJ1 + HJ2  Meter: ledger  Must: ≤ 1000  Plan: ≤ 900
Q-1958 Tag: HJ.Legal  Scale: approved items missing licence, credit or source URL, or from Pinterest/Google  Meter: DB query  Must: 0  Plan: 0
Q-1959 Tag: HJ.Dupes  Scale: duplicate pairs among approved (pHash ≤ 6)  Meter: script  Must: 0  Plan: 0

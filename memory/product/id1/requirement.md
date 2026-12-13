# ID1 — Picture foundation (shared engine for InDesign + mood boards)

Version: id1
Plan: `/app/memory/product/plan_pictures.md` (ID1.01–ID1.25, rules §2, lanes §3). Overview: `/app/memory/product/overview.md`. Builds on cycles 1–10.5 (shared viewer, rights page, Pixabay + Unsplash keys, object storage, growth engine paused). Zero paid AI: classification and de-duplication run on free local open-source models on our own server.

## Goal
A pipeline that finds real ROOM pictures from free repositories, checks quality, classifies room type and style, de-duplicates, records licence + credit, and puts them in a fast curation queue — so ID2 can build 72 numbered designs with pictures.

## Functional requirements
- REQ-645 [always] The system shall store room pictures with room class, angle (hero / wide / detail / evening), style tags, level fit, palette (5 named colours), source, licence, credit, landing URL, focal point, size class and status (Candidate / Approved / Rejected).
- REQ-646 [always] The system shall map the 20 area types to picture classes, including kitchen shapes (straight, L, U, parallel, island), TV wall, wardrobe wall, ceiling, pooja, foyer, balcony, utility, kids, study, bath.
- REQ-647 [always] The system shall search Unsplash (official API; display by hotlink with "Photo by <name> on Unsplash" and the download ping), Pixabay (official API; stored copy, credit) and Openverse + Wikimedia Commons (CC0, PDM, CC-BY, CC-BY-SA only; credit as the licence requires), Pexels only when its key exists.
- REQ-648 [always] The system shall generate searches from a curated style × room × level keyword list written in code (no AI), budgeted per provider rate limit.
- REQ-649 [always] The system shall reject candidates below 1600 px on the long side, blurred, with visible watermark or text overlay, people as the main subject, or extreme aspect ratios, recording the reason.
- REQ-650 [always] The system shall classify room class and style with a local OpenCLIP model (zero-shot prompts) and store confidence.
- REQ-651 [always] The system shall block near-duplicates within the picture library (perceptual hash + CLIP similarity) and record the kept original.
- REQ-652 [always] The system shall extract a 5-colour palette and a focal point per picture by code.
- REQ-653 [always] The system shall show a curation queue for Designers: large grid, keyboard approve / reject / change room class / tag style, bulk actions, filters by room, style, source, confidence; Consultants denied.
- REQ-654 [optional] Where the Owner turns on Studio pre-approval, the system shall approve candidates above set confidence thresholds as "Pre-approved — designer may reject", sampled for review.
- REQ-655 [always] The system shall let Owner / Designer bulk-upload VV project photos and renders tagged by room, design, society/flat and client consent; these rank first.
- REQ-656 [event] When staff paste a Google Images or any web link, the system shall save it to the private inspiration vault; "Verify licence & import" is allowed only with licence evidence from the source page.
- REQ-657 [always] The system shall show Pinterest pins / boards only through Pinterest's official embed (linked back, not stored, not in PDF) and keep imported Pinterest references in the private vault.
- REQ-658 [always] The system shall show a coverage dashboard (room class × style: approved / candidates / needed) and provider usage vs rate limits.
- REQ-659 [always] The system shall serve pictures through the shared viewer with credit + licence, never upscaled; Unsplash images always hotlinked.
- REQ-660 [always] The system shall deliver approved picture metadata to production through an additive content pack (insert by id only).
- REQ-661 [always] The system shall keep the AI render lane built but switched off (Owner switch, budget cap), making zero AI calls in this phase.

## Quality requirements
```
Q-432  Tag: Pictures.Candidates   Scale: classified candidate room pictures with licence + credit   Meter: dashboard   Must: ≥2,000   Plan: ≥4,000
Q-433  Tag: Pictures.Accuracy     Scale: % wrong room class in 100 random approved/pre-approved   Meter: human review   Must: ≤5%   Plan: ≤2%
Q-434  Tag: Pictures.Rights       Scale: pictures without licence/credit; non-commercial or no-derivatives licences; stored Unsplash files   Meter: data audit   Must: 0   Plan: 0
Q-435  Tag: Pictures.Dupes        Scale: near-duplicate approved pairs   Meter: audit   Must: 0   Plan: 0
Q-436  Tag: Cost.AI               Scale: paid AI calls   Meter: AI log   Must: 0   Plan: 0
Q-437  Tag: Curation.Speed        Scale: pictures a designer can review per minute in the queue   Meter: timed run   Must: ≥30   Plan: ≥60
Q-438  Tag: Prod.Safety           Scale: production records changed/deleted by the pack   Meter: import test on copy   Must: 0   Plan: 0
```

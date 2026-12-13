# Cycle 9 — Source-data completeness · 10X design growth engine

Version: cycle-9
Overall product: `/app/memory/product/overview.md` (F-57, F-58; AI imagery row). Source: `/opt/vv_source/VV_Interior_V3_Build_Data.json` (+ the master PDF and two catalogue HTML files). Builds on cycles 1–8; every earlier journey keeps passing. Delivered in slices: **9A** (completeness + engine, no mass generation) then **9B** (Wave 1 generation + kitchen fill + fit data in use).

## Goal
Every section of the owner's build data is used or explicitly parked with a reason, visible in one "Source data usage" report. Then a growth engine grows the library toward the owner's own 10X goal: `growthPolicy.goal10x = 15,360` unique approved designs (baseline 1,536; stretch 30,720), counted only by the owner's **count-once rule** — "unique approved and available form or functional mechanism within each source family; no duplicate views, colours, sizes, tags or kits recomposed solely for counting".

## Pockets (Track X9, 25; add as X9.01–X9.25)
9A: 01 Source usage report · 02 Research queue import (250) · 03 Proposed families (72) as tree nodes · 04 Subcategories (132) as research topics · 05 Discovery links (120) + per-topic free searches · 06 Unresolved routes (rugs, curtains, blinds, window hardware, room joinery) · 07 Bed sizing + bench spec into fit data · 08 80 unmatched images review · 09 Asset review template on every non-supplied asset · 10 Growth targets per family · 11 Concept spec generator · 12 Count-once guard · 13 Concept image pipeline · 14 Concept review queue · 15 Growth dashboard · 16 Budget caps + waves · 17 CC0 API import (Openverse CC0/PDM, Poly Haven, ambientCG) into review · 18 Regression 9A
9B: 19 Wave 1 run · 20 Kitchen designs fill (5 distinct per level) · 21 Approved concepts into World of Aesthetics + InDesign alternatives · 22 Fit data used by "Check fit" · 23 Wave report · 24 Regression 9B · 25 Ledger + evidence

## Functional requirements

### Source data usage (9A)
- REQ-497 [always] The system shall show the Owner a "Source data usage" report listing every top-level section of the build data with record count, where it is used in the app, used count and status Used / Parked (with reason).
- REQ-498 [always] The system shall import all 250 design-research topics (46 source families, 72 proposed families, 132 subcategories) with name, kind, parent, shot brief, required check, page, source count, 10X and 20X targets, and per-level free searches.
- REQ-499 [always] The system shall show the 72 proposed families in the design tree as "Proposed" with their per-level briefs, able to receive concept designs.
- REQ-500 [always] The system shall show the 132 subcategories as research topics under their parent family and never count them as separate quota denominators.
- REQ-501 [always] The system shall list the 120 discovery links and per-topic Pexels / Unsplash / Openverse searches as "Discovery only — open free page", never auto-downloading them.
- REQ-502 [event] When a staff member imports an image found through a discovery link, the system shall require the asset review template (creator, provider, landing URL, licence, evidence, permitted uses) and keep it private until reviewed.
- REQ-503 [always] The system shall apply the unresolved-link routes: rugs → SUB081/SUB082, curtains and blinds → proposed Curtains and blinds family, window hardware → SUB079, room joinery → SUB035.
- REQ-504 [always] The system shall store bed sizing (mattress sizes, cm) and bench spec from the source as fit data, labelled "planning only".
- REQ-505 [always] The system shall show the 80 unmatched source images in a review screen with the recorded reason and an AI-suggested item match that a Designer accepts or rejects.

### Growth engine (9A)
- REQ-506 [always] The system shall show per family: baseline count, approved count, 10X target, 20X target and gap.
- REQ-507 [event] When concept generation runs for a family and level, the system shall ask Claude Sonnet 5.5 for design specs (name, form, mechanism, materials, finish, indicative dimensions, level, rooms) built from the family's commissioning ideas, research shot brief and level briefs.
- REQ-508 [unwanted] If a new spec matches an existing design's form + mechanism within the same family, then the system shall reject it as "Duplicate — count once" and log it.
- REQ-509 [event] When a spec passes the guard, the system shall generate an isolated product image and an in-room image (GPT Image 2 via Emergent Universal Key), store them privately and label them "AI concept — VV Interio".
- REQ-510 [unwanted] If a new image is a near-duplicate (perceptual hash) of an existing image in that family, then the system shall regenerate once, else mark "Needs new view".
- REQ-511 [always] The system shall place every concept in a Designer review queue and count it toward targets only after approval for at least one level.
- REQ-511a [optional] Where the Owner turns on "Studio pre-approval", the system shall approve concepts that pass an AI vision check (image matches spec, no distortion or text) for their level, label them "Pre-approved — designer may reject", and let a Designer reject any later. (interpreted: CTO policy so the library can grow without blocking on manual review; on by default for Wave 1)
- REQ-512 [event] When a Designer approves a concept for a level, the system shall make it available in the library, World of Aesthetics and InDesign alternatives for that level only.
- REQ-513 [always] The system shall run generation as resumable background waves with a per-wave design cap and a daily image cap set by the Owner.
- REQ-514 [unwanted] If the Universal Key balance runs out, then the system shall pause the wave and show "Paused — add Universal Key balance (Profile → Universal Key → Add balance)".
- REQ-515 [always] The system shall show a growth dashboard: total approved vs 15,360 and 30,720, per-family progress, wave status, images generated, rejects, duplicates caught.
- REQ-516 [event] When CC0 import runs, the system shall fetch only CC0 / public-domain results from official APIs (Openverse with licence filter, Poly Haven, ambientCG), record licence and source, and place them in review.

### Wave 1 & use (9B)
- REQ-517 [event] When Wave 1 runs, the system shall target +1× baseline per source family (about 1,536 concepts), weighted to families with the largest gap.
- REQ-518 [always] The system shall give the kitchen 5 distinct approved designs per level so no InDesign style repeats a kitchen.
- REQ-519 [always] The system shall use fit data in "Check fit" for beds, benches and items with dimensions.
- REQ-520 [event] When a wave ends, the system shall produce a wave report (generated, approved, rejected, duplicates, cost-relevant image count).

## Quality requirements
```
Q-392  Tag: Data.Coverage        Scale: build-data top-level sections neither Used nor Parked-with-reason
       Meter: usage report        Must: 0   Plan: 0
Q-393  Tag: Growth.Uniqueness    Scale: approved concepts duplicating an existing form+mechanism in the family
       Meter: guard audit + 50-sample human review   Must: 0   Plan: 0
Q-394  Tag: Growth.ImageQuality  Scale: % of sampled concept images with distortion, text artefacts or off-brief form
       Meter: human review of 100 random   Must: ≤5%   Plan: ≤2%
Q-395  Tag: Growth.Count         Scale: approved unique designs in library
       Meter: dashboard           Must (end 9B): ≥ 3,000   Plan (end 9B): ≥ 3,072; Goal: 15,360; Stretch: 30,720
Q-396  Tag: Rights.Privacy       Scale: unapproved / unreviewed assets visible to Consultant, family, TV or public
       Meter: API checks          Must: 0   Plan: 0
Q-397  Tag: Cost.Control         Scale: images generated beyond the Owner's daily cap
       Meter: job log             Must: 0   Plan: 0
Q-398  Tag: Library.Speed        Scale: s to render a 48-item grid with 3× catalogue size
       Meter: browser, 5 trials   Must: ≤2.5   Plan: ≤1.2
```

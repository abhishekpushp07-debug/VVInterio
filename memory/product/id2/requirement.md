# ID2 — Design catalogue: dozens of numbered designs per level, with pictures

Version: id2
Plan: `/app/memory/product/plan_pictures.md` (ID2.01–ID2.25, rules §2). Builds on cycles 1–10.5, ID1 (+ID1.26 auto-approval, 693 approved pictures) and MB1 (poster engine). Zero paid AI. Existing 15 InDesign styles, recipes, looks, selections and frozen PDFs must keep working.

## Goal
Families choose from 24 numbered designs per level — Minimal 01–24, Modern 01–24, Luxe 01–24 — each a coherent set of real room pictures (≥6 rooms), with recipes, looks for every flat type and a price range.

## Functional requirements
- REQ-675 [always] The system shall hold designs with code (MIN-06 / MOD-14 / LUX-03), number, level, name, one-line story, palette, materials, mood words, signature elements, anchor poster board and status (Draft / Live).
- REQ-676 [always] The system shall migrate the 15 existing styles to designs 01–05 of their level, keeping ids, recipes, looks, reactions, selections and history.
- REQ-677 [always] The system shall add 19 new designs per level (57) from briefs written in code (no AI), each distinct in palette + materials + signature elements.
- REQ-678 [always] The system shall assign room pictures to each design per room slot (living, dining, kitchen by shape, master bedroom, bedroom, kids, study, pooja, foyer, balcony, bath, wardrobe wall, TV wall, ceiling) from approved ID1 pictures and VV-owned images.
- REQ-679 [always] The system shall choose pictures by style match + palette distance to the design palette (coherence score), never using one picture as hero for more than one design and never more than 3 designs in total.
- REQ-680 [unwanted] If a room picture's palette distance to its design exceeds the threshold, then the system shall not use it for that design.
- REQ-681 [always] The system shall keep a design Draft until it has ≥6 approved room pictures including living, a bedroom and a kitchen; Live designs only appear to families.
- REQ-682 [always] The system shall source more pictures (ID1 pipeline, auto-approval v2) for rooms where designs fall short, within provider limits.
- REQ-683 [always] The system shall give each design a hero picture and a 6-picture card set, and link an anchor poster rendered with MB1.
- REQ-684 [always] The system shall create recipes for new designs with the existing recipe engine and generate looks for every flat type × Live design, keeping revision rules.
- REQ-685 [always] The system shall compute a price range per design × flat type with the existing engine.
- REQ-686 [always] The system shall give staff a design page showing every room picture with credits and the design number.
- REQ-687 [always] The system shall show the design number on cards, viewer, TV, PDF and films.
- REQ-688 [always] The system shall deliver designs + picture links to production through the additive content pack.

## Quality requirements
```
Q-443  Tag: Designs.Count      Scale: Live designs per level with ≥6 room pictures   Meter: coverage report   Must: ≥24 each   Plan: ≥24 each
Q-444  Tag: Designs.Coherence  Scale: % room pictures off the design palette/style in a 72-design contact-sheet review   Meter: builder visual review   Must: ≤5%   Plan: ≤2%
Q-445  Tag: Designs.Unique     Scale: hero pictures shared between designs   Meter: audit   Must: 0   Plan: 0
Q-446  Tag: Regression         Scale: existing selections / looks / frozen PDFs broken   Meter: suites + SHA-256   Must: 0   Plan: 0
Q-447  Tag: Cost.AI            Scale: paid AI calls   Meter: AI log   Must: 0   Plan: 0
```

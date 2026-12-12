# Phase 4B — Journeys (rev 2)

Accounts: `/app/memory/test_credentials.md`. Phase 1–4 journeys remain valid (project B-502 on L05 stays as is; its packages are now style 1 of each category).

## Look change
- JRN-159 · steps: open sign-in, Library, Calculator result, Project matrix, Flat view · expected: sky blue actions, lightest-teal surfaces, baby-pink-hint selected tabs; no green UI colour anywhere; text readable (AA).
- JRN-160 · steps: look at category names everywhere (filters, calculator, matrix) · expected: "Minimal", "Modern", "Luxe" (not "Royal").

## Masters
- JRN-161 · steps: as Designer open Masters → Projects · expected: Aranya Heights and Green Meadows listed with city, towers and flat counts; search "AH" finds Aranya.
- JRN-162 · steps: in Green Meadows add tower "I" (Iris): floors 1–6, skip none, 4 flats/floor, pattern {floor}{flat:02}, stacks 01 → 2A, 02 → 3C, 03 → 3D, 04 → 2A · expected: preview "24 flats — 12 × 2A, 6 × 3C, 6 × 3D"; confirm creates exactly 24.
- JRN-163 · steps: add tower "J" floors 1–15 with 13 skipped · expected: no floor 13 flats; preview count reflects 14 floors.
- JRN-164 · steps: create a project on Green Meadows I-101; regenerate tower I with stack 01 → 2B · expected: diff shown; I-101 kept as 2A and listed as a conflict; other stack-01 flats change.
- JRN-165 · steps: search "C-1102", "1102 C", "Green Meadows 1102" · expected: each returns Green Meadows C-1102 (3 BHK Type C).
- JRN-166 · steps: import a CSV of 5 flats with 1 bad row (unknown flat type) · expected: preview 4 valid + 1 error with reason; import adds 4.
- JRN-167 · steps: create flat type "3C" again in Green Meadows · expected: "This flat type code is already used in this project"; creating "3C" in Aranya is allowed.
- JRN-168 · steps: open flat type 3D rooms · expected: each room shows an area type (e.g. Study / home office) and size in ft.

## InDesign styles
- JRN-169 · steps: open InDesign styles · expected: 5 styles under each of Minimal, Modern, Luxe (15), each with name, story and anchor mood board; no Garden-greens anchors.
- JRN-170 · steps: open Modern · Graphite Line → Master bedroom recipe · expected: bed (King), bedside tables (Pair), wardrobe sized by wall length, dresser, false ceiling by room area; options only Modern-approved bedroom designs.
- JRN-171 · steps: create a new flat type in Green Meadows (6 rooms); tap "Create all 15 InDesign looks" · expected: 15 drafts within 30 s; every in-scope room filled; quantities follow room sizes.
- JRN-172 · steps: tap it again · expected: no duplicates (skipped or new draft revisions).
- JRN-173 · steps: open readiness for Modern on 3C · expected: no two Modern styles share the same Living / Master bedroom / Kitchen hero product (or the duplicate is flagged).
- JRN-174 · steps: override the Living sofa in 3C · Modern · Cinnamon Oak; change the Cinnamon Oak Living recipe sofa · expected: 3C keeps its override; other looks show "Update available"; applying to two selected looks creates only two new draft revisions.
- JRN-175 · steps: as Publisher bulk-activate ready looks in Green Meadows · expected: ready ones activate; PH · Luxe · Champagne Mist stays draft with "Terrace has no included default"; as Designer the same call → 403.

## Matrix & flat view
- JRN-176 · steps: open Aranya InDesign matrix · expected: 25 flat-type rows; per category 5 styles each with readiness, rooms filled, cover image and price "Indicative — GST extra — before site measurement"; renders within 5 s.
- JRN-177 · steps: open Green Meadows C-1102 · expected: flat details (3 BHK Type C, 1,450 sq ft); category tabs Minimal / Modern / Luxe (selected tab in baby-pink hint); 5 styles side by side with room images and prices.
- JRN-178 · steps: open a PH flat → Luxe · expected: Champagne Mist shows "This look is being prepared"; other 4 Luxe styles show images and prices.
- JRN-179 · steps: recompute one style price from the published rate book and the look's quantities · expected: equals the shown range after ₹1,000 rounding.
- JRN-180 · steps: open project B-502 (Phase 4) · expected: still works; its Modern package now appears as Modern style 1 (Graphite Line) for L05.

## Flat profile & quick entry
- JRN-181 · steps: select Green Meadows → Tower C → type "1102" · expected: C-1102 profile opens: 3 BHK Type C, 1,450 sq ft, floor 11, facing, ceiling height and every area with area type and L × W / sq ft.
- JRN-182 · steps: select Tower C and type "1199" · expected: "Flat 1199 is not in Tower C" with nearest numbers offered.
- JRN-183 · steps: change C-1102 Master bedroom from its type size to 13 × 14 ft · expected: marked "Differs from type"; flat type 3C and C-1202 unchanged; C-1102's InDesign prices recalculate from its own sizes.
- JRN-184 · steps: view C-1102 area summary · expected: sum of areas vs 1,450 sq ft carpet shown; a >10 % difference is flagged.

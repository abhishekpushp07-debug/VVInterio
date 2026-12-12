# Phase 4 — Journeys

Accounts: `/app/memory/test_credentials.md`. Earlier journeys JRN-1…121 remain valid.

## Sites & units
- JRN-122 · steps: as Designer search "AH" · expected: "Aranya Heights" found by alias.
- JRN-123 · steps: open Tower B floors · expected: order G, UG, 1 … 22 with "Ref" in its defined place (not alphabetical).
- JRN-124 · steps: open unit "0502" in the units list · expected: leading zero kept.
- JRN-125 · steps: open "Sharma Residence" and "Northline Advisory" · expected: no tower/flat number required.
- JRN-126 · steps: search unit "502" · expected: asked to choose Tower A, B or C before continuing.
- JRN-127 · steps: open site coverage · expected: mapped + unmapped = 528.

## Layouts
- JRN-128 · steps: open 3 BHK layouts · expected: more than one layout key under the same BHK.
- JRN-129 · steps: open L05 rev 2 plan · expected: source and orientation shown; if Provisional, "Provisional plan — not measured" visible.
- JRN-130 · steps: assign 4 more units to L05 rev 2 · expected: coverage count rises by 4.
- JRN-131 · steps: mark a unit Mirrored · expected: packages unavailable for it until verified.
- JRN-132 · steps: place a pin on BR03, zoom in/out · expected: pin stays on the same spot.
- JRN-133 · steps: rename BR02 to "Aarav's room"; reorder tour · expected: ID stays BR02; pin coordinates unchanged.
- JRN-134 · steps: set LIV and DIN to share one wall; record a +50 mm variance on that wall · expected: both rooms reference the wall; variance tied to it.
- JRN-135 · steps: enter a width as Estimated, then try to save it as Measured without the explicit action · expected: stays Estimated until "Confirm as measured" with author.
- JRN-136 · steps: create a project variant of L05 · expected: L05 rev 2 unchanged.
- JRN-137 · steps: open the layout × theme grid · expected: 75 cells; each shows room coverage and a direct action for missing views.

## Packages
- JRN-138 · steps: rename theme "Minimal" label to "Minimal Calm"; open a package · expected: references intact (code unchanged).
- JRN-139 · steps: create a second Modern package for L05 · expected: "A package already exists for this layout and theme".
- JRN-140 · steps: copy Modern room structure to Royal · expected: slots copied; options not approved for Royal not copied.
- JRN-141 · steps: open the L05 Modern LIV room canvas · expected: plan, scene and decision list side by side; hotspots each have a text control; Decorative props flagged and absent from estimate lines.
- JRN-142 · steps: add a "Side tables" slot with included count Pair · expected: shows "1 pair (2 pieces)".
- JRN-143 · steps: list replacements for a 1,800 mm left-hand slot · expected: only compatible widths, left-hand and supported finishes listed; eligible count shown.
- JRN-144 · steps: mark a required slot empty and try to release · expected: release blocked listing the slot.
- JRN-145 · steps: run readiness for all three themes · expected: per-room missing work listed or "Ready".
- JRN-146 · steps: preview Modern with example flat B-502 · expected: every room's included default shown, no clicks.
- JRN-147 · steps: as Publisher activate Modern rev 1; try to edit it · expected: activation succeeds; edit requires new draft revision.
- JRN-148 · steps: create rev 2 changing one default; compare rev 1 vs rev 2 · expected: changed default and media highlighted.
- JRN-149 · steps: as Designer try to activate (API) · expected: refused (403).

## Projects & resolution
- JRN-150 · steps: create project "Test family — B-502" theme Modern · expected: pinned L05 rev 2 + Modern active revision; 15 rooms each show "Included · Modern".
- JRN-151 · steps: mark BAL out of scope · expected: no supply lines for BAL.
- JRN-152 · steps: retain the sofa in LIV · expected: LIV sofa line shows zero new supply; listed in retained list; other LIV slots unchanged.
- JRN-153 · steps: omit the DRW console · expected: shows "Omitted" (distinct from untouched).
- JRN-154 · steps: replace BR01 bed with a compatible variant · expected: override shown; change log has before/after, actor, time.
- JRN-155 · steps: in a five-bedroom setup replace one bed and retain another · expected: 3 included, 1 replaced, 1 retained; estimator lines show 4 supplied beds.
- JRN-156 · steps: freeze review digest; read it 5 times · expected: identical content and hash each time; line keys match the on-screen keys.
- JRN-157 · steps: publish a new layout mapping affecting the project · expected: project flagged for review, still pinned to its version.
- JRN-158 · steps: upgrade the project to Modern rev 2 · expected: conflicts listed for confirmation before applying.

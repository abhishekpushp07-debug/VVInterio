# SIM1 — Simple Add: Society → Tower → Flat

Version: sim1 (Dec 15 2026). Plan: [../plan_simple.md](../plan_simple.md) (Owner's words + CTO design + 25 pockets). TOP PRIORITY — before FM2b / FM3.

## Goal
The Owner adds a society, its towers and a flat with its rooms, sizes and uploads in a few plain steps — no flat types, matrix, floors or availability on screen — and the flat is immediately ready to present.

## Functional requirements
### Societies and towers
- REQ-950 [always] The system shall show a "Societies" screen of cards with search and one "+ Add society" (name, area / city, optional cover photo).
- REQ-951 [always] The system shall show inside a society its towers, with "+ Add tower" accepting one name or a range ("T1–T6" → 6 towers).
- REQ-952 [always] The system shall let staff edit and delete societies and towers; delete archives with Undo and is refused, with the reason, when families use them.
- REQ-953 [always] The system shall let staff add videos (YouTube), walkthrough links, a 2D plan and 3D views on a tower, marked "applies to all flats in this tower", and optionally on a society for all its towers.
### Flats
- REQ-954 [always] The system shall show inside a tower its flats (code, rooms summary, uploads count) and one "+ Add flat".
- REQ-955 [event] When staff type a flat code, the system shall set the floor from it (303 → 3, 1102 → 11, G01 → 0), editable.
- REQ-956 [always] The system shall show room tabs on top of the flat form: Living, Dining, Living + Dining, Kitchen, Master bedroom, Bedroom, Kids room, Study, Pooja, Foyer, Balcony, Utility, Bath, Store, Other.
- REQ-957 [event] When staff tap a room tab, the system shall add that room's section with an editable name and its size as length × width in feet and inches; tapping the same tab again adds another (Bedroom 2, Bedroom 3).
- REQ-958 [always] The system shall let staff remove or rename a room section.
- REQ-959 [always] The system shall show on the flat form every upload inherited from its tower and society, labelled "from Tower T1" / "from Vinayak", each with a hide switch for this flat, plus "+ Add" for the flat's own videos, walkthroughs, 2D plan and 3D views.
- REQ-960 [event] When staff save a flat, the system shall make it ready to present: looks and fitted options prepared in the background (HOT1 / FIT1), media resolved (flat → tower → society).
- REQ-961 [always] The system shall offer "Same as flat …" to copy another flat's rooms and sizes into the form.
- REQ-962 [event] When staff press "Copy to flats" and give codes or a range (103, 203, 403 or 103–1503 step 100), the system shall create those flats with the same rooms, sizes and own uploads, skipping codes that exist.
- REQ-963 [event] When staff edit a flat whose details are shared with other flats, the system shall ask "Change only 303, or all N flats with the same details?" and do exactly that.
- REQ-964 [always] The system shall let staff delete a flat (archive + Undo), refused with the reason when a family uses it.
### Behind the scenes
- REQ-965 [always] The system shall map flats with identical rooms and sizes in the same society to one hidden flat type, and create a new one otherwise, so looks, fitted options and pictures are reused.
- REQ-966 [always] The system shall show every existing society, tower and flat in the new screens without changing their data.
- REQ-967 [always] The system shall not show availability, floors as a separate step, flat types, matrix or looks in this flow.
- REQ-968 [always] The system shall keep the old Masters, flat-type library, matrix, looks and fitted-options screens under an "Advanced" menu for Owner / Designer.
### All
- REQ-969 [always] The system shall build in the LG kit (light, no green), work on phone and tablet, make no paid AI call, and keep MAS1 / PRES1 / FM1 / FM1b / FIT1 / HOT1 behaviour, chosen designs, active looks and frozen PDFs unchanged.

## Quality
```
Q-815  Tag: Ease.Society   Scale: taps from Societies to a society with 6 towers   Meter: e2e   Must: ≤6   Plan: 4
Q-816  Tag: Ease.Flat      Scale: taps + fields to add flat 303 with 6 rooms and sizes   Meter: e2e   Must: ≤20 taps   Plan: ≤15
Q-817  Tag: Ease.Copy      Scale: s to create 14 identical flats with "Copy to flats"   Meter: e2e   Must: ≤30   Plan: ≤10
Q-818  Tag: Ready          Scale: s from Save to the flat's meeting showing choosable designs + fitted options   Meter: 3 runs   Must: ≤30   Plan: ≤10
Q-819  Tag: Inherit.Right  Scale: flats showing wrong / missing inherited media across 10 flats with tower + society + own uploads + hides   Meter: script + UI   Must: 0   Plan: 0
Q-820  Tag: Plain          Scale: words "flat type", "layout", "matrix", "available", "unavailable", "looks" visible in the simple flow   Meter: DOM scan   Must: 0   Plan: 0
Q-821  Tag: Data.Safe      Scale: changed existing records / chosen designs / active looks / frozen PDFs   Meter: before/after diff   Must: 0   Plan: 0
```

## Journeys
- id: JRN-629
  steps: Owner opens Societies → "+ Add society" Vinayak, Pune → opens it → "+ Add tower" T1–T6.
  expected: Vinayak with 6 towers in ≤6 taps.
- id: JRN-630
  steps: Open Tower T1 → add a YouTube video and a walkthrough link and a 2D plan "for all flats in this tower".
  expected: Saved on the tower with "applies to all flats in this tower".
- id: JRN-631
  steps: T1 → "+ Add flat" → code 303 → tap tabs Living + Dining, Kitchen, Master bedroom, Bedroom, Bedroom, Pooja → enter sizes (e.g. 12′6″ × 15′8″) → Save.
  expected: Floor shows 3; 6 room sections exactly as tapped (Bedroom 2 / Bedroom 3 auto-named); no availability, flat type or matrix on screen; saved in ≤20 taps.
- id: JRN-632
  steps: Open the flat form of 303 again.
  expected: The tower's video, walkthrough and 2D plan show "from Tower T1" with hide switches; "+ Add" for its own.
- id: JRN-633
  steps: Add an own video to 303; hide the tower's walkthrough for 303.
  expected: 303's meeting shows tower video + own video, tower 2D plan, no walkthrough; 403 (from tower) still shows the walkthrough.
- id: JRN-634
  steps: "Copy to flats" 403, 503–1503 step 100.
  expected: 12 flats created in ≤30 s with the same rooms; existing codes skipped and listed.
- id: JRN-635
  steps: Edit Bedroom size on 503.
  expected: Asked "Change only 503, or all 13 flats with the same details?"; choosing "only 503" changes just 503.
- id: JRN-636
  steps: Save a flat, then start its meeting → Designs.
  expected: Within ≤30 s designs are choosable and fitted options show for its rooms.
- id: JRN-637
  steps: Open Green Meadows, Aranya, VV Proof in the new screens; open Advanced.
  expected: Existing towers / flats shown, data unchanged; Advanced holds the old Masters, flat-type library, matrix, looks, fitted options.
- id: JRN-638
  steps: Delete a flat with no family (Undo); try deleting a flat with a family.
  expected: Undo restores; the second is refused with the family's name.
- id: JRN-639
  steps: Do JRN-629..631 at 390 px.
  expected: Works on a phone; room keypad usable.
- id: JRN-640
  steps: Before/after diff; AI log; re-run MAS1 / PRES1 / FM1 / FIT1 checks.
  expected: No change to existing data; 0 paid AI; checks pass.

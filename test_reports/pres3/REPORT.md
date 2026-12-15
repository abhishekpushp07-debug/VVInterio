# PRES3 — Customise with every library · on/off toggles · + Add · 30–40+ items in Review (Dec 15 2026)

Status: built and self-checked. Independent check iteration_48 passed (backend 24/24 PRES3 tests plus all regression suites; frontend flows all work), and every issue it raised is fixed. Waiting for the Owner's tester.

## Also done this round
- Present nesting warning fixed: the Mood boards board card no longer has swatch buttons inside a button. 0 validateDOMNesting warnings at 1440 / 1024 / 390.
- Owner-only **Delete family**: a soft delete, shown in the timeline, with Undo in the toast and Families → Recently deleted → Restore. It is blocked (400) when the family has a confirmed Selection. Non-owners get 403.
- Housekeeping: 6 tscheck families without a confirmed Selection (tscheck-pres2-* and others) were soft-deleted. 2 confirmed ones (tscheck-pres2-rev-*) were archived. The Guest-meeting check families were already archived.

## What each source holds (REQ-832)
- `items` (2,422): the real product designs. Interior Library 1,536, VV concept designs 163 (the approved `concepts` are already items), ceiling library 325, design studio 398 (almost all TEST residue, filtered out).
- `concepts` (201): VV product designs. The 162 approved ones are already items; 31 are in review and 8 rejected, and those are not offered.
- `free_refs` (138): CC0 "inspiration only" pictures. The single-product ones are connected as **reference designs, made to order** with "Size to be confirmed": Sofa sets, Wardrobes, Ceilings, Puja and Lighting.
- `room_styles` (1,440): design templates (slot lists per style and room), not products. Not offered as options.

## What was built
- **Options per slot.** "Matches this design" first, then "More from our library". Every source is included, and unreviewed items are labelled "Level not reviewed". Only options that fit the room by the FIT1 rules are shown: bed size, sofa type, kitchen shape, floor wardrobe and width against the longest wall. Options with no size show "Size to be confirmed". Filters: level, colour, material and search. If the design's own pick is too big, the line says "Too big for this room".
- **On/off toggle** on every item: slots, added items, finishing touches and custom items. An item switched off is greyed as "Not taking" and left out of the price totals and new PDFs. The TV greys it too.
- **+ Add.** From our libraries: categories, or a search across every library. Or a **custom item**: name, remarks and an optional photo stored privately in Object Storage. Custom items can be edited and removed, and remarks on added items can be edited.
- **Finishing touches** per room, from the libraries and matched to the level: soft furnishings, small storage, accessories and reference lighting. Families the room already has are skipped. They are priced like extras but count as part of the design.
- **Review → "Everything in your flat".** Per room: the PRES2 colours, then Furniture / Storage / Finishing touches / Custom items, each item with its toggle.
- **New Selection PDFs only:** items grouped with counts, custom remarks, and a "Not taking:" line.
- **Staff catalogue gap list** (Customise → Catalogue gaps): 23 categories with fewer than 30 options, the most used in meetings first.

## Quality (evidence in this folder)
| Q | Result |
|---|---|
| Q-764 Choice.Depth | Median options per key slot (bed / sofa / wardrobe / dining / TV): 62–64 per flat over 3 flats (`fit_audit.json`) |
| Q-765 Fit.Respect | 0 offered options break FIT1 on an independent re-check over 3 flats (P-101 small bedroom: 73 king/queen beds hidden) |
| Q-766 Ease.Toggle | 1 tap |
| Q-767 Ease.Add | Library item: 2 taps after typing "fridge". Custom item with photo: 4 taps |
| Q-768 Review.Depth | P-101 (3BHK) with a design: 57 items in Review (4 of them not taking) |
| Q-769 Carry | 10 changes made (off / add / custom / swap); Review vs new PDF mismatches = 0 (`carry_check.py --check`, a dry run, nothing saved) |
| Q-770 Speed | Option sheet opens in 0.41–0.53 s in the UI; the API takes about 0.02 s (median 0.16 s round trip, max 0.39 s) |
| Q-771 Safety | 41/41 frozen PDFs identical. 0 AI calls since the start (total 1,222). 0 active-look changes. The only design choice was on the P-101 proof family, which had none before. `units` and `layouts` hashes are unchanged |

**`layout_revs` hash changed.** 2 BHK Type A rev 1 has a new `updated_at`. It was written by the existing FIT1 regression test `test_resize_rebuild_and_revert`, which resizes a room and reverts it. PRES3 does not write any flat or flat-type data.

Screens at 1440 / 1024 / 390: customise_room, options_bed, options_small_bedroom, review_items. At 1440 only: toggle_off, add_fridge, add_custom, custom_added, gap_list. TV: tv_customise.jpg. options_filters_1920.jpg checks the filter row fix. PDF: carry_check.pdf and pdf_living_page.png.

## Notes for the Owner
- The libraries hold **no decor** (art, vases, rugs) and **no real fridges**. The fridge search finds appliance niches and towers and a kitchen run instead. Lighting is only 5 reference designs. All of this is on the gap list.
- The P-101 proof family now has "Rice Paper" (Minimal) chosen plus the 10 carry-check changes, so the tester can see the full flow. Undo with `carry_check.py --revert` and an undo-choose.
- Two TEST custom-item photos from the tester's run are unused private assets (no cleanup yet).
- The "+ Add" category chips show the raw library count. Items that are too big are hidden once a chip is opened.

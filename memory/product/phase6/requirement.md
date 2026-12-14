# Cycle 6 — Plan phases 13–15: InDesign selection with the family · World of Aesthetics (customise in-flow) · World of Aesthetics top menu & favourites

Version: cycle-6
Overall product: `/app/memory/product/overview.md` ("The family visit flow"). Pockets: `/app/memory/product/master_plan_v4.md` phases 13, 14, 15 (V13.xx–V15.xx). Design: `/app/memory/product/design_system.md` (light only; Lucid · Pearl · Droplet; teal sidebar; faded baby-pink selected states). Builds on cycles 1–5; every earlier journey keeps passing.

## Goal
Inside Present mode, the family sees the 5 ready-made InDesign looks for **their own flat type** in Minimal / Modern / Luxe, reacts, compares and chooses one. The "Customise" chapter then opens **World of Aesthetics inside that chosen look**: room by room they see what is included, swap items for compatible alternatives, add extras, heart favourites — all saved on the family's selection. World of Aesthetics is also reachable from the top menu (Shop by room · Shop by category · Mood boards & colours · Inspiration & films) where hearts can be saved to a family.

## Names
- Look = an active InDesign look for flat type × category × style (cycle 4B). Slot = one line of a room recipe in that look (category, included item, quantity).
- Effective selection = the chosen look + the family's swaps, extras, removals. Stored on the family selection (existing `projects` model), never on the look itself.
- Price numbers in this cycle: style price ranges from cycle 4B and per-swap "price change" only as band labels already available; full AI price analysis is cycle 7. Prices stay hidden until "Show prices" is on.

## Functional requirements

### InDesign selection with the family (plan phase 13)
- REQ-365 [event] When the presentation reaches the InDesign chapter, the system shall show category tabs Minimal · Modern · Luxe with the selected tab in the faded baby-pink droplet state.
- REQ-366 [always] The system shall show the 5 styles of the selected category for the family's own flat type only.
- REQ-367 [always] The system shall show on each style card the cover, style name, 2-line story, 5-colour palette and, while prices are shown, the price range with "GST extra".
- REQ-368 [unwanted] If a style's look for this flat type is not active, then the system shall show the card as "Being prepared" and disable "Choose this style".
- REQ-369 [event] When a style card is opened, the system shall show a room-by-room tour using the flat's own room sizes.
- REQ-370 [always] The system shall hide rooms the family marked deferred from the tour.
- REQ-371 [always] The system shall label retained furniture in the tour "Yours (retained): <item>".
- REQ-372 [event] When the family taps Love / Maybe / No on a style, the system shall save that reaction on the family selection.
- REQ-373 [event] When up to 3 styles are ticked for compare, the system shall show them side by side room by room.
- REQ-374 [unwanted] If a 4th style is ticked for compare, then the system shall show "Compare up to 3 styles".
- REQ-375 [event] When the consultant types a note on a style, the system shall save it as staff-only and never show it on the TV.
- REQ-376 [event] When "Choose this style" is tapped, the system shall set it as the family's chosen look and pin that look's revision number.
- REQ-377 [event] When a style is chosen, the system shall add a timeline entry "Chose <style> (<category>)".
- REQ-378 [event] When "Undo" is tapped within the confirmation toast, the system shall restore the previous choice.
- REQ-379 [event] When the family switches to another style after customising, the system shall keep swaps whose category exists in the new look and list the dropped ones under "Could not carry over".
- REQ-380 [always] The system shall keep a history of every style choice with actor and IST time.
- REQ-381 [always] The system shall show the paired TV the same category, style and room as the tablet, without notes or prices unless prices are shown.
- REQ-382 [always] The system shall show "Why this style" text built from the family's brief likes and the style story. (interpreted: rule-based text; no AI in this cycle)

### World of Aesthetics — customise in-flow (plan phase 14)
- REQ-383 [event] When a style is chosen and the Customise chapter opens, the system shall open World of Aesthetics scoped to that look with a room switcher.
- REQ-384 [unwanted] If no style is chosen, then the system shall show "Choose an InDesign style first" with a button back to the InDesign chapter.
- REQ-385 [always] The system shall list each in-scope room's included items with image, name, category and quantity.
- REQ-386 [event] When a slot is opened, the system shall show compatible alternatives approved for that category and the look's level.
- REQ-387 [event] When "Use in my flat" is tapped on an alternative, the system shall replace the slot's item in the effective selection and mark the slot "Changed".
- REQ-388 [event] When "Restore included" is tapped on a changed slot, the system shall put back the look's original item.
- REQ-389 [event] When "Add as extra" is tapped, the system shall add the item to that room as an extra line.
- REQ-390 [event] When an extra is removed, the system shall delete it from the room.
- REQ-391 [event] When the heart is tapped on any item, the system shall save it as a favourite of this family for that room.
- REQ-392 [always] The system shall let one slot hold several favourites while only one is "Final pick".
- REQ-393 [unwanted] If an alternative's stored width does not fit the room wall, then the system shall show a "Check fit" warning on it. (interpreted: dimensions are estimates; warning, not block)
- REQ-394 [always] The system shall show a changes counter per room ("3 changes").
- REQ-395 [always] The system shall keep a change log with actor, IST time, room, old item and new item.
- REQ-396 [event] When "Undo last change" is tapped, the system shall revert the most recent change.
- REQ-397 [always] The system shall never let swaps change retained items.
- REQ-398 [always] The system shall provide search within a room and filters for category, colour and material.
- REQ-399 [event] When an item is opened, the system shall show its detail with all image views at native sharpness.
- REQ-400 [event] When a note is added to an item, the system shall save it on the family's line for that item.
- REQ-401 [event] When "Apply to rooms…" is used, the system shall preview the affected rooms before applying the swap to each.
- REQ-402 [unwanted] If the selection changed on another device since it was loaded, then the system shall show "Updated on another device — reload" and not overwrite.
- REQ-403 [always] The system shall show the TV the current room and item being viewed, without notes.

### World of Aesthetics — top menu & favourites (plan phase 15)
- REQ-404 [always] The system shall show "World of Aesthetics" in the top menu with Shop by room · Shop by category · Mood boards & colours · Inspiration & films.
- REQ-405 [always] The system shall let browsing filter by level Minimal / Modern / Luxe.
- REQ-406 [always] The system shall show item counts per room and per category.
- REQ-407 [event] When a heart is tapped with no family open, the system shall save it to a guest board.
- REQ-408 [event] When "Attach to family" is used on a guest board, the system shall move its favourites to the chosen family's selection.
- REQ-409 [event] When a heart is tapped while a family is open, the system shall save the favourite to that family.
- REQ-410 [always] The system shall show a family's favourites page grouped by room and by category.
- REQ-411 [event] When a favourite is removed or moved to another room, the system shall update the favourites page immediately.
- REQ-412 [always] The system shall show a "Fits your flat" badge on items whose category has a slot in the open family's chosen look.
- REQ-413 [always] The system shall show recently viewed items and similar products on item detail.
- REQ-414 [always] The system shall give every product a deep link that opens its detail.
- REQ-415 [optional] Where Public-safe mode is on, the system shall show only items with Public rights.
- REQ-416 [event] When "Share favourites" is tapped, the system shall create an expiring read-only link without prices or internal fields.
- REQ-417 [always] The system shall show favourites in Present mode and hand them to Customise as candidate swaps.
- REQ-418 [always] The system shall show Owner a "Most favourited" report.
- REQ-419 [always] The system shall show the Mood boards & colours and Inspiration & films entries using existing mood boards and Films. (interpreted: per-room board assignment is cycle 7)

## Quality requirements
```
Q-365  Tag: Selection.Integrity          Scale: % of choose/swap/undo actions whose saved state matches screen after reload
       Meter: e2e, 20 actions            Must: 100%   Plan: 100%
Q-366  Tag: Selection.Isolation          Scale: favourites/swaps visible in another family's selection
       Meter: e2e, 2 families            Must: 0      Plan: 0
Q-367  Tag: TV.Privacy                   Scale: notes, budget, phone, prices(when hidden) on /tv state
       Meter: API check of tv state      Must: 0      Plan: 0
Q-368  Tag: TV.Sync                      Scale: ms from tablet change to TV update
       Meter: browser, 5 trials          Must: ≤1500  Plan: ≤800
Q-369  Tag: WoA.Speed                    Scale: s from tap to product grid rendered (48 items)
       Meter: browser, 5 trials          Must: ≤2.5   Plan: ≤1.2
Q-370  Tag: Image.Quality                Scale: product images upscaled beyond native size or stretched
       Meter: human + DOM size check     Must: 0      Plan: 0
Q-371  Tag: Ease.FirstUse                Scale: minutes for a consultant to choose a style and make 3 swaps unaided
       Meter: human                      Must: ≤5     Plan: ≤2 (estimate)
Q-372  Tag: Device.Tablet                Scale: horizontal overflow / overlapping controls at 768px and 1024px
       Meter: browser screenshots        Must: 0      Plan: 0
Q-373  Tag: Share.Exposure               Scale: prices or internal fields in shared favourites link
       Meter: API + page text check      Must: 0      Plan: 0
```

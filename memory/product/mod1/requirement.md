# MOD1 — Model flats + spaces

Version: mod1 (20 Dec 2026). Phase 2 of [../plan_present2.md](../plan_present2.md). Builds on VV1 (Veena Vatika module, towers, hand-entered flats; iteration_93 passed). Context: [../overview.md](../overview.md).

## Goal
In a tower, the Owner creates one or more model flats from real flats, gives each its spaces, sizes, walkthrough, gallery and plans, and points any flat of the tower at a model with a dropdown — the flat then shows the model's pack without any file being copied.

## Owner's words
- "There should be a place in those tower sections to create a model flat … It will ask me, 'Which flat?' … We'll select … 101 … We'll provide the dimensions for it. We'll provide the assets for it … Then there will be an option to say 'Confirm.'" (18 Dec)
- "I will see all my 144 flats of that tower … there should be an option or dropdown … which model you want to apply. We'll click 101." (18 Dec)
- "Suppose I want to create one more model … attach to it, say, 508 … when we go to 202 … I will see two model options." (18 Dec)
- "All the assets of those will not be copied … so our website doesn't become slow. Rather, they all take it from one place." (18 Dec)
- "What is the walkthrough link? What is the gallery link? Upload the 2D plan. Upload the 3D plan. Everything should be optional." (18 Dec)
- "Per room first add spaces = say example only 8 spaces like living room, dining, kitchen, master bedroom, bedroom 2, guest room/child room, study, balconies." (20 Dec)

## Decisions (root, as CTO)
- A model belongs to one tower and points to one reference flat of that tower (the flat it is "made from"). Name defaults to "Model <code>" (e.g. "Model 101"), editable; optional flat type link.
- Spaces: "Add spaces" offers the 8 suggestions as toggle chips (all on by default) plus "Add another" with a free name; spaces can be renamed, reordered, removed. Each space has an optional size (length × width) with a ft/m toggle shown in both units.
- Pack fields (all optional): walkthrough link + default mode (Auto walk / Gallery / 360 / Plan), gallery link, 2D plan file, 3D plan file (images or PDF, Object Storage).
- Status: Draft / Confirmed. Phase 2 Confirm needs at least one space; a checklist shows what is still empty (e.g. "No 2D plan yet"). Phases 3–4 add the pattern and product minimums to this checklist. (interpreted)
- Flats store only `model_id`. Resolution for walkthrough, gallery, plans and spaces: flat's own value (if set) → model → tower → project. Editing a model changes what every flat using it shows, immediately.
- A flat can have no model ("No model"). Changing or removing a flat's model never deletes anything. A model used by flats can't be deleted ("Used by 37 flats — remove it from them first"); it can be archived (hidden from dropdowns, flats keep it).
- The reference flat automatically uses its own model.
- Same red module look, little text, toggles. Owner/Designer edit; Consultant/Front desk view. No prices.

## Functional requirements
- REQ-1630 [event] When an Owner or Designer taps "Create model flat" on a tower page, the system shall ask for the reference flat from that tower's flats.
- REQ-1631 [event] When the reference flat is chosen, the system shall create a Draft model named "Model <code>" that the reference flat uses.
- REQ-1632 [always] The model page shall show sections: Spaces · Walkthrough · Gallery · Plans, and a completeness checklist.
- REQ-1633 [event] When adding spaces, the system shall offer Living room, Dining, Kitchen, Master bedroom, Bedroom 2, Guest/Child room, Study, Balconies as toggles plus a free-name "Add another".
- REQ-1634 [event] When an Owner or Designer renames, reorders or removes a space, the system shall save it.
- REQ-1635 [event] When a size is entered for a space, the system shall save it and show it in feet-inches and metres.
- REQ-1636 [event] When a walkthrough link is saved on a model, the system shall store it with its default mode and offer Auto walk and Gallery preview buttons.
- REQ-1637 [event] When a gallery link or a 2D/3D plan file is added, the system shall store it (files in Object Storage with thumbnails).
- REQ-1638 [event] When an Owner or Designer taps Confirm, the system shall confirm the model if it has at least one space, otherwise say "Add at least one space first".
- REQ-1639 [always] The tower page shall show a "Model" dropdown on every flat listing that tower's non-archived models and "No model".
- REQ-1640 [event] When several flats are selected and a model is chosen, the system shall apply it to all of them at once.
- REQ-1641 [always] Each model shall show "Used by N flats" with the list.
- REQ-1642 [always] A flat's walkthrough, gallery, plans and spaces shall resolve from the flat's own value, then its model, then its tower, then its project.
- REQ-1643 [always] Applying or changing a model shall store only the model reference on the flat and copy no files or items.
- REQ-1644 [unwanted] If a model used by flats is deleted, then the system shall refuse with "Used by N flats — remove it from them first" and offer Archive.
- REQ-1645 [event] When a model is archived, the system shall hide it from dropdowns and keep it on flats that use it.
- REQ-1646 [always] Every model create, edit, confirm, archive and apply shall be logged in Recent changes; bulk apply shall have Undo for 30 days.
- REQ-1647 [state] While the user is Consultant or Front desk, model pages and dropdowns shall be view-only.
- REQ-1648 [always] The system shall leave every existing project, flat, family, selection, tour link, board and PDF unchanged.

## Quality
```
Q-1630 Tag: Apply.Speed
       Scale: seconds to apply a model to 144 selected flats and see it on all rows
       Meter: browser timing, 3 trials
       Must: 3
       Plan: 1 (estimate)
Q-1631 Tag: Lightness
       Scale: files or spec items created when a model is applied to N flats
       Meter: Object Storage + DB counts before/after
       Must: 0
       Plan: 0
Q-1632 Tag: Resolve.Speed
       Scale: ms for a flat's resolved pack API
       Meter: API timing, 20 calls
       Must: 300
       Plan: 80 (estimate)
Q-1633 Tag: Guard
       Scale: unintended changes to existing data after tests
       Meter: guard diff
       Must: 0
       Plan: 0
Q-1634 Tag: Ease
       Scale: minutes for the Owner to create a model with 8 spaces and a walkthrough, unaided
       Meter: human
       Must: 5
       Plan: 2 (estimate)
```

# VV1 — Veena Vatika foundation (red module)

Version: vv1 (20 Dec 2026). Phase 1 of [../plan_present2.md](../plan_present2.md). Context: [../overview.md](../overview.md).

## Goal
The Owner sets up the Veena Vatika project in its own red Studio module: six towers with target flat counts, every flat typed in by hand inside its tower, and each tower's walkthrough link — ready for model flats in Phase 2.

## Owner's words
- "Name is Veena vatika and 528 flats to be added manually and inside towers. Aqua has 48 flats with flat code, Marine has 144, Olive has 144, Pearl has 72, Aries has 72, Orion has 48." (20 Dec)
- "Build a new module only and build it in red, so we will understand: okay, this is the place we need to work on." (18 Dec)
- "Right now we will build it for future or for public uses … you can just have the toggle option of switching on the Vina Vatika later on." (18 Dec)
- "The walkthrough link, which I will provide in the tower while creating the tower of a project." (18 Dec)
- "Use your brilliance and make presentation module aesthetic, easy to understand, easy to navigate and perfect." (20 Dec)

## Decisions (root, as CTO)
- Reuse the existing hierarchy (`sites` → `towers` → `floors` → `units`), so Present, Specific pictures, tours and families keep working. Veena Vatika is a normal `sites` record (kind development) with a `focus` flag. No parallel data model.
- Red accent only inside this module (header bar, active tab, primary buttons). The rest of VV's look is unchanged.
- Flats are entered by hand: "Add flat" (one code) and "Paste codes" (many, one per line or comma-separated). No automatic generation.
- Floor comes from the code: the digits before the last two (e.g. 1203 → floor 12, G01/001 → Ground). If a code can't be read, the flat is saved under "Floor not set" and can be edited. (interpreted)
- Codes are unique within a tower, compared case- and space-insensitively.
- Tower targets: Aqua 48 · Marine 144 · Olive 144 · Pearl 72 · Aries 72 · Orion 48. Adding beyond the target is allowed after a confirm ("Aqua already has 48 of 48 — add anyway?").
- Tower walkthrough link is stored with the existing tours/tour_links (kind tower) so Phase 6 can play it.
- Focus switch (Settings → Focus project, Owner only): ON = Studio home and Present project pickers open on Veena Vatika first; OFF = everything as today. Default ON. (interpreted)
- Pocket 1.1 first stabilises the paused BC2c room-board work (cancelled mid-step 20 Dec): commit or cleanly roll back its uncommitted changes, all AI switches OFF.
- Roles: Owner and Designer edit; Consultant and Front desk view; others no access. No prices in this module.

## Functional requirements
- REQ-1600 [always] Studio shall show a "Veena Vatika" module with a red accent, reachable from the Studio menu by Owner, Designer, Consultant and Front desk.
- REQ-1601 [event] When the Owner first opens the module and no Veena Vatika project exists, the system shall offer "Create Veena Vatika" which makes the project with towers Aqua, Marine, Olive, Pearl, Aries and Orion and their targets.
- REQ-1602 [always] The module home shall show the six towers as cards with name, flats added, target ("37 of 48") and walkthrough status.
- REQ-1603 [event] When the Owner renames the project or a tower, the system shall save the new name everywhere it is shown.
- REQ-1604 [event] When an Owner or Designer adds a flat code in a tower, the system shall create the flat with its floor read from the code.
- REQ-1605 [event] When an Owner or Designer pastes many codes, the system shall show a preview (new, duplicate, unreadable) and add only the new ones on confirm.
- REQ-1606 [unwanted] If a code already exists in that tower, then the system shall refuse it with "Already added".
- REQ-1607 [unwanted] If adding would pass the tower's target, then the system shall ask "<Tower> already has N of N — add anyway?" before adding.
- REQ-1608 [always] The tower page shall list its flats grouped by floor, with search by code.
- REQ-1609 [event] When an Owner or Designer edits a flat's code or floor, the system shall save it unless the new code is a duplicate.
- REQ-1610 [event] When an Owner or Designer removes a flat, the system shall remove it only if no family, meeting or selection uses it; otherwise it shall say "Used by <family> — can't remove".
- REQ-1611 [event] When an Owner or Designer sets a flat type (layout) for one or many selected flats, the system shall save it for those flats.
- REQ-1612 [event] When an Owner or Designer saves a walkthrough link on a tower or the project, the system shall store it and show "Auto walk" and "Gallery" preview buttons that open those modes.
- REQ-1613 [unwanted] If a walkthrough link doesn't open (not https, or not reachable), then the system shall still save it and show "Couldn't open this link — check it".
- REQ-1614 [always] Every add, paste, edit, remove and link change shall be logged with who and when, and bulk adds shall offer Undo for 30 days.
- REQ-1615 [event] When the Owner switches Focus project ON, Studio and Present project pickers shall open on Veena Vatika first; when OFF, they shall behave as before.
- REQ-1616 [state] While the user is Consultant or Front desk, the module shall be view-only.
- REQ-1617 [always] The system shall leave every other project, tower, flat, family, meeting, selection, board and PDF unchanged.

## Quality
```
Q-1600 Tag: Entry.Speed
       Scale: seconds to paste and add 144 flat codes and see them listed
       Meter: browser timing, 3 trials
       Must: 5
       Plan: 2 (estimate)
Q-1601 Tag: List.Speed
       Scale: seconds to open a 144-flat tower page
       Meter: browser timing, 3 trials
       Must: 1.5
       Plan: 0.6 (estimate)
Q-1602 Tag: Guard
       Scale: unintended changes to existing projects/flats/families/selections after the phase's tests
       Meter: guard diff before/after
       Must: 0
       Plan: 0
Q-1603 Tag: Look
       Scale: screens where red appears outside the Veena Vatika module
       Meter: browser screenshots of Studio home, Present, Families
       Must: 0
       Plan: 0
Q-1604 Tag: Ease
       Scale: minutes for the Owner to add one tower's 48 codes unaided
       Meter: human
       Must: 5
       Plan: 2 (estimate)
```

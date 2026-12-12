# Phase 4 — Flats, layouts, theme packages & default resolution

Version: phase-4
Overall product: `/app/memory/product/overview.md`. Builds on Phases 1–3 (library, design studio + approvals, calculator + rate book). All earlier journeys keep passing.

## Goal
A Designer can model real sites (developments → towers → floors → units, or standalone houses / offices), attach versioned floor-plan layouts with stable room instances, and build one theme package per layout × theme whose every room slot has an approved included default plus compatible alternatives. A Publisher releases an immutable package revision. Given any unit (fixture B-502), the system resolves "what is included in every room for this theme" with zero clicks, records replace / omit / retain overrides per project, and freezes an identical review digest.

## PDF pockets covered
P11.01–P11.25 · P12.01–P12.25 · P04.18, P04.20 · P19.01–P19.07, P19.10, P19.20–P19.25.
Deferred to Phase 5 (live meeting): P19.08, P19.09, P19.11–P19.19 (multi-room apply, revision groups, undo, conflicts).

## Seed fixtures (fictional, flagged test-only)
- Development "Aranya Heights" (aliases "Aranya", "AH"), towers A, B, C, floors include "G", "UG", "1"…"22", "Ref" (refuge); 528 units total, unit numbers stored as text (e.g. "0502" keeps its zero). 25 test layouts (L01–L25). Unit B-502 → layout L05 revision 2.
- L05 rev 2 rooms (stable instance IDs): BR01 Main bedroom, BR02 Bedroom 02, BR03 Parents, BR04 Children, BR05 Guest, LIV Living, DRW Drawing, DIN Dining, KIT Kitchen, BA01 Washroom 01, BA02 Washroom 02, PUJ Puja, UTL Utility, BAL Balcony, FOY Foyer.
- Packages: L05 × Minimal / Modern / Royal, built from catalogue designs approved per theme (approve the needed items as part of seeding; the tester must not need manual setup).
- One standalone house fixture "Sharma Residence" (no tower/flat number) and one office site "Northline Advisory" (no flat number).

## Functional requirements

### Sites & units (P11.01–P11.05, P11.21)
- REQ-192 [event] When a Designer creates a development with name and aliases, the system shall find it by any alias in search.
- REQ-193 [always] The system shall order floors by a defined sequence so labels like "G", "UG" and "Ref" sort correctly.
- REQ-194 [always] The system shall store unit numbers as text so leading zeroes survive import.
- REQ-195 [always] The system shall let a standalone house or office site exist without tower or flat number.
- REQ-196 [unwanted] If a unit search matches units in several towers, then the system shall ask staff to choose the tower before proceeding.
- REQ-197 [event] When the seed runs, the system shall create 528 fictional units whose mapped plus unmapped counts equal 528.

### Layouts & rooms (P11.06–P11.20, P11.22–P11.25)
- REQ-198 [always] The system shall let one BHK type hold several layout keys.
- REQ-199 [event] When a Designer uploads a plan revision, the system shall show its source and orientation.
- REQ-200 [state] While a plan is Provisional, the system shall show "Provisional plan — not measured" wherever it appears.
- REQ-201 [event] When units are assigned to a layout revision, the system shall update that revision's coverage count.
- REQ-202 [unwanted] If a unit is marked mirrored or altered, then the system shall require explicit verification before it can use the layout's packages.
- REQ-203 [event] When a Designer places a room pin or outline on the plan, the system shall keep its position at every zoom level.
- REQ-204 [always] The system shall give every room instance a stable ID, so five bedrooms stay independent.
- REQ-205 [event] When a room is renamed for a household, the system shall keep its original identity and ID.
- REQ-206 [event] When the tour order changes, the system shall keep drawing coordinates unchanged.
- REQ-207 [always] The system shall let two rooms reference one shared physical wall or floor.
- REQ-208 [event] When site differences are recorded, the system shall tie each variance to the affected wall.
- REQ-209 [always] The system shall store each measurement with its unit, author and status, and never turn an Estimated value into Measured without an explicit action.
- REQ-210 [event] When a project-specific layout variant is created, the system shall leave the parent layout unchanged.
- REQ-211 [event] When a unit's assignment changes, the system shall show a before/after comparison and require action for unmapped choices.
- REQ-212 [event] When the seed runs, the system shall create 25 layouts that produce 75 layout × theme cells.
- REQ-213 [always] The system shall show each cell's room coverage with a direct action for missing views.
- REQ-214 [always] The system shall pin the layout version used by a project and flag later mapping changes for review.

### Theme packages (P12, P04.18, P04.20)
- REQ-215 [always] The system shall give each theme a stable code with an editable label, so renaming Minimal leaves references intact.
- REQ-216 [always] The system shall let each theme carry a design-language note and an approved cover image.
- REQ-217 [unwanted] If a second active package is created for the same layout and theme, then the system shall refuse with "A package already exists for this layout and theme".
- REQ-218 [event] When a Designer copies room structure from one theme package to another, the system shall copy slots but not options unapproved for the target theme.
- REQ-219 [state] While a theme is a hidden draft, the system shall keep it out of every client menu.
- REQ-220 [event] When a Designer opens a room canvas, the system shall show plan, scene image and decision list together.
- REQ-221 [always] The system shall let a room have an approved hero and comparison angles, marking camera mismatches.
- REQ-222 [always] The system shall give every image hotspot a matching text control.
- REQ-223 [always] The system shall mark scene objects Supplied, Optional or Decorative, and keep Decorative props out of estimates.
- REQ-224 [always] The system shall let each room carry a short designer rationale.
- REQ-225 [event] When a category is added to a room slot, the system shall offer only designs eligible for that theme and room.
- REQ-226 [event] When an included variant is chosen, the system shall preview that exact finish.
- REQ-227 [always] The system shall store the included count and unit per slot (for example a Pair of side tables).
- REQ-228 [always] The system shall offer only compatible replacements in a slot, using width (one unit system), left/right hand and material compatibility.
- REQ-229 [always] The system shall let a slot be a deliberate empty extra with no automatic charge.
- REQ-230 [always] The system shall let a design name its integrated components so they get no second line.
- REQ-231 [event] When the Owner opens a package, the system shall show the eligible alternative count per slot.
- REQ-232 [unwanted] If a slot marked Required for a room has no default, then the system shall block release and list it. (P04.18)
- REQ-233 [unwanted] If a model revision is not applicable to a layout, then the system shall not give it new defaults. (P04.20)
- REQ-234 [event] When a Designer runs the readiness check, the system shall list missing work per room for all three themes.
- REQ-235 [event] When a Designer previews a package with an example flat, the system shall show every room's included default without any clicks.
- REQ-236 [event] When a Publisher activates a package revision, the system shall make it immutable and pin it for new projects.
- REQ-237 [unwanted] If anyone edits an active package revision, then the system shall require a new draft revision.
- REQ-238 [event] When staff compare two package revisions, the system shall highlight changed defaults and media.
- REQ-239 [event] When a project is upgraded to a later revision, the system shall list every conflict for consultant confirmation.

### Projects & default resolution (P19 subset)
- REQ-240 [event] When staff create a project for unit B-502 with theme Modern, the system shall pin L05 rev 2 and the active Modern package revision.
- REQ-241 [always] The system shall show each room's effective choice: Included default, Replaced, Omitted or Retained.
- REQ-242 [state] While a room is out of scope, the system shall show no supply for it.
- REQ-243 [event] When staff mark an object Retained (client already owns it), the system shall suppress supply for that slot only.
- REQ-244 [event] When staff omit a permitted slot, the system shall show it as "Omitted", distinct from untouched.
- REQ-245 [event] When staff replace a default with a compatible variant, the system shall show the override instead of the pinned default.
- REQ-246 [always] The system shall label untouched slots "Included · <theme>".
- REQ-247 [always] The system shall show which parent each included component belongs to and show count/pair/set unit conversions.
- REQ-248 [always] The system shall keep identical items on two walls separately editable.
- REQ-249 [event] When any override is confirmed, the system shall record before and after values with actor and time.
- REQ-250 [always] The system shall give every effective line a stable key used identically on screen and in print.
- REQ-251 [event] When staff open the retained list, the system shall list owned pieces with zero new supply.
- REQ-252 [event] When a five-bedroom project replaces one bed and retains another, the system shall count 3 included, 1 replaced, 1 retained and create estimator lines for 4 supplied beds.
- REQ-253 [event] When staff freeze a review digest, the system shall return identical content and hash on every later read.

## Quality requirements
```
Q-26 Tag: Resolve.ZeroClick
     Scale: rooms of B-502 Modern showing a correct included default with no manual action
     Meter: open project preview
     Must: 15 of 15 in-scope rooms (or a listed reason)
     Plan: 15
Q-27 Tag: Resolve.Speed
     Scale: ms to resolve all rooms of a project
     Meter: API, 10 runs
     Must: 1500
     Plan: 400
Q-28 Tag: Package.Immutability
     Scale: edits accepted on an active revision
     Meter: API attempts
     Must: 0
     Plan: 0
Q-29 Tag: Package.Compatibility
     Scale: incompatible alternatives offered (wrong width / hand / material) in 10 sampled slots
     Meter: API check
     Must: 0
     Plan: 0
Q-30 Tag: Digest.Determinism
     Scale: differing bytes across 5 reads of a frozen digest
     Meter: hash compare
     Must: 0
     Plan: 0
Q-31 Tag: Seed.Integrity
     Scale: units unaccounted (mapped + unmapped ≠ 528)
     Meter: API count
     Must: 0
     Plan: 0
```

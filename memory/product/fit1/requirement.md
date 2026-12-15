# FIT1 — "Fits my rooms": picture cards · fit engine for every flat type · 3 toggles in the meeting

Version: fit1 (Dec 15 2026). Overview: [../overview.md](../overview.md) · Proof: [../eng0/requirement.md](../eng0/requirement.md). Free phase — NO paid AI (ENG0 used its 100-image cap; ₹764 spent).

## What ENG0 proved (Dec 14 night)
- Fit engine on the Owner's 3BHK: 13 room × category groups × 10 options = 130 slots, 0 walkway / door-swing breaks after fixing the parallel-kitchen bug. Small bedroom 8′3″×8′11″ honestly steps down to a 4′ bed + loft storage.
- Database fill by local models: 29% claimed, ~20% truly right (bunk bed sold as storage bed, slat wall tagged coffered ceiling) → matching must get stricter.
- AI: best method = gpt-image-2 + labelled grey-box + wall-by-wall description from the doorway (38% judge pass, judge = Claude Opus 5.5; Fable 5.2 not on the Universal Key). 22 AI pictures passed. CTO reviewed the best-15 / worst-5 sheets: passes look like real compact Indian rooms; Flux depth failed (0%).
- Proof page `/studio/eng0` (Owner only); projected ₹1,700 per flat type to fill all empty slots with AI (paid — not in this phase).

## Goal
Every flat type gets fitted options and the meeting shows, by default, only what fits the family's rooms — using our database first, VV pictures second — at zero paid AI cost.

## Slices (one pocket each, in order)
### FIT1-A Picture cards + stricter matching
- REQ-798 [always] The system shall give every Approved / Pre-approved picture and every VV original (ENG0 / uploads) a card of about 20 tags (as ENG0 REQ-782) using local models and metadata only.
- REQ-799 [always] The system shall match a picture to a fitted option only when room, category, furniture type and level all agree with confidence above a calibrated threshold, and the size band is not larger than the room.
- REQ-800 [always] The system shall reach ≥90% correct database fills on a hand-checked sample of 50 (ENG0 was ~67%), preferring an empty slot over a wrong picture.
- REQ-801 [always] The system shall store every designed room with its exact size, and treat two rooms as "rooms like yours" when each side is within ±4 inches (length and width may swap).
### FIT1-B Fit engine for every flat type
- REQ-802 [always] The system shall run the ENG0 fit engine for every flat type with room sizes: 10 fitted options per applicable category per room (Bedrooms: Beds, Storage, False ceiling; Living: Sofa, Storage, False ceiling; Kitchen: Kitchen; Dining: Storage, False ceiling).
- REQ-803 [event] When a flat type is created or its rooms change, the system shall (re)build its fitted options in the background, free, without touching looks or chosen designs.
- REQ-804 [always] The system shall rank the 72 designs for each flat type by how well their furniture fits its rooms and mark the top 3 per level (Minimal, Modern, Luxe) as "Made for your flat".
- REQ-805 [always] The system shall reuse options and pictures across every room within ±4 inches, in any flat type or project.
- REQ-806 [always] The system shall give a Designer / Owner page per flat type: rooms → categories → 10 options with sketch, fit spec, picture source, and the render kit (Copy prompt + Drop picture) for empty slots; plus "Rebuild options".
- REQ-807 [unwanted] If a room has no door / window positions, then the system shall assume standard positions and say so on its sketches.
### FIT1-C Meeting: 3 toggles
- REQ-808 [always] The system shall show a 3-way toggle in the meeting's InDesign: "Fits my rooms" (default), "World of Aesthetics", "Show all".
- REQ-809 [state] While "Fits my rooms" is on, the system shall show the flat's "Made for your flat" designs first, then per room the fitted options per category with their pictures, each captioned with its fit ("Fits your 10′4″ × 11′0″ bedroom · queen bed · 2′ walkway").
- REQ-810 [state] While "World of Aesthetics" is on, the system shall show inspiration from Poster Studio boards, Interior Library, free starter library and all approved pictures, labelled "Inspiration — sized for your rooms by our designer". (interpreted)
- REQ-811 [state] While "Show all" is on, the system shall show today's full InDesign collection.
- REQ-812 [unwanted] If an option has no passing picture, then the system shall show its to-scale sketch styled as a clean card, never an empty box.
- REQ-813 [unwanted] If a flat or guest meeting has no room sizes, then the system shall open on "Show all" and show staff only "Add room sizes to see what fits".
- REQ-814 [always] The system shall show ENG0 / VV original pictures only if they passed the judge, labelled "VV visualisation". (interpreted)
- REQ-815 [always] The system shall mirror the toggle and the shown option on the paired TV (no fit specs with prices, no staff notes).
- REQ-816 [always] The system shall keep today's InDesign choose / Customise / Review / PDF flow working unchanged after a design is chosen in any toggle.
### All slices
- REQ-817 [always] The system shall make no paid AI call in FIT1, build in the LG kit (light, no green), and change no frozen PDF, chosen design or active look.

## Quality
```
Q-750  Tag: Match.Correct   Scale: % correct database fills, hand-checked sample of 50   Meter: CTO/builder review sheet   Must: ≥90   Plan: ≥95
Q-751  Tag: Fit.Correct     Scale: options breaking a walkway / door-swing rule across 5 flat types (incl. OWNER-3BHK)   Meter: geometry check + 30 hand-checked sketches   Must: 0   Plan: 0
Q-752  Tag: Fit.Coverage    Scale: flat types with room sizes that have fitted options   Meter: script   Must: 100%   Plan: 100%
Q-753  Tag: Like.Rooms      Scale: rooms within ±4″ sharing options (and none outside ±4″)   Meter: script over all rooms   Must: 0 errors   Plan: 0
Q-754  Tag: Speed.Toggle    Scale: s from toggle tap to first 12 cards   Meter: 5 runs   Must: ≤1.5   Plan: ≤0.8
Q-755  Tag: Speed.Build     Scale: s to build options for one 3BHK flat type   Meter: 3 runs   Must: ≤60   Plan: ≤20
Q-756  Tag: Safety          Scale: changed frozen PDFs / chosen designs / active looks / paid AI calls   Meter: before/after diff + AI log   Must: 0   Plan: 0
```

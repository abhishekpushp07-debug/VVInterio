# ENG0 — Fit & Render engine proof (one real 3BHK)

Version: eng0 (Dec 14 2026). Overview: [../overview.md](../overview.md) · Background: [../owner_feedback_meeting.md](../owner_feedback_meeting.md). Phase 0 proof: prove the engine on ONE flat type before building the whole "Fits my rooms" feature. Isolated pocket — nothing in the meeting, designs, PDFs or public site changes.

## Owner decisions (Dec 14 2026)
- Show only designs that really fit the family's rooms; "rooms like yours" = within ±4 inches on each side (length/width may swap). Default meeting toggle later: "Fits my rooms".
- Per flat type later: 3 full designs per level (Minimal, Modern, Luxe = 9). Per room: 10 options in each of up to 5 categories, only where applicable — Beds, Storage, Sofa, Kitchen, False ceiling.
- Use the existing database first; every picture gets a card with ~20 tags so sorting is instant.
- New pictures: Way 1 = Owner makes them in his ChatGPT (Images 2.6) from our render kit (free); Way 2 = automatic via Universal Key later. Fable 5.2 (text model) writes prompts and judges pictures; Opus 5.5 if Fable 5.2 is not available.
- Paid AI budget for this proof: hard stop ₹1,500 of Universal Key balance AND max 100 generated images (Owner, Dec 14 night: "render a maximum of 100 images"), whichever first. Owner asleep ~12 h — CTO continues autonomously into the next phases after ENG0.
- Focus of the proof: 10 options per category + the render kit. Prove quality first; build the whole feature only after.

## Goal
For one real 3BHK flat type that has a small bedroom (about 10×12 ft), produce 10 fitted options per applicable category per room, fill them from our database where a truly matching picture exists, make a render kit for every empty slot, generate sample pictures automatically with 2–3 image models, judge every picture, and show it all on one Owner-only proof sheet with numbers and cost.

## Proof flat = the Owner's own plan (Dec 14 2026, "Iska banao")
Source image: [owner_plan_3bhk.jpg](owner_plan_3bhk.jpg) (1176×887 brochure-style plan with doors, windows, sizes). CTO transcription below — builder must verify every value against the image and correct it.
| Room | Size (W × D) | Area | Doors / openings | Windows / notes |
|---|---|---|---|---|
| Living and Dining | 17′8″ × 12′6″ (left wall 9′10″) | 205.30 ft² | Main entrance on the left wall (top-left swing); open 4′1″ to kitchen bottom-left; passage 2′4″ to bedrooms on the right | Window on top wall (between Bedroom and Bedroom1); small window bottom wall near kitchen |
| Kitchen | 8′3″ × 5′11″ | 49.13 ft² | Opens to living on its right side | Window on bottom/right wall |
| Bedroom (small) | 8′3″ × 8′11″ (top 6′5″ + shaft) | 72.49 ft² | Door bottom-right to living | Window on right wall; dark shaft / column top-left |
| Bedroom1 | 10′4″ × 11′0″ (left wall 13′4″, notch 7′0″) | 121.04 ft² | Door bottom-left from passage (3′3″); door to Balcony 1 top-right | Window on left wall |
| Balcony 1 | 3′11″ × 11′0″ | 43.08 ft² | From Bedroom1 (top) and Master (bottom) | Open side |
| Master Bedroom | 14′9″ × 11′0″ (left part 8′8″) | 153.40 ft² | Door top-left from passage (3′8″); door top-right to balcony; door bottom-right to Toilet | Window on right wall |
| Com Toilet | 9′3″ × 4′0″ | 37.23 ft² | From living / passage | — |
| Toilet (attached) | 8′7″ × 4′0″ | 34.45 ft² | From Master | Window right |
Proof focus: the small Bedroom (8′3″ × 8′11″) and Bedroom1 (10′4″ × 11′0″) are the hard cases — e.g. no king bed in either; check whether even a queen bed + wardrobe fits the small bedroom with walkways, and step down (single / 4′ bed, sliding wardrobe, loft storage) honestly. Toilets are out of the 5 categories (skip).


## Functional requirements
### Fit engine (free, no AI)
- REQ-776 [always] The system shall compute, for each room of the proof flat type, 10 fitted options per applicable category: Bedrooms → Beds, Storage, False ceiling; Living → Sofa, Storage, False ceiling; Kitchen → Kitchen; Dining → Storage, False ceiling. (interpreted)
- REQ-777 [always] The system shall pass an option only if its furniture, at real sizes (Interior Library dimensions, else standard Indian sizes), fits the room with walkways of at least 2 ft beside a bed, 2 ft 6 in at its foot and 2 ft 6 in in front of wardrobes and kitchen counters. (interpreted)
- REQ-778 [unwanted] If a larger option does not fit, then the system shall step it down (king → queen, 3-door → 2-door sliding, 3-seater → 2-seater, drop extra seating) instead of showing it.
- REQ-779 [always] The system shall give each option a fit spec in words ("Queen bed 5′×6′6″ on the wall opposite the door · 6′ 2-door sliding wardrobe · 2′3″ walkway") and a top-view sketch of the room drawn to scale.
- REQ-780 [unwanted] If the room has no door or window positions, then the system shall assume standard positions and print the assumption on the sketch.
- REQ-781 [always] The system shall spread the 10 options across Minimal, Modern and Luxe and across visibly different types (e.g. upholstered, panelled, platform, storage bed).
### Picture cards (free, local models)
- REQ-782 [always] The system shall give every Approved / Pre-approved picture a card of about 20 tags: room, size band in feet, shape, level, style, top colours, materials, lighting, bed type, storage type, sofa type, kitchen shape, ceiling type, camera angle, window position, quality score, dated score, India fit, source + licence, public allowed.
- REQ-783 [always] The system shall fill picture cards with the local picture models and existing metadata only, never paid AI.
### Database fill
- REQ-784 [always] The system shall fill an option slot from the database only when a picture's card matches its room, category, type and level, and the picture's size band is not larger than the room's.
- REQ-785 [always] The system shall show the match reason for each filled slot.
### Render kit (Way 1, free)
- REQ-786 [always] The system shall give every empty slot a ready prompt (room size, furniture, placement, level, light, camera), a reference sketch, a "Copy prompt" button and a "Drop picture here" box.
- REQ-787 [event] When the Owner drops a picture (PNG, JPG, WebP, a ZIP of them, or a PDF of them) into a slot, the system shall store it in Object Storage as a VV original, create its picture card and run the judge on it.
- REQ-788 [always] The system shall offer 10 of the kit prompts as a short "Try in ChatGPT" list for the Owner.
### Automatic pictures (Way 2 sample, paid, capped)
- REQ-789 [always] The system shall generate about 30–60 sample pictures for empty slots with 2–3 Universal Key image models, using two reference methods: (a) prompt + top-view sketch, (b) a grey-box perspective render of the room with furniture boxes at true scale. (interpreted)
- REQ-790 [always] The system shall run every paid call behind its own Owner switch "ENG0 proof", ON only for this proof and OFF when the proof ends.
- REQ-791 [unwanted] If the running cost estimate reaches ₹1,500, then the system shall stop all paid calls and report.
### Judge
- REQ-792 [always] The system shall score every picture with Claude Fable 5.2 on the Universal Key, or Claude Opus 5.5 if Fable 5.2 is not available: right room, furniture matches the fit spec, room looks the right size, level matches, India fit, AI flaws; 0–10 each with a pass mark.
- REQ-793 [always] The system shall keep only pictures that pass the judge; rejected ones stay visible on the proof sheet with reasons.
### Proof sheet
- REQ-794 [always] The system shall show an Owner-only proof sheet: per room, per category, 10 slots with source (database / model + method / Owner ChatGPT), picture, fit spec, sketch and judge score.
- REQ-795 [always] The system shall show totals: slots filled by database, AI pictures made / passed per model and method, cost spent, cost per flat type estimate, time taken.
### Safety
- REQ-796 [always] The system shall not change the meeting, designs, looks, frozen PDFs, public pages or any existing picture's status.
- REQ-797 [always] The system shall keep generated and uploaded pictures out of the meeting, the TV and public pages until a later phase approves them.

## Quality
```
Q-742  Tag: Fit.Correct     Scale: options whose furniture breaks a walkway rule on the scale sketch   Meter: geometry check + manual review of 20 random options   Must: 0   Plan: 0
Q-743  Tag: Fit.Complete    Scale: applicable room × category cells with 10 options   Meter: proof sheet count   Must: 100%   Plan: 100%
Q-744  Tag: DB.Fill         Scale: % of slots filled from the database with a correct picture   Meter: proof sheet + CTO review   Must: measured and reported   Plan: ≥30%
Q-745  Tag: AI.Pass         Scale: % of AI pictures passing the judge, per model + method   Meter: judge scores + CTO spot-check of 15   Must: measured   Plan: best method ≥60%
Q-746  Tag: Judge.Honest    Scale: judge passes that the CTO rejects on spot-check of 15   Meter: manual review   Must: ≤2   Plan: 0
Q-747  Tag: Cost.Cap        Scale: ₹ spent of Universal Key balance   Meter: usage log   Must: ≤1,500   Plan: ≤800
Q-748  Tag: Cost.PerFlat    Scale: projected ₹ to fill every empty slot of one 3BHK flat type with the best method   Meter: proof math   Must: reported   Plan: ≤₹1,000
Q-749  Tag: Safety          Scale: changes to meeting / designs / looks / frozen PDFs / public / existing pictures   Meter: before/after diff   Must: 0   Plan: 0
```

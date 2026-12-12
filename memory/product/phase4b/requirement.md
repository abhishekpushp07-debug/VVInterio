# Phase 4B — Masters (Project · Tower · Flat), flat types & 5 InDesign styles per category

Version: phase-4b rev 2 (owner corrections, Dec 2026)
Overall product: `/app/memory/product/overview.md`. Extends Phase 4 without breaking it — Phase 1–4 journeys keep passing; existing L05 packages, project B-502 and every existing ID stay intact (additive migration only).

## Owner feedback this phase answers
1. "A society will have many blocks and many types of flats, and each flat needs Minimal, Modern and Luxe for each type of area."
2. "Where is InDesign — 5 ready-made, fully designed flat styles for each flat in each category: Minimal, Modern, Luxe."
3. "We need a master to add project, tower, flat — apply deeper logic."
4. "Don't use green. Use sky blue, lightest teal and a baby-pink hint for selection tabs as the three primary colours."
5. "Don't only follow the guide — make it better."

## Global look change (applies to every screen, all phases)
- Remove forest green (#163C33) and brass as brand colours. New tokens: Sky blue (primary actions, links, focus) ≈ #5AB4E5 with light tint #CFEAF8; Lightest teal (surfaces, cards, panels) ≈ #E6F6F5; Baby-pink hint (selected tabs, selected segmented options, selected cards) ≈ #FBE6EC with a deeper rose edge #E8A9BC; text Deep ink navy ≈ #1F2A37; background warm white ≈ #FCFBF8. Keep the serif + sans pairing and Liquid-Glass controls; keep WCAG AA contrast (white text never on light tints).
- No green UI colour anywhere (buttons, badges, success states use sky blue / ink; error stays a soft red). Client-content colours (mood boards, product photos) are not UI and stay as they are.

## Names (owner's words)
- Categories: Minimal, Modern, Luxe (theme codes stay minimal / modern / royal; Royal's label becomes "Luxe"). Calculator level words stay Essentials / Premium / Luxury.
- InDesign = a ready-made, fully designed flat. Every flat type gets 5 InDesign styles in each category = 15 per flat type.

## Masters (Project → Tower → Flat)
- Project master (= society / development): name, developer, address, city, PIN, aliases, possession status/date, cover image, brochure file (object storage), status Active / Archived.
- Tower master: code + display name, floor range (lowest label, e.g. G or 1, to top floor), skipped / special floors (e.g. no 13, refuge floor "Ref", podium), flats per floor, flat-number pattern (e.g. `{floor}{flat:02}` → 1102; ground → G01), and a stack map: stack 01…N → flat type (vertical stacks share a type), plus top-floor rule (e.g. top floor of A and B → Penthouse).
- Generate preview → "Tower C: 18 floors × 4 flats = 72 flats — 36 × 2A, 18 × 3C, 18 × 3D" → confirm.
- Flat master: generated list per tower; filters; smart search ("C-1102", "1102 C", "Green Meadows 1102"); status Available / Sold / Our client / In progress / Handed over; per-flat exceptions (flat-type override, mirrored, altered, merged duplex); CSV import/export with preview and error rows.
- Safety: regenerating a tower shows a diff and never deletes or retypes a flat that has a project; those appear as conflicts.

## Flat types & area types
- Flat type: belongs to one project; code (e.g. "3C"), name ("3 BHK Type C"), BHK, carpet + super built-up area, plan revision, room instances each with an area type and size L × W ft. Code unique within a project.
- Area types (canonical, Owner-editable, 20): Foyer, Living, Drawing, Dining, Kitchen, Utility, Master bedroom, Bedroom, Kids bedroom, Parents bedroom, Guest bedroom, Study / home office, Puja, Master washroom, Common washroom, Powder room, Balcony, Terrace, Walk-in wardrobe, Servant room.

## InDesign styles & room recipes
- 15 InDesign styles (5 per category), each anchored on one of the 60 mood boards (never a "Garden greens" board as an anchor), with a name, a 2-line design story, and room recipes per area type. Seed anchors: Minimal — M01 Rice Paper, M03 Pale Travertine, M07 Limestone Air, M31 Cloud Blue, M54 Concrete Calm · Modern — M51 Graphite Line, M16 Cinnamon Oak, M35 Blue Pottery, M60 Smoked Walnut, M39 Ink and Ivory · Luxe — M09 Champagne Mist, M48 Sapphire Hall, M45 Ruby Court, M57 Bronze Studio, M44 Plum Library. Names and anchors are owner-editable.
- Room recipe = style × area type (15 × 20 = 300): slots (category, included default from designs approved for that category and suited to the area, count + unit, alternatives, size rule: fixed / per room area / per wall length). The 5 styles in a category must differ: no two styles in the same category share the same hero product for Living, Master bedroom or Kitchen when the catalogue has enough approved designs (otherwise flagged).
- Look = one InDesign style applied to one flat type (reuses the Phase 4 package + revision model; uniqueness = flat type × category × style). Existing L05 Minimal / Modern / Royal packages become style 1 of each category (M01, M51, M09) — nothing lost.
- Room cover image for a style: owner-uploaded render or photo if present; otherwise a composed board of the actual included products + palette, plus a matching free CC0 room reference labelled "Illustrative reference". Never imply a product is inside a photo it is not in.

## Seed fixtures (test-only, idempotent)
- Aranya Heights → Project master record; its 3 towers become Tower master records (with stack maps inferred from existing mappings); 25 layouts → its flat types with area types + sizes.
- New project "Green Meadows" (Pune): 8 towers A–H via Tower master generation (14–18 floors, 4 flats/floor; stacks A–D: 01 → 2A, 02 → 3C, 03 → 3D, 04 → 2A; E–H: 01 → 2B, 02 → 3C, 03 → 4E, 04 → 2B; top floor of A and B → PH), 6 flat types 2A 1,050 · 2B 1,120 · 3C 1,450 · 3D (3 BHK + Study) 1,650 · 4E 2,100 · PH 3,200 sq ft.
- 15 styles, 300 room recipes, looks generated + activated for every flat type × 15 styles (Aranya 375, Green Meadows 90), except Green Meadows PH · Luxe · Champagne Mist left Draft (Terrace has no included default).

## Functional requirements
(This revision replaces rev 1 entirely; REQ-254…285 are retired. "Category" = theme; "look" = one InDesign style applied to one flat type.)

### Look change
- REQ-286 [always] The system shall use sky blue, lightest teal and baby-pink-hint tokens on every screen and no green UI colour.
- REQ-287 [always] The system shall show the selected tab, segmented option or selected card with the baby-pink hint.
- REQ-288 [always] The system shall show the Royal category to users with the label "Luxe".

### Masters
- REQ-289 [event] When the Owner or a Designer saves a Project master with name and city, the system shall list it with its aliases searchable.
- REQ-290 [event] When a Designer enters a tower's floor range, skipped floors, flats per floor, number pattern and stack map, the system shall preview the flats to be created with counts per flat type.
- REQ-291 [event] When the preview is confirmed, the system shall create exactly the previewed flats.
- REQ-292 [always] The system shall leave skipped floors (e.g. 13) without flats and label special floors (e.g. "Ref").
- REQ-293 [event] When a tower is regenerated, the system shall show a diff and keep every flat that has a project unchanged, listing it as a conflict.
- REQ-294 [event] When staff search "C-1102", "1102 C" or "Green Meadows 1102", the system shall return the same flat.
- REQ-295 [event] When a Designer imports a flat CSV, the system shall preview valid rows and list error rows with reasons before importing.
- REQ-296 [always] The system shall let each flat carry a status (Available, Sold, Our client, In progress, Handed over) and per-flat exceptions.
- REQ-297 [unwanted] If a flat-type code is reused within the same project, then the system shall show "This flat type code is already used in this project".

### InDesign styles
- REQ-298 [always] The system shall offer 5 InDesign styles in each of Minimal, Modern and Luxe, each with a name, story and anchor mood board.
- REQ-299 [event] When a Designer taps "Create all 15 InDesign looks" on a flat type, the system shall generate one draft look per style with every in-scope room filled from its room recipe and sized from room dimensions.
- REQ-300 [event] When a Designer taps "Create InDesign looks for every flat type" on a project, the system shall generate the missing looks and report created, skipped and incomplete counts.
- REQ-301 [unwanted] If a look already exists for a flat type × style, then the system shall skip it or create a new draft revision, never a duplicate.
- REQ-302 [unwanted] If two styles in one category share the same Living, Master bedroom or Kitchen hero product while other approved designs exist, then the system shall flag the duplicate in readiness.
- REQ-303 [event] When a room recipe changes, the system shall mark every look using it "Update available" and apply updates only to looks the Designer selects, as new draft revisions.
- REQ-304 [always] The system shall keep per-flat-type slot overrides when recipes change and never auto-change an active revision.
- REQ-305 [event] When a Publisher bulk-activates, the system shall activate only looks passing readiness and list the rest with reasons.

### Project looks matrix & flat view
- REQ-306 [event] When staff open a project's InDesign matrix, the system shall show one row per flat type and, per category, its 5 styles with readiness, rooms filled, cover image and indicative price range (GST extra).
- REQ-307 [event] When staff open a flat, the system shall show category tabs (Minimal, Modern, Luxe) and the 5 styles of the selected category side by side, with room-by-room images and price ranges.
- REQ-308 [unwanted] If a style's look is not active for that flat type, then the system shall show "This look is being prepared".
- REQ-309 [always] The system shall compute every indicative price with the published rate book through the calculator engine and label it "Indicative — GST extra — before site measurement".

### Flat profile & quick flat entry (owner: "flat number is typed directly after selecting the tower; everything else is already in the flat's profile, including all areas")
- REQ-310 [always] The system shall keep a Flat profile for every flat with project, tower, floor, flat number, flat type, BHK, carpet and super built-up area, facing, ceiling height and every area with its area type, size L × W ft and sq ft.
- REQ-311 [event] When a flat is created, the system shall fill its profile areas from its flat type.
- REQ-312 [event] When a Designer edits an area of one flat, the system shall save a flat-level override marked "Differs from type" and keep the flat type and other flats unchanged.
- REQ-313 [event] When staff select a project, select a tower and type a flat number, the system shall open that flat's profile.
- REQ-314 [unwanted] If the typed flat number is not in that tower, then the system shall show "Flat <number> is not in Tower <code>" with the nearest matching numbers.
- REQ-315 [always] The system shall show the sum of area sizes against the flat's carpet area and flag a difference above 10 %.
- REQ-316 [state] While a flat has area overrides, the system shall size that flat's InDesign quantities and prices from its own areas.

## Quality requirements
```
Q-32 Tag: InDesign.Coverage
     Scale: active looks per project (flat types × 15)
     Meter: matrix API
     Must: Aranya 375/375, Green Meadows 89/90 (PH · Luxe · Champagne Mist deliberately draft)
     Plan: same
Q-33 Tag: InDesign.RoomFill
     Scale: in-scope rooms without an included default in active looks
     Meter: API sweep
     Must: 0
     Plan: 0
Q-34 Tag: InDesign.BuildSpeed
     Scale: seconds to generate all 15 looks for one flat type
     Meter: API, 3 runs
     Must: 30
     Plan: 8
Q-35 Tag: InDesign.Distinctness
     Scale: same-category style pairs sharing a Living / Master bedroom / Kitchen hero product where alternatives exist
     Meter: readiness API
     Must: 0
     Plan: 0
Q-36 Tag: Masters.Accuracy
     Scale: flats created ≠ previewed flats, per tower generation
     Meter: generate Green Meadows towers, compare
     Must: 0
     Plan: 0
Q-37 Tag: Look.NoGreen
     Scale: UI elements rendered in a green hue (hue 80°–160°, saturation > 20 %)
     Meter: tester samples computed styles on 10 screens
     Must: 0
     Plan: 0
Q-38 Tag: Matrix.Speed
     Scale: seconds to render the Aranya InDesign matrix (25 × 15 cells with prices)
     Meter: browser, 3 runs
     Must: 5
     Plan: 2.5
```

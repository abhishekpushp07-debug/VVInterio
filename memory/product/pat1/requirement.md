# PAT1 — Patterns per space

Version: pat1 (20 Dec 2026). Phase 3 of [../plan_present2.md](../plan_present2.md). Builds on MOD1 (models, spaces, pack resolver `GET /api/vv/flats/{id}/pack`; iteration_94 passed 14/14). Context: [../overview.md](../overview.md).

## Goal
For every space of a model flat, the Owner uploads 3 to 10 overview looks ("patterns") with short details and marks the one seen in the walkthrough as the default, so the presentation can later let the family pick the look of each space.

## Owner's words
- "In all added spaces add up to 10, minimum 3 pattern." (20 Dec)
- "A living room means one overview look, which shows the whole living room, including the TV cabinet, sofa sitting, and everything. Maybe a temple, or maybe a wardrobe, or maybe a trophy cabinet. Everything. That is a space, an overview." (20 Dec)
- "If I don't select, there will always be one default selection, and that default selection will be the products from our walkthrough." (18 Dec)
- "Each and every card will only be an image card with two buttons: View details … Heart it." (20 Dec)

## Decisions (root, as CTO)
- Patterns are stored in the VV module's own collection (`vv_items`, kind `pattern`), Neon-ready, with an adapter for later pool/where-used use. Existing Specific items (`spec_items`) are not changed.
- Patterns belong to a model's space. A tower or the project may also hold "shared patterns" for a space name (e.g. "Living room"); models show shared patterns for matching space names, labelled "From tower" / "From project". (interpreted)
- Per space: up to 10 patterns (own + shared). An 11th upload is refused with "Living room already has 10 patterns". Fewer than 3 shows in the checklist as "Living room: 2 of min 3 patterns".
- Confirm rule (extends MOD1's checklist): a model can be confirmed only when every space has at least 3 patterns. A model already confirmed that later drops below stays confirmed and shows "Needs attention" in the checklist; it is never un-confirmed silently.
- Default: exactly one pattern per space can be "In walkthrough". If none is marked, the first in order is the default, labelled "First pattern" until the Owner marks one. (interpreted)
- Details per pattern: title (optional, e.g. "L-shaped sofa, TV in front, trophy wall"), notes, and the space size shown from the model. Cards are image-only in the grid; details open in a sheet.
- Hide a pattern from chosen flats of the model (flat-level hide, restorable), like SPEC1.
- Upload: many images at once, JPG/PNG/WebP; HEIC refused with "Save it as JPG"; Object Storage + thumbnails; order by drag or up/down.
- Archive/restore for 30 days; replace image keeps details and default mark.
- PDF adds come in Phase 5. Present use comes in Phases 7–8.
- Same red module look, minimal text, toggles. Owner/Designer edit; Consultant/Front desk view. No prices.

## Functional requirements
- REQ-1660 [always] Each space on a model page shall show a Patterns row with its count ("2 / 10") and an "Add patterns" button.
- REQ-1661 [event] When an Owner or Designer uploads images to a space's patterns, the system shall add each as a pattern card with a thumbnail.
- REQ-1662 [unwanted] If an upload would take a space past 10 patterns, then the system shall add up to 10 and say "<Space> already has 10 patterns" for the rest.
- REQ-1663 [unwanted] If a file is HEIC or not an image, then the system shall refuse it with "Save it as JPG" or "Not a picture".
- REQ-1664 [event] When a pattern card's ⓘ is tapped, the system shall open its details sheet: picture, title, notes, space and size, source.
- REQ-1665 [event] When an Owner or Designer edits a pattern's title or notes, the system shall save them.
- REQ-1666 [event] When an Owner or Designer marks a pattern "In walkthrough", the system shall make it that space's only default.
- REQ-1667 [state] While no pattern of a space is marked, the system shall treat the first pattern in order as the default and label it "First pattern".
- REQ-1668 [event] When an Owner or Designer reorders, replaces, archives or restores a pattern, the system shall save it; replace keeps details and default mark.
- REQ-1669 [always] The model checklist shall show each space below 3 patterns as "<Space>: N of min 3 patterns".
- REQ-1670 [unwanted] If Confirm is tapped while any space has fewer than 3 patterns, then the system shall refuse with the checklist's first missing item.
- REQ-1671 [state] While a confirmed model has a space below 3 patterns, the system shall show "Needs attention" without un-confirming it.
- REQ-1672 [event] When an Owner or Designer adds shared patterns on a tower or project for a space name, models of that tower/project shall show them on matching spaces with a "From tower"/"From project" label.
- REQ-1673 [event] When an Owner or Designer hides a pattern from chosen flats, those flats' packs shall exclude it until restored.
- REQ-1674 [always] A flat's pack (`/api/vv/flats/{id}/pack`) shall include each space's patterns in order with the default marked and their source.
- REQ-1675 [always] Every pattern change shall be logged in Recent changes; bulk uploads and archives shall have Undo for 30 days.
- REQ-1676 [state] While the user is Consultant or Front desk, patterns shall be view-only.
- REQ-1677 [always] The system shall leave existing Specific items, boards, families, selections and PDFs unchanged.

## Quality
```
Q-1660 Tag: Upload.Speed
       Scale: seconds to upload 10 phone-size JPGs (3–5 MB) into a space and see all thumbnails
       Meter: browser timing, 3 trials
       Must: 20
       Plan: 8 (estimate)
Q-1661 Tag: Pack.Speed
       Scale: ms for a flat's pack with 8 spaces × 10 patterns
       Meter: API timing, 20 calls
       Must: 300
       Plan: 100 (estimate)
Q-1662 Tag: Grid.Speed
       Scale: seconds to show a model page with 80 pattern thumbnails
       Meter: browser timing
       Must: 2
       Plan: 0.8 (estimate)
Q-1663 Tag: Guard
       Scale: unintended changes to existing data after tests
       Meter: guard diff
       Must: 0
       Plan: 0
```

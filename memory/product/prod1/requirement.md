# PROD1 — Product categories + products per space

Version: prod1 (20 Dec 2026). Phase 4 of [../plan_present2.md](../plan_present2.md). Builds on PAT1 (`vv_items` kind pattern, checklist + pack hook lists, shared items by space name, hides, Undo; iteration_95/96 passed). Context: [../overview.md](../overview.md).

## Goal
For every space of a model flat, the Owner adds product categories (Sofa, TV cabinet, Wardrobe…) and loads 10–100 products into each with measurements, marking the walkthrough's product as the default — the catalogue the family will later choose from.

## Owner's words
- "Once pattern selected specifics should open again as spaces … but this time product category not pattern. So as spaces were added similarly product category will be added. Up to 100 product per product category for a particular flat, minimum 10." (20 Dec)
- "Product category will mean the category of products which are placed in a living room, like sofa … we will have a catalogue of sofa inside that product category." (20 Dec)
- "View details, which will show their measurements and all." (20 Dec)
- "Modular kitchen is a product … temple is a product … TV cabinet … wardrobe is a product for the bedrooms." (18 Dec)
- "If I don't select, there will always be one default selection … the products from our walkthrough." (18 Dec)

## Decisions (root, as CTO)
- Products are `vv_items` kind `product`; categories are per space on the model (`space.categories[{id,name,order,allow_several}]`), added like spaces: toggle chips with suggestions for the space plus "Add another".
  - Suggestions: Living room → Sofa, TV cabinet, Centre table, False ceiling, Trophy cabinet, Temple · Dining → Dining table, Crockery unit · Kitchen → Modular kitchen, Tall unit · Bedrooms → Bed, Wardrobe, Side table, Dresser, Study table · Study → Study table, Bookshelf · Balconies → Seating, Planter, Swing.
- Per category: min 10, max 100 (own + shared). Past 100 refused "Sofa already has 100 products". Below 10 shows in the checklist "Living room · Sofa: 7 of min 10". Confirm needs every category ≥ 10 (plus PAT1's ≥ 3 patterns); a confirmed model dropping below shows "Needs attention" (never un-confirmed). A space may have zero categories (e.g. Balconies) without blocking Confirm. (interpreted)
- Product details: name, width × depth × height (cm, shown also in ft-in), material, finish, notes, brand/source (optional). Bulk edit: set material/finish/notes or size for selected products. Grid cards are image-only + ⓘ.
- Default: one "In walkthrough" product per category, else the first in order labelled "First product".
- "Allow several" toggle per category (e.g. Wardrobe ×2) is stored now and used by Phase 7's heart rules.
- Shared products and categories on tower/project by space name + category name, labelled "From tower"/"From project"; hide per flat; reorder/replace/archive/restore; Recent changes + Undo 30 days.
- Duplicate check: an upload identical to an existing product in the same category (same image hash) is skipped with "Already in Sofa".
- Pack resolver adds `categories[].products` per space with default + source.
- Grids lazy-load thumbnails (100 cards per category must stay fast).
- Roles as before; red module look; no prices.

## Functional requirements
- REQ-1720 [event] When an Owner or Designer adds product categories to a space, the system shall offer that space's suggestions as toggles plus a free-name "Add another".
- REQ-1721 [event] When categories are renamed, reordered or removed, the system shall save it; removing a category with products asks "Remove Sofa and its 23 products?" and archives them.
- REQ-1722 [event] When images are uploaded into a category, the system shall add each as a product card with a thumbnail.
- REQ-1723 [unwanted] If an upload would pass 100 products, then the system shall add up to 100 and say "<Category> already has 100 products".
- REQ-1724 [unwanted] If an uploaded image matches an existing product in that category, then the system shall skip it with "Already in <Category>".
- REQ-1725 [event] When ⓘ is tapped, the system shall open the details sheet: picture, name, W × D × H (cm and ft-in), material, finish, notes, source.
- REQ-1726 [event] When several products are selected and bulk edit is used, the system shall apply the given fields to all of them.
- REQ-1727 [event] When a product is marked "In walkthrough", it shall become that category's only default; with none marked, the first is "First product".
- REQ-1728 [event] When the "Allow several" toggle changes on a category, the system shall save it.
- REQ-1729 [always] The model checklist shall show each category below 10 as "<Space> · <Category>: N of min 10"; Confirm shall be refused while any exists.
- REQ-1730 [state] While a confirmed model has a category below 10, the system shall show "Needs attention" without un-confirming.
- REQ-1731 [event] When shared products are added on a tower or project for a space + category name, matching model categories shall show them labelled by source, within the 100 limit.
- REQ-1732 [event] When a product is hidden from chosen flats, those flats' packs shall exclude it until restored.
- REQ-1733 [always] The pack shall list each space's categories with products in order, default marked, allow-several flag and source.
- REQ-1734 [always] Every change shall be in Recent changes; bulk uploads, bulk edits and archives shall have Undo for 30 days.
- REQ-1735 [state] While the user is Consultant or Front desk, products and categories shall be view-only.
- REQ-1736 [always] The system shall leave patterns, Specific items, boards, families, selections and PDFs unchanged.

## Quality
```
Q-1720 Tag: Grid.Speed
       Scale: seconds to show a space with 5 categories × 100 product thumbnails (first row visible)
       Meter: browser timing, 3 trials
       Must: 2
       Plan: 0.8 (estimate)
Q-1721 Tag: Pack.Speed
       Scale: ms for a flat pack with 8 spaces, 30 categories, 1,500 products
       Meter: API timing, 20 calls
       Must: 500
       Plan: 200 (estimate)
Q-1722 Tag: Upload.Speed
       Scale: seconds to upload 50 phone-size JPGs into a category
       Meter: browser timing
       Must: 90
       Plan: 40 (estimate)
Q-1723 Tag: Guard
       Scale: unintended changes to existing data after tests
       Meter: guard diff
       Must: 0
       Plan: 0
```

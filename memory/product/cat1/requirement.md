# CAT1 — Categories and tags the Owner manages

Version: cat1 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on ASSET1 (vv_option_types.json, fit_cards tags, asset_cards), INSP1 (Move to…, room list) and the fit engine's room types.

## Owner's words
- "Specific will cater to category wise uploaded pics … (bed, wardrobe, false ceiling etc basically the category i make)"
- "I should be able to add edit and delete categories. Also most of them are tags which you would have used for each picture to sort."

## Decisions (root, as CTO)
- **One shared list.** Categories are the item tags on pictures. A single live list in the database, `tag_groups` and `tags`, replaces the static vv_option_types.json as the source of truth. The JSON file stays as the seed and the hand-off export for the Experience team. (interpreted)
- **Tag groups.** Five groups: Categories (items) as the primary group, then Rooms, Styles, Materials and Colours. The Owner manages all of them on one page, Studio → Categories & tags.
- **Stable ids.** Each tag has a stable id, a display name (English, with optional Hindi), the rooms it applies to (categories only), an order, aliases, and a usage count.
- **Rename.** Renaming changes the label everywhere instantly, because pictures store the tag id. No picture is rewritten.
- **Delete.** A tag in use cannot vanish silently. The Owner picks "Move its N pictures to…" another tag, or "Leave them untagged". A deleted tag is archived and can be undone for 30 days.
- **Merge.** Merging two tags moves usage from one to the other and keeps the old name as an alias.
- **Rooms used by the fit engine** (Living, Master bedroom, Bedroom 2/3, Kids room, Kitchen, Dining, Study, Pooja, Foyer, Balcony, Bath) can be renamed but not deleted. The reason shows in plain words. New rooms can be added.
- **Migration.** Existing tags on fit_cards, asset_cards, library pictures and boards (room, item, style, material, colour) are mapped to the new ids, with aliases for synonyms such as "Wardrobes" and "wardrobe". Unmapped values are listed for the Owner. No tag value is lost.

## Functional requirements
- REQ-1340 [always] The system shall show the Owner a Studio → Categories & tags page with five groups: Categories, Rooms, Styles, Materials, Colours.
- REQ-1341 [always] The system shall show each tag's name, Hindi name (optional), rooms (for categories), and a usage count that opens the pictures using it.
- REQ-1342 [event] When the Owner adds a tag, the system shall require a unique name within its group, and for categories at least one room.
- REQ-1343 [event] When the Owner renames a tag, the system shall show the new name everywhere it is used, without rewriting pictures.
- REQ-1344 [event] When the Owner deletes a tag that is in use, the system shall ask "Move its N pictures to…" (choose a tag) or "Leave them untagged", then archive the tag with Undo for 30 days.
- REQ-1345 [event] When the Owner merges tag A into tag B, the system shall move A's usage to B and keep A's name as an alias of B.
- REQ-1346 [unwanted] If the Owner tries to delete a room the fit engine uses, then the system shall refuse with "This room is used for fitting designs. Rename it instead."
- REQ-1347 [event] When the Owner reorders tags, the system shall use that order in filters, uploaders and Move to….
- REQ-1348 [always] The system shall migrate every existing tag value to a tag id, with aliases for synonyms, and list any unmapped value for the Owner. No value is lost.
- REQ-1349 [always] The system shall serve the live tag list to uploads, filters, Move to…, the Inspiration gallery and the mobile app through one additive API.
- REQ-1350 [always] The system shall keep existing API responses that return tag strings unchanged (labels resolved from ids).
- REQ-1351 [unwanted] If a non-Owner user tries to change tags, then the system shall refuse with 403 (signed-out 401). Designers may view.
- REQ-1352 [always] The system shall log every tag change (who, when, old → new) in a Tag history list with Undo.
- REQ-1353 [always] The system shall leave placements, meetings, Present, fit results and frozen PDFs unchanged by the migration.

## Quality
```
Q-1340 Tag: Migration.Completeness
       Scale: existing tag values not mapped to a tag id and not listed as unmapped
       Meter: DB scan before/after
       Must: 0
       Plan: 0
Q-1341 Tag: Safety
       Scale: placements / meeting results / fit results changed by the migration
       Meter: guard hash diff before/after
       Must: 0
       Plan: 0
Q-1342 Tag: Rename.Speed
       Scale: seconds from rename to new label visible in gallery filters
       Meter: browser check
       Must: 5
       Plan: 1
Q-1343 Tag: Ease
       Scale: taps for the Owner to add a new category with two rooms
       Meter: browser check
       Must: 6
       Plan: 4
```

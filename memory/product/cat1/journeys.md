# CAT1 journeys

- id: JRN-940
  steps: Owner opens Studio → Categories & tags.
  expected: The page shows five groups. Categories lists Bed, Wardrobe, False ceiling, TV unit, Kitchen and others, each with rooms and a usage count.
- id: JRN-941
  steps: Owner adds the category "tscheck Bar unit" for Living and Dining.
  expected: It appears in the list. It can be picked in Move to… and in the gallery filters.
- id: JRN-942
  steps: Owner tries to add a duplicate name, then a category with no room.
  expected: Each is refused with a plain message.
- id: JRN-943
  steps: Owner renames "tscheck Bar unit" to "tscheck Home bar".
  expected: The new name shows in the filters and on a picture tagged with it, within 5 s. The picture itself is unchanged.
- id: JRN-944
  steps: Owner deletes a tscheck category that has 2 tagged tscheck pictures, choosing "Move its 2 pictures to Wardrobe".
  expected: Both pictures show under Wardrobe. Tag history shows the delete, and Undo restores the category and its tags.
- id: JRN-945
  steps: Owner merges tscheck tag A into tag B.
  expected: A's pictures are under B, and searching A's name finds B.
- id: JRN-946
  steps: Owner tries to delete the room "Kitchen".
  expected: Refused with "This room is used for fitting designs. Rename it instead."
- id: JRN-947
  steps: Compare tag values on pictures, cards and boards before and after migration. Run the placement and meeting guard.
  expected: Every value maps to a tag id or appears in the Unmapped list. 0 placements or meeting results changed.
- id: JRN-948
  steps: Designer opens the page. Consultant and signed-out users call the write API.
  expected: The Designer sees the page read-only. Consultant gets 403, signed-out gets 401.
- id: JRN-949
  steps: Reorder Categories (move False ceiling to the top).
  expected: The gallery filter and the Move to… list follow the new order.

# POOL1 journeys

- id: JRN-1020
  steps: Consultant opens Present → Inspiration → Inspirational for a tscheck family.
  expected: All view by default, mixing boards and pictures, with the family's rooms first. Filter chips show counts.
- id: JRN-1021
  steps: Filter Category = Wardrobe, then Source = VV library.
  expected: Only VV library wardrobe pictures show, and the counts update.
- id: JRN-1022
  steps: Compare the API pool with the DB set of approved assets minus this flat's Specific.
  expected: 0 missing, and no picture appears twice.
- id: JRN-1023
  steps: Check that drafts (Marine cards), rejected boards (e.g. MB-512) and blocked pictures are absent.
  expected: None appear.
- id: JRN-1024
  steps: Hide a tower Specific picture from this flat.
  expected: It leaves Specific and appears in Inspirational.
- id: JRN-1025
  steps: A Specific picture uploaded to another tscheck society.
  expected: It appears in this flat's pool labelled "From another VV home". The society name shows only in the staff meta.
- id: JRN-1026
  steps: Turn Private ON for that picture (test only), then restore it to OFF.
  expected: While ON it leaves other flats' pools. After restoring, it is back.
- id: JRN-1027
  steps: Heart a pool picture.
  expected: It is in the family's favourites and in Summary.
- id: JRN-1028
  steps: Owner opens Studio → Unused pictures and taps "Add to a place…" for a picture, choosing a tscheck tower (then archive it).
  expected: The picture becomes a Specific item on that tower and leaves the Unused list.
- id: JRN-1029
  steps: Time the first 24 cards, and scan the text for ₹.
  expected: Under 3 s, and no prices.

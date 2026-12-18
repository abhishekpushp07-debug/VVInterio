# SPEC1 journeys

- id: JRN-960
  steps: Owner opens a tscheck tower page, uploads 3 photos at once, sets the category to Wardrobe for all, and saves.
  expected: The 3 thumbnails appear, each tagged Wardrobe · Master bedroom, with "Shown in N flats" equal to the tower's flat count.
- id: JRN-961
  steps: Open each flat of that tower, and a flat of another tower.
  expected: Each flat in the tower lists the 3 items labelled "From tower …". The other tower's flat does not.
- id: JRN-962
  steps: Upload 1 photo to the tscheck project, set as False ceiling.
  expected: It shows in every flat of both towers, labelled "From project …".
- id: JRN-963
  steps: Upload the same picture to the tower and to one flat.
  expected: That flat shows it once, labelled "From this flat".
- id: JRN-964
  steps: On a tower item, choose "Hide from flats…", select 2 flats, and confirm.
  expected: The item is gone from those 2 flats and stays in the rest. The item's flat list marks the 2 as hidden.
- id: JRN-965
  steps: Restore it for one of the 2 flats.
  expected: It shows in that flat again.
- id: JRN-966
  steps: Change an item's category to Bed and its room to Kids room.
  expected: Every flat shows the new category and room.
- id: JRN-967
  steps: Upload a .txt file and a 30 MB image together with 1 good photo.
  expected: The 2 bad files are refused with plain reasons. The good photo uploads.
- id: JRN-968
  steps: Archive an item, then restore it.
  expected: After archiving it is gone from all flats. After restoring it is back.
- id: JRN-969
  steps: Upload to an independent home in Beautiful personal homes.
  expected: The item shows only on that home.
- id: JRN-970
  steps: Consultant opens the tower page; Consultant, Front desk and a signed-out user call the upload API.
  expected: The Consultant sees the items read-only. The API returns 403 / 403 / 401.
- id: JRN-971
  steps: Compare films, walkthroughs, plans and meeting results before and after.
  expected: 0 changed.

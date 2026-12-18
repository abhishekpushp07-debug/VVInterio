# SPEC1 — Specific uploads at Project, Tower and Flat

Version: spec1 (18 Dec 2026). Programme: [../plan_inspiration.md](../plan_inspiration.md). Builds on CAT1 (live categories and rooms), SIM1 places (societies/projects → towers → flats, Beautiful personal homes), and the hierarchy rules in meetings.py (KINDS precedence, per-level dedupe, units.sim_hidden).

## Owner's words
"Specific will cater to category wise uploaded pics … (bed, wardrobe, false ceiling etc basically the category i make). I might upload pic or pdf to tower then it should show in all flats of that tower with an option remove a particular or multiple flats. I can upload them to flats also or directly to project also."

## Decisions (root, as CTO)
- **Uploader location.** A "Specific pictures" panel on the Project (society) page, the Tower page and the Flat page (SIM1 Places / FlatForm). Independent homes get it on the home's page.
- **Many photos at once.** Each photo gets a category (required, from CAT1), a room (defaults to the category's first room, can be changed), an optional level (Minimal / Modern / Luxe / Any, default Any) and an optional caption.
- **Storage.** Files go to Emergent Object Storage with thumbnails. Never base64. Max 25 MB per photo. JPG, PNG, WebP and HEIC are accepted (HEIC converted to JPG). PDFs are handled in PDF1.
- **Inheritance.** An item placed on a project reaches every tower and flat in it. An item placed on a tower reaches every flat in that tower. An item placed on a flat reaches only that flat. The most specific placement wins, and an item appears once per flat.
- **Hiding from flats.** The Owner can hide an inherited item from one flat or from many at once, using a flat picker with select-all per tower. Any hide can be restored. Hiding never deletes the item.
- **Where-shown panel.** Every item shows "Shown in N flats" and opens the list of flats.
- **Private switch.** A "Private to this place" switch is built on every item, default OFF and kept OFF (the Owner's choice). It only matters in POOL1.
- **Rights.**
  - Owner and Designer can upload, edit, hide and archive.
  - Consultant and Front desk can view.
  - Signed-out users get 401.
- **No prices.** Uploads never change existing film, walkthrough or plan links, meetings or fit results.

## Functional requirements
- REQ-1360 [always] The system shall show a "Specific pictures" panel on Project, Tower, Flat and independent-home pages.
- REQ-1361 [event] When the Owner drops or picks several photos, the system shall upload them together with a progress bar per photo and store each in object storage with a thumbnail.
- REQ-1362 [always] The system shall require a category for each photo (live CAT1 list) and default its room to the category's first room.
- REQ-1363 [event] When the Owner sets category, room or level for a selection, the system shall apply it to all selected photos at once.
- REQ-1364 [unwanted] If a file is not an image, is larger than 25 MB or fails to read, then the system shall reject that file with a plain reason and continue with the rest.
- REQ-1365 [always] The system shall show an item placed on a project in every flat of that project, an item placed on a tower in every flat of that tower, and an item placed on a flat only in that flat.
- REQ-1366 [always] The system shall show each item at most once per flat, labelled with its most specific source ("From tower T2").
- REQ-1367 [event] When the Owner chooses "Hide from flats…", the system shall offer a flat picker (with select-all per tower) and hide the item from the chosen flats only.
- REQ-1368 [event] When the Owner restores a hidden item for a flat, the system shall show it there again.
- REQ-1369 [always] The system shall show "Shown in N flats" on every item, opening the flat list with hidden flats marked.
- REQ-1370 [event] When the Owner edits an item's category, room, level or caption, the system shall update it everywhere it is shown.
- REQ-1371 [event] When the Owner archives an item, the system shall remove it from every flat and keep it restorable for 30 days.
- REQ-1372 [always] The system shall store a "Private to this place" flag on every item, default OFF.
- REQ-1373 [always] The system shall serve a flat's resolved Specific items through one additive API (grouped by category and room) for INSP2 and the mobile app.
- REQ-1374 [unwanted] If a Consultant, Front desk user or signed-out user calls an upload, edit, hide or archive API, then the system shall refuse with 403 (signed-out 401).
- REQ-1375 [always] The system shall leave films, walkthroughs, plans, meetings, fit results and placements unchanged.

## Quality
```
Q-1360 Tag: Upload.Speed
       Scale: seconds to upload 20 phone photos (~4 MB each) and see thumbnails (preview)
       Meter: browser check
       Must: 90
       Plan: 40 (estimate)
Q-1361 Tag: Inheritance.Correctness
       Scale: flats whose resolved Specific list differs from the expected project/tower/flat union minus hides
       Meter: pytest over a tscheck project with 2 towers × 3 flats
       Must: 0
       Plan: 0
Q-1362 Tag: Ease
       Scale: taps to upload 10 photos to a tower as Wardrobe and hide them from 2 flats
       Meter: browser check
       Must: 12
       Plan: 8
```

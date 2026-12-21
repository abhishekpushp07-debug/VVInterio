# HJ4 journeys

- JRN-1930 · steps: as the Owner → Studio → Home Jewels → Upload → add 3 fixture pictures (e.g. brass-lamp.jpg, cane-basket.jpg, mirror.png) · expected: each shows a pre-guessed category (Lamps, Baskets, Mirrors), tag chips and a palette; "Set category for all" works.
- JRN-1931 · steps: set 2 tags on one, then Save · expected: within ≤7 taps; the 3 jewels are approved; they appear in the meeting's Home Jewels chapter under their categories, with credit "VV Interio" and no prices.
- JRN-1932 · steps: upload a 500 px picture, a .txt renamed .jpg, and an exact duplicate of a saved jewel · expected: the first two are refused with their reasons; the duplicate shows "Already in Home Jewels · Open"; nothing is saved for them.
- JRN-1933 · steps: save a picture with no category · expected: "Choose a category"; it is not saved.
- JRN-1934 · steps: upload a fixture catalogue PDF (with product pictures, including one scanned page) · expected: progress shows; the review grid lists the found pictures with suggested HJ categories and tags; confident ones are pre-ticked; "Read with AI" is visible but not used.
- JRN-1935 · steps: untick one, change one's category, then "Add N to Home Jewels" · expected: exactly the ticked ones are added, as approved, with the chosen category; they show in the meeting chapter.
- JRN-1936 · steps: upload a broken PDF · expected: "Couldn't read this PDF · Ref …" with Retry; nothing is added.
- JRN-1937 · steps: My uploads → edit a jewel's category and tags; then "Undo this upload" on the first batch · expected: the edit shows in the meeting chapter; after Undo that batch is gone from the meeting, the files are kept, and Undo of the Undo (Restore) brings it back.
- JRN-1938 · steps: sign in as a Designer → upload 1 picture; sign in as Front desk · expected: the Designer's jewel is "ready" (not in the meeting) until the Owner approves it; Front desk sees no Upload tab and the API refuses writes.
- JRN-1939 · steps: run the snapshot diff · expected: 0 changed existing jewels, reviews or hearts; 0 paid AI calls; fixture uploads cleaned up; the switch behaviour works (OFF hides the tab and refuses writes).

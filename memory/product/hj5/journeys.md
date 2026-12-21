# HJ5 journeys

- JRN-1970 · steps: Studio → Home Jewels → summary · expected: shows the approved count (target 2,000), per-category counts with a minimum of 50, the HJ5 spend at or below ₹1,000, and the stop reason.
- JRN-1971 · steps: meeting → Home Jewels → open 5 categories · expected: only premium-looking approved jewels; every tile has a loaded picture; credit is shown; no prices; no duplicates in a category.
- JRN-1972 · steps: apply the reject list, then Undo the batch, then re-apply · expected: approval is reversible; the counts match each step.
- JRN-1973 · steps: Live setup → Home Jewels card → Dry run on a throwaway "live" DB holding the 372 · expected: only the new jewels are listed to add; Import adds them; Undo removes exactly those.
- JRN-1974 · steps: snapshot diff · expected: 0 changed earlier approved jewels, hearts or uploads; 0 paid AI calls in tests.

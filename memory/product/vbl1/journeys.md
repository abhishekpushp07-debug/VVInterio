# VBL1 journeys

superseded: the VB2 statement that Show All shows the grouped cards (159). Show All now lists every look (504). The rows stay grouped.

- JRN-1880 · steps: Studio setup → Import library from preview → Vibe boards → Dry run (on a throwaway "live" DB with no Home Vibe or Design boards) · expected: counts to add are Home Vibe 423, Designs 57, plus their posters and pictures; 0 to skip.
- JRN-1881 · steps: type IMPORT → Import → open a meeting → InDesign → Vibe Board · expected: the same rows and the same total as preview (about 504 vibes, 159 grouped cards in rows); "burgundy" finds LUX-22 Burgundy Club; every card has a loaded picture.
- JRN-1882 · steps: run the import a second time · expected: Dry run shows 0 to add, with everything skipped; no existing record changed.
- JRN-1883 · steps: Undo this import · expected: exactly the added records are removed; the Vibe Board returns to Inspirational + palettes only.
- JRN-1884 · steps: break the bundle pointer (fixture) → Dry run · expected: "Couldn't read the vibe boards bundle · Ref …"; nothing changes.
- JRN-1885 · steps: Vibe Board → Show All → page to the end, with no filter and then with the Burgundy filter · expected: every look is its own card (504 in preview); header "504 vibes"; every page turn ≤150 ms; 0 cards without a picture; no duplicates.
- JRN-1886 · steps: choose a Home Vibe look for Whole home and LUX-22 for Living → Heart, Summary, TV → Confirm → profile Create PDF · expected: each place shows the vibe's name, picture and room products; a hearted item still wins in its room; the PDF shows both vibes.
- JRN-1887 · steps: Studio → Vibe search "Jaipur" and "LUX-22" · expected: Home Vibe and Design boards are found and open.
- JRN-1888 · steps: snapshot diff in preview · expected: 0 changed boards, hearts, vibe choices or versions; 0 paid AI calls.

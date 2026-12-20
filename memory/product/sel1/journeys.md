# SEL1 journeys (earlier journeys stay valid unless listed in superseded)

superseded:
- HRT1 product rows that only showed hearted items without the vibe's products;
- BOOK2 room pages built from hearts only;
- PRE5 "Confirm is for Veena Vatika flats" (Confirm now works for every family).

- JRN-1751 · steps: VV flat: heart a vibe board for Living room (its style has sofa, coffee table, rug); open Heart · expected: Living room shows "Your vibe" with the board, then products sofa / coffee table / rug labelled "From your vibe", each with a tick.
- JRN-1752 · steps: Specific → ♥ a sofa for Living room; open Heart · expected: the sofa row now shows the hearted sofa "You chose ♥"; the vibe sofa is gone; "Replaces <vibe sofa>" shows briefly; coffee table and rug stay "From your vibe".
- JRN-1753 · steps: untick the vibe rug, then Undo, then untick again · expected: Rug → "Not included"; Undo brings it back; unticked again → "Not included".
- JRN-1754 · steps: open Summary "Your choices" · expected: Living room: the board, the pattern, the hearted sofa, the vibe coffee table, Rug not included; same as Heart.
- JRN-1755 · steps: Preview book / Download draft PDF · expected: the Living room page shows the hearted sofa and the vibe coffee table, no rug, no vibe sofa; Your home has the 2D plan pages and the 3D plan page; no prices.
- JRN-1756 · steps: open the 3D viewer once on a model with only a GLB, then rebuild the book · expected: the book's 3D page shows the poster image of the GLB.
- JRN-1757 · steps: Heart → Confirm (with a missing item → "Confirm anyway?" → yes) · expected: a version is created; the Summary opens on it; its PDF matches the draft content (minus the Draft mark); Download works.
- JRN-1758 · steps: older family with a look, a swap (sofa → X), an off (rug) and a hearted coffee table → Heart, Summary, Confirm · expected: sofa = X "Your swap", rug "Not included", coffee table "You chose ♥", other look items "From your vibe"; Confirm creates a version; sels unchanged.
- JRN-1759 · steps: a category allowing several (e.g. Lights) with 2 hearted · expected: both hearted shown; no vibe lights added.
- JRN-1760 · steps: compare the Heart plan, Summary, book JSON and the Confirm snapshot for both fixtures · expected: identical products per room.
- JRN-1761 · steps: TV paired; scroll Heart to Master bedroom · expected: TV shows the same room plan within 2 s; no prices.
- JRN-1762 · steps: an earlier confirmed version (BOOK2/HRT1 fixtures), and older families' frozen PDFs · expected: SHA-256 unchanged.
- JRN-1763 · steps: two families on the same model with different hearts · expected: each plan has only its own products.

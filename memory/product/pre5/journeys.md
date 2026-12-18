# PRE5 journeys (earlier journeys stay valid unless listed in superseded)

superseded: PRE3 fix-round expectation that VV flats' Choose items/Summary show "The full list/book for this home is coming soon". VV flats now get the hub and book.

- JRN-1457 · steps: fixture VV flat A with some hearts → Choose items · expected: every pack space in model order; each shows Look, Pattern and categories; hearted picks with ♥; others "Default" or "Not chosen"; Inspirational/WoA picks show source labels; no prices.
- JRN-1458 · steps: flat A has a Whole home look · expected: shown once at the top.
- JRN-1459 · steps: read the missing line · expected: "<n> to choose" naming exactly the categories with no pick and no default.
- JRN-1460 · steps: tap "Options" on Living room's pattern · expected: Inspiration → Pattern at Living room with "Back to Choose items"; heart another pattern; tap back → hub at Living room shows the new pattern.
- JRN-1461 · steps: tap "Options" on Living room → Sofa · expected: Specific at Living room with the Sofa row expanded; back pill returns to the same spot.
- JRN-1462 · steps: with 2 items "Not chosen", staff taps Confirm · expected: sheet lists the 2 with "Confirm anyway" / "Keep choosing"; Keep choosing changes nothing.
- JRN-1463 · steps: Confirm anyway · expected: badge "v1 confirmed"; "Download book (PDF)" appears in hub and Summary; audit entry written.
- JRN-1464 · steps: download the PDF · expected: has a "Your selections" chapter, one or more pages per space with large clear images, names, size/material/finish; Hindi title as in BOOK1; no prices.
- JRN-1465 · steps: change one pick after v1 · expected: hub shows "Changed since v1"; v1 PDF and snapshot unchanged (same sha256).
- JRN-1466 · steps: Confirm again · expected: "v2 confirmed"; share link now shows v2's book; v1 still downloadable from version history.
- JRN-1467 · steps: open the share link of a VV family with no confirmation yet · expected: "Your selections will appear here after confirmation".
- JRN-1468 · steps: call Confirm from the TV session / signed-out / another family's session · expected: 403 / 401 / 403; nothing created.
- JRN-1469 · steps: with TV paired, open Choose items · expected: TV mirrors spaces, chosen images, Default chips and version badge within 2 s; no staff controls.
- JRN-1470 · steps: family B on another flat opens Choose items and its share · expected: none of A's choices or versions.
- JRN-1471 · steps: open an older non-VV family (BOOK1 7211078ba654) Choose items, book, share token iUFCyTjSnL9tFYaOJQ6uLMTIKDFyiPBk · expected: same output as before this phase (JSON and PDF page count equal).
- JRN-1472 · steps: an older family that has CARD1 selections downloads its book · expected: an added "Your selections" chapter; everything else unchanged.
- JRN-1473 · steps: tap a room chip in Inspirational and immediately tap ♥ on a card · expected: the heart is saved for the new room only (or blocked until the list loads), never the previous room.
- JRN-1474 · steps: Summary → Your picks with a Pearl sofa and two WoA boards · expected: every thumbnail shows its image.
- JRN-1475 · steps: open hub and book pages at 390, 1024 and TV · expected: no overlaps or sideways scroll; targets ≥ 44 px.

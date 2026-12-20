# GAL2 journeys (earlier journeys stay valid unless listed in superseded)

superseded: GAL1 JRN-1602 "a model with no imported photos keeps the old embed" is replaced. Such a model now auto-imports; if it truly has no photos, the fallback is full-frame and sandboxed.

- JRN-1742 · steps: Studio → a model with a fake-site link and no photos → save the link · expected: the status goes "Importing…" → "Photos imported · N"; no manual click.
- JRN-1743 · steps: Present a flat on another linked, unimported model · expected: "Getting the photos ready…" full screen, then the player appears by itself (≤ 60 s); room label "Living · 1/N".
- JRN-1744 · steps: point a model at a broken link, Present it 4 times · expected: Studio shows "Couldn't read photos from this link — add photos manually"; no more than 3 tries, then a 6 h pause; the fallback is full-frame.
- JRN-1745 · steps: on the fallback embed, click inside it 10 times · expected: 0 new tabs, the URL unchanged; the frame ≥ 82vh at 1024 and 1280; staff note "Photos not imported — Studio → Gallery".
- JRN-1746 · steps: Your home with photos at 768, 1024, 1280 and on the TV · expected: (Owner refinement) a full-bleed stage, edge to edge (100vw), ≥ 95% of the viewport height below the meeting bar, no card frame; "Living · 1/9" and a small ♥ as overlays; details and 2D/3D plans below on scroll; TV edge-to-edge full screen
- JRN-1747 · steps: inject a storage failure, then Confirm · expected: "Couldn't confirm — Saving the PDF failed — try again. Ref XXXXXXXX"; the ref is in the backend log; retry after removing the fault succeeds.
- JRN-1748 · steps: inject a broken image into a book, then build the draft PDF and Confirm · expected: the PDF builds with that image skipped; no error.
- JRN-1749 · steps: Confirm for a VV flat with no model · expected: "This flat has no model yet — add one in Studio".
- JRN-1750 · steps: inject a PDF render exception · expected: "Couldn't build the book — try again. Ref XXXXXXXX"; no raw 500; CORS headers present.
- JRN-1751 · steps: Your home → "Full screen" (or F) · expected: true browser fullscreen on the player; ←/→, swipe and thumbnails work; tapping a photo / ♥ opens the heart sheet inside fullscreen; Esc exits; no new tab, ever
- JRN-1752 · steps: a model whose photos can't be imported · expected: the sandboxed embed (no allow-popups / allow-top-navigation) on the same full-bleed stage with "Full screen"; staff note "Photos not imported — Studio → Gallery"
- JRN-1753 · steps: Welcome walkthrough and Your home one after the other · expected: the same stage (one product): full-bleed, same height below the bar, same Full screen button
- JRN-1754 · steps: Confirm anyway when the rich book or one of its pictures fails · expected: the version is still confirmed (simple book / book without pictures) and a note "Confirmed — the book was … (Ref XXXXXXXX)"; any other failure: "Couldn't confirm — … Ref XXXXXXXX", the toast always shows a Ref

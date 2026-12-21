# MEET3 journeys

superseded:
- Earlier journeys that expected the meeting's Confirm to build, show, download or share a Selection PDF / book PDF inside the presentation. That now happens only when the Owner switch "PDF in meeting" is ON, and the default is OFF.
- Earlier journeys that expected "heart a look or items first" (`nothing_chosen`) or a `no_model` block on Confirm.
- Earlier journeys that expected the VV profile's "Books" list. It is now "Confirmed selections".

- JRN-1860 · steps: open a meeting for a family with nothing hearted → Heart → Confirm · expected: toast "Confirmed v1" (or the next vN) within 3 s; no error; no PDF file is written (storage and API show no new PDF).
- JRN-1861 · steps: do the same for a Veena Vatika flat that has no model, then for an older family with nothing chosen, then for a new non-VV family · expected: each confirms (100%); the Confirm button is visible in Heart for all of them.
- JRN-1862 · steps: tap Confirm twice quickly; repeat from two signed-in tabs at once · expected: exactly one new version; the second tap shows the Confirmed state, not a second version.
- JRN-1863 · steps: Summary → a room whose vibe gives products · expected: one section header "Products from the vibe" for that room; every vibe product in it has a "Keep" toggle that is ON; there is no "From your vibe" / "From the vibe" caption under each product; hearted and own picks are outside this section.
- JRN-1864 · steps: switch one vibe product's Keep OFF, refresh the page, then switch it back ON · expected: after OFF it reads "Rejected" and the Heart room plan no longer lists it; after the refresh it is still Rejected; after ON it is back in the room plan.
- JRN-1865 · steps: Summary → Final confirmation · expected: toast "Confirmed vN · the PDF can be made later from the family profile" (interpreted copy); the button then reads "Confirmed" until something changes; the snapshot records the rejected vibe products as rejected.
- JRN-1866 · steps: with the switch "PDF in meeting" OFF, check Heart, Summary, the meeting versions list, the book draft and TV at 1280 and 390 · expected: no Create/Download/Share PDF button and no PDF link anywhere; Owner turns the switch ON → the old PDF controls return; OFF again → they are gone.
- JRN-1867 · steps: Families → open the family → Confirmed selections · expected: each version shows vN, date (IST), who confirmed and the counts; the new one says "PDF not made yet"; the profile shows "Ready for PDF"; the Families list shows the chip "PDF to make" on this family.
- JRN-1868 · steps: tap Create PDF on that version → wait → Download PDF · expected: "Making PDF…" then "PDF ready" within 120 s; the downloaded PDF shows the frozen rooms with kept vibe products, leaves out the rejected ones, and includes notes/remarks; changing a heart after confirming does not change this PDF; the "PDF to make" chip disappears.
- JRN-1869 · steps: tap Make again · expected: revision r2 appears and r1 is still downloadable and unchanged.
- JRN-1870 · steps: make the PDF build fail (fixture: storage refuses) → Create PDF · expected: "Couldn't make the PDF · Ref …" with Retry; the version is unchanged; Retry succeeds once storage works.
- JRN-1871 · steps: Veena Vatika → a family → profile · expected: the same Confirmed selections card works (Create PDF, Download, Make again) in place of the old "Books" list.
- JRN-1872 · steps: sign in as Front desk → open the profile · expected: status is visible and a ready PDF downloads; "Create PDF" is hidden. (interpreted)
- JRN-1873 · steps: an older family with confirmed versions from before MEET3 → profile; run the snapshot diff · expected: those versions show "PDF ready" and their PDFs download byte-identical; existing share links still open; 0 changed old versions / PDF SHAs / hearts / skips / notes; 0 paid AI calls in tests.

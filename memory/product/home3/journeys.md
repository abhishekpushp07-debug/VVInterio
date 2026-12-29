# HOME · Phase H3 journeys

Delivers from the master journeys ([../hlink1/journeys.md](../hlink1/journeys.md)): JRN-2272 … JRN-2277. Fixtures: [../home2/tester_facts.md](../home2/tester_facts.md).

## New in H3
- JRN-2293 · steps: confirm a family with 2 Home designs in Living room and 1 in Master bedroom, then open the version record · expected: 3 Home blocks, each with space, look name, colours, finishes and its own picture copy; no generic-pick duplicate of them.
- JRN-2294 · steps: make the Home part fail while confirming (test switch) · expected: the version still saves; `skipped` lists the Home part with a Ref; the Ref is in the Studio Error log.
- JRN-2295 · steps: profile → Confirmed selections → the version · expected: Home designs listed under their spaces with picture, look name and colour chips.
- JRN-2296 · steps: remove one Home design, add a note to another, then Confirm again → view changes · expected: "Confirm · version N+1"; the changes list shows the removed design and the noted one; version N unchanged byte for byte.
- JRN-2297 · steps: a room that has both a hearted IND4 board and a Home design → Create PDF (design book) · expected: the Home design is the room hero; the board shows in the room's detail pages.
- JRN-2298 · steps: delete one frozen Home picture from storage (test copy), then build the book · expected: "Picture to follow" in its place; the staff missing-picture list names it; the PDF still builds.
- JRN-2299 · steps: Owner opens Studio → Error log → Book health · expected: a Home design sample line shows "OK".
- JRN-2300 · steps: open a version confirmed during H2 (generic Home picks), then Create PDF again · expected: the version opens unchanged; the PDF builds.
- JRN-2301 · steps: review the rendered design-book pages for the Home rooms · expected: hero not stretched and sharp; colour chips and finishes match what was hearted; notes printed; no prices.

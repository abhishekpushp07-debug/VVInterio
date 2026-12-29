# HOME · Phase H2 journeys

Delivers from the master journeys ([../hlink1/journeys.md](../hlink1/journeys.md)): JRN-2262 … JRN-2271 and JRN-2278. Fixtures are in [../home1/tester_facts.md](../home1/tester_facts.md): Model A = T-site (connected), Model B = real OLIVE (not connected), Model C = no link, plus a no-flat meeting.

## H1 follow-ups
- JRN-2284 · steps: open Model A and Model B meetings → Home at 1024 × 768 · expected: the site frame is at least 600 px tall; the header is one row; no page scroll; 1280 and 390 unchanged from H1.
- JRN-2285 · steps: open `/vv/meet/<sid>?chapter=home` for a meeting last left on Summary · expected: opens on Home.
- JRN-2286 · steps: run the IND2 WoA aisle test, then open a WoA category in a meeting · expected: test passes; items show before pictures in each aisle.

## New in H2
- JRN-2287 · steps: on T-site, tap ♥ twice quickly · expected: one design saved, not two.
- JRN-2288 · steps: Heart page → tap a hearted Home picture · expected: the full-screen viewer opens on that picture (zoom, close).
- JRN-2289 · steps: open the family's share link after hearting a Home design · expected: the Home design shows with its picture and name wherever hearts show; no prices, no staff tools.
- JRN-2290 · steps: make the server save fail (test switch), tap ♥ · expected: "Couldn't save — Ref XXXX" + Retry; ♥ stays empty; Retry after clearing the switch saves.
- JRN-2291 · steps: compare other hearts (products, patterns, IND4 board hearts, vibes, jewels), notes and versions before/after H2 · expected: 0 changed; existing Heart page sections look as before.
- JRN-2292 · steps: Veena Vatika → a tower (e.g. Olive) → the "Home link" box right after Walkthrough → paste the tower's Home site and Save; open a model in that tower that has no Home link of its own, then a family meeting on one of its flats; then give one model its own link; then delete the tower link and Undo · expected: the tower's box saves with Connected check, Copy instruction, Edit/Delete/Undo/History (Owner/Designer only); the model page shows "Using <tower> tower's Home link" with "Set its own link", space matches stay per model against the link it uses; the meeting's Home shows the tower's site; a model's own link overrides the tower's; deleting the tower link removes Home only from models that inherit it, and Undo restores it (REQ-3082).

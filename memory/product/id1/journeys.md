# ID1 — Journeys (picture foundation)

Accounts: `/app/memory/test_credentials.md`. Earlier journeys remain valid. No paid AI calls. Provider calls in tests use small caps.
Superseded: none.

- JRN-430 · steps: Designer runs a sourcing batch "Japandi · Living" (cap 30) · expected: candidates from Unsplash / Pixabay / Openverse with thumbnails, room class + confidence, palette, licence, credit.
- JRN-431 · steps: inspect rejected list · expected: reasons (low resolution, watermark/text, people, duplicate, licence not allowed).
- JRN-432 · steps: Openverse result with CC-BY-NC · expected: never imported.
- JRN-433 · steps: curation queue: approve 10 with keyboard, change one room class, reject 2 · expected: saved; counts update; ≥30 per minute feasible.
- JRN-434 · steps: Consultant opens the queue · expected: denied.
- JRN-435 · steps: open an approved Unsplash picture in the viewer · expected: hotlinked image, "Photo by <name> on Unsplash" with links; Pixabay picture shows its credit.
- JRN-436 · steps: upload 3 VV project photos with consent · expected: tagged, ranked first in coverage.
- JRN-437 · steps: paste a Google Images link · expected: saved to private vault only; "Verify licence & import" blocked without evidence.
- JRN-438 · steps: add a Pinterest pin URL · expected: shown via official embed in staff view; not stored as a file; absent from PDF and public pages.
- JRN-439 · steps: coverage dashboard · expected: room class × style grid with approved / candidates / needed; provider usage vs limits.
- JRN-440 · steps: duplicate audit · expected: near-duplicates blocked with link to the kept original.
- JRN-441 · steps: AI call log for ID1 · expected: 0 paid calls; AI render lane shows "Off".
- JRN-442 · steps: import the content pack into a copy of a populated DB twice · expected: added once; nothing changed or deleted.

# HOME · Phase H3 — Into Summary, Confirm, version and PDF

Phase version: home3-v1 · Programme: [../plan_home.md](../plan_home.md) (H3 pockets 1–25) · Master spec: [../hlink1/requirement.md](../hlink1/requirement.md) · H2 delivered (iteration_185 passed): Home design hearts are card1_selections rows (key `hdesign:<id>`, kind "home") plus `home_designs` rows, with pictures/swatches in object storage. They currently flow into versions as generic picks.

## Goal
- A hearted Home design is a first-class part of the family's final design.
- It appears in the Summary, it changes the Confirm fingerprint, and it is frozen into the version with its own picture copies.
- It becomes the room's hero in the design book, with its colours and finishes.
- It is listed in the classic book and the plain fallback.
- Nothing already frozen ever changes.

## In scope
REQ-3062 … REQ-3066 from the master spec; JRN-2272 … JRN-2277.

## New in H3
- REQ-3083 [always] The system shall freeze each Home design into the version as its own block (space, look name, story, link, colours, finishes, picture and swatch copies), replacing today's generic-pick entry. (interpreted)
- REQ-3084 [unwanted] If a Home part fails while confirming, then the system shall still save the version and record the failure under `skipped` with a Ref (CONF3 rule).
- REQ-3085 [always] The system shall show Home designs under Confirmed selections on the family profile for each version.
- REQ-3086 [always] The system shall list added and removed Home designs in the version-to-version changes.
- REQ-3087 [always] The system shall pick a room's design-book hero in this order: latest hearted Home design → latest hearted IND4 board → today's rule. (interpreted)
- REQ-3088 [unwanted] If a frozen Home picture cannot be read while building a book, then the system shall show "Picture to follow" and list it on the staff missing-picture list.
- REQ-3089 [always] The system shall include one Home design sample in the Owner Book health check.
- REQ-3090 [always] The system shall leave earlier versions with generic Home picks (made before H3) readable and unchanged, with books that still build. (interpreted)
- REQ-3091 [event] When a hearted Home design is removed or noted after confirming, the system shall change only the next version.

## Quality
- Q-3030 from the master spec applies.
- Q-3036 Tag: Book.Look.HomeHero · Scale: Home hero pages that are stretched, cropped wrongly, blurry below 1000 px, or whose colour chips/finishes don't match what was hearted · Meter: builder renders the book pages to PNG and reviews them visually, plus a check that the chips match the stored colours · Must: 0 · Plan: 0

## Housekeeping (CTO decisions, 29 Dec)
- CONT1's AI-first aisle order stays (Owner steer, 23 Dec). The IND2 test fix is accepted.
- Tidy test-only Home designs on the test families down to a small fixed set (say 6 per family) before H3 checks. Test data only.

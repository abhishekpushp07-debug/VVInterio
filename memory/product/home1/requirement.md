# HOME · Phase H1 — Foundation: hide InDesign, Home link, Home chapter (view)

Phase version: home1-v1 · Programme: [../plan_home.md](../plan_home.md) (H1 pockets 1–25) · Master spec: [../hlink1/requirement.md](../hlink1/requirement.md)

## Goal
- InDesign is hidden from the meeting behind an Owner switch, and nothing in it is lost.
- Every VV model page has a Home link box with a Connected check, Copy instruction, space matching and Edit / Delete / Undo.
- The meeting shows the model's Home site, exactly as published, in a Home chapter placed where InDesign was.
- Hearting (H2), Confirm/PDF (H3) and TV (H4) come in later phases. In H1, Home shows no ♥ at all.

## In scope
- REQ-3028 … REQ-3049 from the master spec (hide InDesign, Home link, Home chapter view, origin check, full screen, timeout).
- The VV Connect v1 contract and the exact instruction text from the master spec. H1 uses the `ready` and `state` messages; `capture` and `open` are H2 and H4.

## New in H1
- REQ-3071 [state] While the Home chapter is open on a connected site, the system shall show a header "Home · <space> · <look>" built from the latest `state` message.
- REQ-3072 [state] While the Home chapter is open on a site that is not connected, the system shall show the header "Home" with no space or look.
- REQ-3073 [always] The system shall show no ♥ on Home in H1. (interpreted: hearting lands in H2)
- REQ-3074 [always] The system shall keep the exact instruction text in one place in the code, shared by the model page and any later surface.

## Quality
- Q-3032, Q-3033, Q-3034 and Q-3035 from the master spec apply.

## Out of scope in H1
- ♥ capture, the screenshot fallback, Heart page, Summary, Confirm, version and PDF (H2/H3).
- TV follow (H4).
- Phone app (H5).

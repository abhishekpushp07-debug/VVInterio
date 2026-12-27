# CONF3 · Confirm fails on live with "Couldn't confirm — something went wrong · Ref …" (Owner, 28 Dec 2026)

Version: conf3-v1. Context: [overview.md](../overview.md) F-99 (CONF2). Evidence: Owner screenshots from vvinterio.com — VV meeting, Heart chapter, room "Living Room & Dining Area" (17′ × 9′ 11″): Look "Ivory Neo-classical" hearted; Pattern "Pattern" (Default); TV feature wall OLIVE / TV WALLS (Default); False ceiling "Product" (Default); Sofa feature wall OLIVE / FEATURE WALLS (Default); Seating configuration "Product" (Default); "This room's vibe · Ivory Neo-classical" with Suggested / From your vibe rows; a balcony room with "Room plan · pattern: null"; "2 hearts · 1 to choose". Both Heart top and bottom Confirm show "Couldn't confirm — something went wrong — try again. Ref 415F1A50 / 6E22AFD4". The Refs are not in preview logs → production-only data shape.

## Goal
Confirm succeeds for every real Veena Vatika meeting shape, and any future live failure can be read by the Owner in the app without server access.

## Functional requirements
- REQ-2960 [always] The system shall confirm a VV meeting whose rooms hold a hearted look, package Default items (pattern, TV wall, false ceiling, feature wall, seating), vibe Suggested / From-your-vibe rows, and room plans with a missing pattern (`pattern: null`).
- REQ-2961 [unwanted] If any optional part of the snapshot (room plan, vibe rows, defaults, book inputs, notes, uploads, palettes) cannot be read, then the system shall still save the version with the rest and record which part was skipped on the version.
- REQ-2962 [always] The system shall never show a raw value such as "pattern: null" to staff or families; a missing pattern shows nothing.
- REQ-2963 [always] The system shall record every server error that shows a Ref in an Owner-only "Error log" (Studio): Ref, time, page/endpoint, role, error type and a short trace, kept 30 days, no family personal data beyond ids.
- REQ-2964 [event] When the Owner opens Studio → Error log and searches a Ref, the system shall show that error's details so the Owner can screenshot them for support.
- REQ-2965 [always] The system shall leave hearts, selections, notes and earlier versions unchanged by a failed or retried confirm.

## Quality requirements
Q-2960  Tag: Confirm.Reliability
        Scale: % of preview meetings built on the REAL Veena Vatika models (every model, test families only) that confirm on first tap
        Meter: scripted run over every VV model with production-shaped hearts (look + all package defaults + vibe rows + null-pattern room plans)
        Must: 100 %
        Plan: 100 %
Q-2961  Tag: Ops.Diagnose
        Scale: live errors with a Ref that the Owner can look up in the app
        Meter: forced error on preview → Error log lookup
        Must: 100 %
        Plan: 100 %

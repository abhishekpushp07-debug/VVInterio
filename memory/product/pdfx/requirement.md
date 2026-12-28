# PDFX · Book PDF fails on live: "Couldn't make the PDF · Ref …" (Owner, 28 Dec 2026)

Version: pdfx-v1. Context: [overview.md](../overview.md) F-107. After the latest deploy Confirm works on vvinterio.com, but profile → Confirmed selections → Create PDF fails for every family: Olive 116 (Version 1, 0 chosen) → "Couldn't make the PDF · Ref 62ACF18E"; Pearl PEARL-MODEL (Version 1, 7 chosen; hearts Living room 2, Kitchen 1, Bedroom-1 1, Bedroom-2 1) → "Ref EE81D1F6". Book pipeline: BOOK3 "New design book" ON with classic fallback; MEET3 profile flow; CONF3 Error log (Studio → Error log, Owner) now live.

## Goal
Create PDF makes a book on live for every confirmed version, and if anything is missing in the live server the Owner still gets a book plus a clear Error log entry.

## Functional requirements
- REQ-3000 [event] When Create PDF / Make again / Retry is tapped on a confirmed version, the system shall produce a downloadable PDF for that version.
- REQ-3001 [always] The system shall make the book build self-contained in the deployed app: every font, template, binary and setting it needs shall ship with the code or have a built-in fallback (no dependency on files that exist only in the preview pod).
- REQ-3002 [unwanted] If the New design book fails, then the system shall build the classic book; if that fails, the system shall build a plain "selection summary" PDF (rooms, chosen items, notes, no prices), and record each failed stage with its Ref in the Error log.
- REQ-3003 [unwanted] If a picture cannot be fetched, then the system shall use the "Picture to follow" tile and continue.
- REQ-3004 [always] The system shall make a book for a version with 0 chosen items (cover, Your home, notes, closing page).
- REQ-3005 [always] The system shall run a "Book health" self-check (Owner-only, Studio → Error log or Live setup) that reports fonts, PDF engine, storage write/read and a test book build, so the Owner can see on live what is missing.
- REQ-3006 [always] The system shall keep older copies, versions and hearts unchanged.

## Quality requirements
Q-3000  Tag: Book.LiveReliability
        Scale: % of Create PDF taps on confirmed versions that end in a downloadable PDF
        Meter: preview run over every version shape (0 chosen, VV model with hearts, classic family) in a prod-like run (no pod-only files, fresh process, live storage prefix)
        Must: 100 %
        Plan: 100 %
Q-3001  Tag: Ops.Diagnose
        Scale: book failures on live that show the failing stage + Ref in the Error log
        Meter: forced failure per stage on preview
        Must: 100 %
        Plan: 100 %

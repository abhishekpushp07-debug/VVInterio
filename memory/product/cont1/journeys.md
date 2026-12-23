# CONT1 · journeys

- JRN-2020 · steps: read the CONT1 audit · expected: counts per source + quality score + duplicate groups for False ceiling (both tabs), Bedside tables, Beds/Bed frames/Headboards, Home Jewels free-source.
- JRN-2021 · steps: CEO sends a hide list for a sheet; builder applies · expected: exactly those ids hidden in Presentation, TV, book, public Inspiration; one audit entry + Undo id; counts drop by exactly the list size.
- JRN-2022 · steps: Undo that batch · expected: every hidden item is back; counts return to the previous number.
- JRN-2023 · steps: simulate audit-save failure before an apply · expected: 0 statuses changed.
- JRN-2024 · steps: open a family that had hearted an item that is now hidden · expected: the item still shows for that family, heart intact; confirmed versions and PDFs unchanged.
- JRN-2025 · steps: open Inspiration › World of Aesthetics › Bedside tables in a meeting · expected: new approved designs first; each a clear hero bedside table; 0 broken cards.
- JRN-2026 · steps: open Inspirational › False ceiling · expected: approved premium ceilings first; no hidden items; 0 broken cards.
- JRN-2027 · steps: open WoA › Bed Frames / Headboards · expected: new approved beds first; label "AI concept — VV Interio" visible in ⓘ for AI designs.
- JRN-2028 · steps: look for unapproved AI designs anywhere customer-facing · expected: none visible.
- JRN-2029 · steps: read the spend ledger · expected: CONT1 total ≤ ₹1,500; automated tests 0 paid AI calls.
- JRN-2030 · steps: open Home Jewels after the free-source hide list is applied · expected: hidden jewels gone from rows and Show all; Pinterest-reviewed + Owner uploads unchanged.
- JRN-2031 · steps: compare records/assets/hearts/versions/PDFs before and after · expected: 0 deleted or changed (only display flags + new approved items added).

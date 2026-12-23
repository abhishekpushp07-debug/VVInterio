# LIVE3 · journeys

- JRN-2000 · steps: open a VV family meeting → Your home walkthrough → Walk → full screen · expected: no logo in the top-right; the 2D mini-plan in the top-right is fully visible; "Exit full screen" still works.
- JRN-2001 · steps: same, switch through 360°, HD Gallery, 2D Plan, 3D Model, Film, normal and full screen · expected: in every mode, no top-right logo; nothing covers the mini-plan.
- JRN-2002 · steps: look at the top-left of the walkthrough · expected: the VV logo is there; "Veena Vatika · Olive" sits beside it with 0 px overlap; at 390 px a long name truncates with "…" on one line.
- JRN-2003 · steps: pair the TV, open the walkthrough on TV · expected: same rule — no top-right logo, left logo + name not overlapping.
- JRN-2004 · steps: open Home Jewels (Whole home) · expected: one horizontal row per category with jewels, each row has "Show all (N)"; no empty rows; no page overflow at 390 and 1280.
- JRN-2005 · steps: tap "Show all" on Candles · expected: grid of every Candles jewel for the room view, count = N on the button; breadcrumb "Home Jewels › Candles"; ‹ Back returns to rows at the same scroll position.
- JRN-2006 · steps: tap the Mirrors category chip · expected: Mirrors shown as a horizontal row with "Show all"; not an unbounded list.
- JRN-2007 · steps: switch room to Living room, then Bedroom · expected: rows and N counts change to that room's jewels; categories with 0 are hidden.
- JRN-2008 · steps: heart a jewel in a row, then open Show all for the same category · expected: the heart shows in both; the Summary/Heart list shows it once.
- JRN-2009 · steps: turn "Show Pinterest jewels" OFF in Studio · expected: Pinterest jewels disappear from rows and Show all; N counts drop; turning ON restores them.
- JRN-2010 · steps: in Show all press browser Back, then Back again on rows · expected: first Back → rows; second Back → existing chapter rule ("Leave the meeting?" at top level).
- JRN-2011 · steps: crawl every row and every Show all grid · expected: 0 broken/blank/stretched cards; first row in a category is best-first (Pinterest-reviewed / Owner uploads before weaker free-source).
- JRN-2012 · steps: compare jewel and heart records before and after the phase · expected: 0 changed.

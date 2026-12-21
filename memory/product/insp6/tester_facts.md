# INSP6 · tester facts

Credentials: `/app/memory/test_credentials.md` (Owner `owner@vvinterio.test`; staff password `SEED_STAFF_PASSWORD` in backend/.env). "PDF in meeting" stays OFF; "False ceiling swap" default ON.

## Fixtures
- **SEL1 VV meeting** (read only): session `1a5ab5c416c1`. Use it for Inspiration → Inspirational / World of Aesthetics: False ceiling and the WoA category search. Its Specific tab has no categories.
- **Specific with categories**:
  - Make it: `cd /app/backend && python e1_tests/uitest_pre3_fixture.py`. It prints flat A's Present URL; that flat's Living room has Tiles 100, Sofa 2 and Cushions 3.
  - Remove it after: `python e1_tests/uitest_pre3_fixture.py --drop`.
- **Summary / Heart with a Home Vibe + Design vibe**: use a borrowed flat (`uitest_vb1_fixture.flat(o, tag)`, as in `e1_tests/insp6_shots.py`).
  - Heart `board:VB-MB-001` for Whole home and `board:LUX-22` for the Living room.
  - Then remove that family's card1 rows and give the flat back.

## Testids
- Summary: `summary-vibe-item-*`, `summary-vibe-cat` (friendly name), `summary-vibe-keep`, `book2-plan-cat`.
- Specific chip bar: `p3-cats`, `p3-cat-{id}`. Rows: `p3-row-{id}`.
- WoA in the meeting:
  - Search: `p4-cat-search`, `p4-cat-search-clear`. Chips: `p4-cats`, `p4-cat-{id}` (False ceiling = `p4-cat-c:false ceiling`).
  - Empty: `p4-cat-nomatch`, `p4-cat-nomatch-clear`. Count: `p4-count`.
- Staff WoA page `/woa/categories`: `woa-cat-search`, `woa-cat-nomatch`, `woa-categories-list`.
- Studio: `fc-swap-toggle` (Owner only). API: `GET/PATCH /api/insp6/settings {fc_swap}`.

## Expected
- **False ceiling, switch ON**:
  - Inspirational shows 559 cards with "World of Aesthetics" labels (WoA's set).
  - World of Aesthetics shows 248 cards (the former Inspirational pictures).
  - Switch OFF shows the opposite, i.e. today's display.
- **Search**:
  - "tv cabinet" → TV Consoles & Media Walls.
  - "beds" → Bed Frames first.
  - "ceiling" → False ceiling.
  - "almirah" → Full-Wall Wardrobes.
  - "couch" → Sofas & Sectionals.
  - "mandir" → Pooja & Mandir Designs.
  - "xyzq" → "No category matches 'xyzq'" + Clear.
- **Order**: Sofa → TV → Bed → Headboard → False ceiling → Kitchen → Wardrobe → Dining → Pooja → Study → Crockery → Shoe, then the rest.

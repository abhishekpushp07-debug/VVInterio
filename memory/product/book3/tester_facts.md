# BOOK3 (book3-v2) · tester facts

Scope: Pocket 2 only. The EXISTING profile flow (Confirmed selections → Create PDF / Download / Make again) can now make a **New design book**. Pocket 1 (Design books section) was dropped; its WIP sits unapplied in `git stash@{0}` "BOOK3-pocket1-WIP-dropped" — do not apply it.

## Switch
- Studio → "New design book" (`data-testid="new-design-book-setting"` / `new-design-book-toggle`). Owner only (`PATCH /api/design3/settings {new_design}`; others 403). **ON** — the Owner approved the v2 sheets (Root, 26 Dec): switched ON in preview and the default is ON when unset; OFF → the classic book (kept as the fallback).
- ON → the next Create PDF / Make again of a **VV** version makes the new layout (stored as the next rN, `pdfs[].design = "new"`). Older families (`older` versions) always get the classic book. Any failure in the new layout → the classic book, logged with a Ref. Earlier copies never change.

## Fixture
- `python e1_tests/uitest_book3_fixture.py` (`--drop` removes it). Family "uitest BOOK3 VV A family" — ids in `memory/product/book3/fixture.json` (family 182f4dabed08, version — see fixture.json (rebuilt for v2), project 86d0fbde44b5). 8 rooms, 47 hearts, real room photos, 2D plan, 6 Home Jewels, NOTE1 room / whole notes + Remarks, NOTE2 step + item notes.
- Profile: `/vv/customers/182f4dabed08?project=86d0fbde44b5` → Confirmed selections → Version 1 (r1 classic, r2/r3 new design).

## The new book (design3.py → design3_pdf.py)
- Cover (logo, family, project · tower · flat, flat type, Version N · date, hero) · Contents (page numbers) · Your home (plan + room table ft-in and metres) · The whole home · one section per room (full-bleed hero, Room 0X of 0N, size ft-in · m, The look, palette swatches, materials, numbered notes; then every kept item: picture, name, category · source, size · material · finish, the item's note) · Home Jewels (photo credits) · Colours & materials · What the family said (NOTE2 steps + item notes, NOTE1 notes, Remarks) · closing (brand-kit contact).
- Built from the version's frozen choices only (`rich`); a version frozen without them → today's choices, footer "Built from current choices".
- No amount / price / rate / GST in any text (masked + removed). Missing pictures → calm "Picture to follow" tile; listed per revision under "Missing pictures (n)" in Confirmed selections (`confirmed-missing-<vid>`).
- 0 paid AI (palettes come from the looks' catalogue colours and the pictures' stored palettes; else the hero's own colours).
- Fixture: 25 pages, 5.0 MB, 6 s (classic: 40 pages, 23.7 MB, 21 s).

## Tests
- `pytest e1_tests/test_tscheck_book3.py` — 8 passed: switch, structure, no amounts in PDF text, pictures + missing tile, frozen-only, old version label, profile flow r(N+1) with older copies' sha unchanged + size/time, Front desk can't make.

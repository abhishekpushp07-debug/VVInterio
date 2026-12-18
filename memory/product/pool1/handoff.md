# POOL1 handoff

Builder notes for P26 (plan_master.md). Read requirement.md and journeys.md first.

## Source mapping (decided by the builder from the live data, 18 Dec)
- Boards: `insp1.gallery_rows()` (approved Board library posters, 423), labelled "Inspiration board".
- Pictures: `pictures` with status in pictures_pack.SHOWN (Approved, Pre-approved), a credit, no `reuse_blocked`, not `test_only`. Sources vv / AI (Gemini) or a licence starting with vv are labelled "AI-made picture · VV Interio"; the rest are "VV library". Fit option pictures share their ids with pictures, so the fit card only adds level / style / quality.
- FM4 items with `status: approved` use their `hero_asset` and are labelled "VV library". Their category comes from cat1.FAMILY_CATEGORY.
- Asset cards: only non-draft ones (all 41 are draft today, so none).
- SPEC1 items: live and not archived, labelled "From another VV home". The place name appears only in `staff.place`.
- Blocked means `reuse_blocked` exists.

## Status (18 Dec, builder)
- PL1.1–PL1.6 are built (d89c448 covers PL1.1 and PL1.2, then cb1b84b, 0aa8315, d0cfd95 and the PL1.6 fix commit). Tester iteration_88 found 1 HIGH and 3 minor issues, all fixed in PL1.6.
- Tests: `pytest -n 0 e1_tests/test_tscheck_pool1.py tests/test_pool1_review.py` (8 + 10).
- "In a design" means `fit_cards.slot_id` is set; "on a board" means it appears in `boards.mb23_credits.picture_id`.
- Leftovers: library titles are the providers' alt texts (existing data). The cards' `staff` field is returned to every caller because only staff ever call this API — never reuse `card()` on a public endpoint.

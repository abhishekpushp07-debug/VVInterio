# INSP2 handoff

Builder notes for P25 (plan_master.md). Read requirement.md and journeys.md first.

## Design
- Chapter key `inspiration`: added to `backend/families.py` CHAPTERS (validation only) and to `Stage.jsx` CHAPTERS after `indesign`. The TV shows a calm title there; a picture opened with "Show on TV" uses the existing present `viewer` mirror (`/present/{sid}` PATCH `viewer: {asset_id, caption}`), so the TV shows the picture and caption only.
- Frontend: `frontend/src/pages/insp2/*` holds InspirationChapter (tabs), SpecificTab, SpecViewer and WoaInMeeting.
- Specific data: `GET /api/spec/flats/{fid}/resolved`, which the SPEC1 API already provides, readable by every staff role. Rooms are matched to the family's flat rooms by name (exact, then prefix, then contains), in flat order; unmatched rooms follow in CAT1 order.
- Hearts: `PATCH /families/{fid}/selection` op `insp_heart` with kind `specific` (pres2 allows it). Summary already lists `insp_hearts`.

## Status (18 Dec, builder)
- IN2.1–IN2.7 are built (57fcde9, fe13af3, 5f3bfe3, 47e6bd3, 391d8f3, 42bfb67, 8484a13). Tester iteration_87 passed everything except 2 UI bugs, both fixed in IN2.7 and checked in a browser.
- Commits went in dependency order (viewer → tab → WoA → hearts → chapter), so every commit builds.
- Test world: `e1_tests/insp2_helpers.world(owner)`; suite `pytest -n 0 e1_tests/test_tscheck_insp2.py`.
- Additive API changes: GET `/api/insp2/families/{fid}/hearts`; the `insp_heart` kind `specific`; `/families/{fid}/review` returns hearts before a design is chosen.
- Phone: 'Choose items' still shows as 'Items' (the existing SIM2 short label); 'End meeting' wrapping onto 2 lines is a pre-existing header issue.
- Later: POOL1 widens Inspirational to every unused asset; BOOK1 uses the hearts.

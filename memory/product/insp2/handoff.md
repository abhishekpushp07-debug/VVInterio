# INSP2 handoff

Builder notes for P25 (plan_master.md). Read requirement.md and journeys.md first.

## Design
- Chapter key `inspiration`: added to `backend/families.py` CHAPTERS (validation only) and to `Stage.jsx` CHAPTERS after `indesign`. The TV shows a calm title there; a picture opened with "Show on TV" uses the existing present `viewer` mirror (`/present/{sid}` PATCH `viewer: {asset_id, caption}`), so the TV shows the picture and caption only.
- Frontend: `frontend/src/pages/insp2/*` holds InspirationChapter (tabs), SpecificTab, SpecViewer and WoaInMeeting.
- Specific data: `GET /api/spec/flats/{fid}/resolved`, which the SPEC1 API already provides, readable by every staff role. Rooms are matched to the family's flat rooms by name (exact, then prefix, then contains), in flat order; unmatched rooms follow in CAT1 order.
- Hearts: `PATCH /families/{fid}/selection` op `insp_heart` with kind `specific` (pres2 allows it). Summary already lists `insp_hearts`.

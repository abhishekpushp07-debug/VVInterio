# ASSET1 — asset-first library (preview only)

**Decision (CTO):** asset-first, not collection-first. Marine, Pearl and Olive are just batches of assets. VV types and sorts every asset and pulls the right ones for each flat and room. The Owner places them on the website.

| ID | Requirement |
|---|---|
| A1-01 | **Asset library:** one Owner/Designer screen lists every asset VV already has: pictures, films, walkthroughs/tours, plans, posters, VV originals and approved imported cards. Filters: type, room type, option type, level, source. Search. Read-only over the existing collections; no data migration. |
| A1-02 | **Asset card standard:** `asset_card.schema.json` is the same for every source (Experience team, VV photos, vendors). It covers assetId, source, kind, variants, credit/licence, roomType, level, room geometry in mm with openings, visible items and captureNotes. Each visible item has optionType, W×D×H mm, x/y/rotation/mountHeight, opening and use zones, finish and itemId. No prices, no placement. |
| A1-03 | **Private measure sheet:** a separate `private_measure` document with quantity basis (rft / sqft / nos), quantity and spec. It is never part of a card. |
| A1-04 | **Draft import:** external cards are validated against the schema and land as **draft** only. The import is idempotent (same assetId: no duplicate) and never deletes assets that a later import leaves out. Test source: the Marine v2 manifest (41 assets, no item geometry), giving drafts with roomType and kind only. |
| A1-05 | **Owner review:** Approve or Reject a draft. Approved cards join the library. Nothing is placed automatically. Present, meetings, PDFs and assignments are unchanged. |
| A1-06 | **Suggested assets:** on the SIM1 flat page, per room, approved assets are ranked by the existing fit engine (exact → ±4″ → ±12%, then clearance). Each has a plain size line and a spacing line where geometry exists. |
| A1-07 | **One-tap assign:** the Owner assigns an asset using the **existing** mechanisms only: FM1 film/walkthrough links (project / tower / flat type / flat × level) and the FM2 option picture (`/fm2/options/{oid}/choose`). Undo uses the existing toggle-off and `/fm2/options/{oid}/undo`. No second library, no new precedence. |
| A1-08 | **Exports** in this folder: `vv_option_types.json`, `vv_clearance_rules.json` (actual engine thresholds; "not yet in engine" where none exist; differences from the indicative values listed), `sample_room_master.json`, `spacing_overlay_proposal.md`. |
| A1-09 | **Rules:** add-only. No paid AI. LG kit, plain words, targets ≥ 44 px. `/api/health` and `/api/openapi.json` stay live. Test data is archived. |

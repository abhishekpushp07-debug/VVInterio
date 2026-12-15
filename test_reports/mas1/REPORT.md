# MAS1: flat-type master library and Add/Edit/Delete everywhere

## Result
- Independent tester, first pass: `/app/test_reports/iteration_50.json`. Most checks passed, with 3 HIGH bugs and some minor ones.
- All of those were fixed. Retest: `/app/test_reports/iteration_51.json`. All the HIGH fixes are verified. Backend: 13/13 retest tests, 12/12 t1 tests, and 87 passed + 1 skipped in the regression run (pres1-4, fit1, mas1).
- The last LOW items from the retest were fixed and checked again locally. `test_mas1` and `test_mas1_t1` gave 25/25.

## What's built
- **Flat-type library** at `/masters/flat-types`. Every flat type, from any project, in one list. You can search by code, name, BHK, area or any project that uses the type. Each row shows "First used in" and "N flats · M projects". Test types are hidden unless you tick "Show test types". You can create a new type without picking a project.
- **Reuse.** Masters › Towers › "Add flats from the flat-type library" adds flats to any tower, e.g. `501-504`, with a mirror tick per flat. Repeated numbers are added once. Example: OWNER-3BHK is now used by 6 flats in 2 projects. B-501..B-504 are in "MAS1 Proof — Second project" and B-502 is mirrored.
- **Everything carries through for the reused type** (`reuse_check.py`; all flags true). Looks (HOT1), fitted options (FIT1), flat-type films and the 2D plan are the same for B-503 as for P-101. A meeting for B-503 behaves the same as one for P-101, and its plan is mirrored.
- **Editing a type that's in use** first shows "This changes 6 flats in 2 projects". Saving creates a new plan revision. Flats keep the revision they had, and chosen designs are untouched.
- **Duplicate as new type** copies the rooms, sizes and 2D plan into a new type. The copy shows "Duplicated from X" and starts with 0 flats.
- **Delete = archive** for projects, towers, floors, flats, flat types, films, library items, pictures and mood boards/posters. You get an Undo toast and a "Recently deleted" page with Restore. Families and People already had Owner archive/revoke; they now also show in Recently deleted, and both can be restored there. Floors can be renamed inline.
- **Delete is refused, with the reason, when something still uses the record.** Examples: "Used by 6 flats in 2 projects — …", a tower or floor that still has flats, a flat linked to a family, a film with links, an item used in looks or chosen by families, a board that is a live poster, a picture used in a design or hearted by a family.
- **Restore is refused** when the parent was deleted ("Restore its floor first"), when the code is taken again, or when the flat label exists again.
- **Rebuilding a tower** keeps flats that were added from the library or linked to a family. Any flat it does remove goes to Recently deleted; nothing is hard-deleted.
- **Roles.** Owner and Designer can add, edit and delete masters, films, items, pictures and boards. Other roles get 403 from the API and don't see those buttons in the app.

## Data safety
- Add-only. There is no migration step. Usage is worked out live from the flats, and new fields (`added_from_library`, `duplicated_from`) appear only on new records. That makes it safe with two production replicas.
- `data_diff.py`: nothing missing. The only changed record is the test-only layout_rev `5651302acae9`; its `updated_at` was touched by the tester's FIT1 resize test, not by MAS1 code. Everything else is new MAS1 test records.
- Frozen PDFs untouched. No AI calls since MAS1 started (0 rows in ai_calls).
- The obsolete pitch-tools test: no existing test expected Designers to see payment comfort. A new regression test now asserts that Designer and Front desk get 403 (`tests/test_vv_c10_3_pitch.py`).

## Known limits
- Edge case: if a type is deleted and restored while its background look-building is still running, that run can write next to the restored looks. The unique index on looks prevents duplicate looks.
- A tower card still shows "floors 1–1" from its saved tower settings when floors were added from the library.

## Evidence
- Screenshots: `library_1440 / 1024 / 390.jpg`, `library_detail_1440.jpg`, `edit_warning_1440.jpg`, `add_flats_from_master_1440.jpg`, `recently_deleted_1440.jpg`, `b503_your_flat_1440.jpg`, `sheet_a.jpg`, `sheet_b.jpg`
- Scripts: `data_diff.py`, `reuse_check.py`, `mas1_shots.py`. Tests: `backend/tests/test_mas1.py`, `test_mas1_t1.py`, `test_mas1_retest.py`

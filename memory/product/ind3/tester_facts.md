# IND3 · tester facts — InDesigns made for each flat (max 20)

## Where
- **Model page** `/vv/models/<mid>` → section "InDesigns for this flat" (`ind3-model`, count `ind3-model-count` "n / 20"). It shows the model's own InDesigns, then the tower's and project's shared ones (label "This flat" / "From tower" / "From project").
- **Tower page** → "Shared InDesigns" (`ind3-tower`, collapsible). **Project page** (Veena Vatika) → "Shared InDesigns (whole project)" (`ind3-project`).
- **Add** (`ind3-<owner>-add`) opens a sheet with name, optional category (Minimal / Modern / Luxe), optional story, a hero picture, and optional room pictures, each tagged to one of the model's spaces (`ind3-add-*`). JPG / PNG / WebP up to 25 MB. HEIC is refused ("Save it as JPG"). An exact duplicate hero is refused; an exact duplicate room picture in the same upload is skipped.
- **Card → details sheet** (`ind3-details`): edit name / category / story (Save), Replace hero, add or remove room pictures, show/hide per flat (chips `ind3-flat-<unit>`; model only), Archive (toast with Undo). Archived pictures sit under "Archived" with Restore. Arrows on cards reorder the owner's own items.
- **Roles:** Owner and Designer edit. Front desk and Consultant/Estimator see a read-only view (`can_edit=false`; every write returns 403).
- **Limit:** 20 per flat, counting shared ones. Past it, the Add button becomes "20 InDesigns is the limit for a flat — hide or archive one first", and uploads, restores and shared uploads that would push any flat below past 20 get 409 `indesign_limit`.

## Meeting
- InDesign chapter → **Vibe Board** tab: "Made for your flat" (`p2-made`, cards `made-card-<id>`, hearts `made-heart-<id>`) sits above the Vibe Board when the flat has uploads. With no uploads nothing is added and the chapter is identical to before.
- Opening a card (`made-open-<id>`) shows a tour: hero, story, and room pictures labelled with the room, each with its own ♥ (`made-room-heart-<id>-<n>`, preset to that room). The TV follows (`tv-made-tour`).
- Hearts are standard card1 hearts: `kind "design"`, key `design:ind3-<id>` (hero) and `design:ind3-<id>-r<n>` (room picture). They flow through Heart / Summary / Confirm / version / book exactly like standard InDesign looks. In the New design book the room's look line reads the InDesign's name.
- The legacy "Designs" sub-tab (only when the Owner re-enabled the old tabs) also shows "Made for your flat" first.

## COPY1
- **Choose tree:** a group "InDesigns" (`copy-tree-space---indesign`); preview / history have an "InDesigns" column.
- **Conflict** is matched by name (or the same file / link): Skip / Replace / Add alongside.
- **20 limit on targets:** never pushes a target flat past 20, counting what its flats already see from the tower / project. Extras are skipped and named (`copy-limited-<target>`).
- **Files and Undo:** copies reuse the same stored files (same asset ids). Undo works for 30 days through the batch.
- **Never touches** selections, versions, books or shares.

## Fixture
- `python e1_tests/uitest_ind3_fixture.py` (`--drop` removes it). Ids are in `memory/product/ind3/fixture.json`: model 6201a1ada1df, family A (flat 103, present `/present/70e03aeeecde`), family B (flat 104, same model).
- 2 InDesigns are seeded with real photos for browser checks: "Warm Teak Home" (Luxe, 3 room pictures) and "Calm Ivory" (Minimal, 2). The pytest module clears all InDesigns on the fixture site before and after it runs.

## Tests
- `pytest -n 0 e1_tests/test_tscheck_ind3.py` — 8 passed.
- Covers: roles; no uploads → `made == []`; upload rules; meeting → heart → Confirm → version → New design book look line; hide / order; archive / undo / undo-add; limit 20 incl. tower; COPY1 to an independent home (same files, conflict skip, alongside limit names, undo).
- Snapshot: 0 changes to styles / packages / patterns / other families' hearts / versions. 0 paid AI.
